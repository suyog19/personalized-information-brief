"""Read-only accounting and comparisons; no grading, model calls or relabeling."""
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path('evals/intent-formation/results')
OUT = ROOT / 'pr13-calibrated-rerun-report'
PAIRS = {
    'development': ['development-corpus-v0.2-r3', 'permission-semantics-v0.2-development', 'pr13-calibrated-rerun-development'],
    'validation': ['validation-corpus-v0.2', 'permission-semantics-v0.2-validation', 'pr13-calibrated-rerun-validation'],
}

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def write(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')

def fraction(f):
    return f"{f['numerator']}/{f['denominator']}"

comparison = {}
ledger = {}
for partition, names in PAIRS.items():
    aggregates = [read(ROOT / n / 'aggregate.json') for n in names]
    runs = [read(ROOT / n / 'run.json') for n in names]
    assert all(r['implementation_sha'] == runs[-1]['implementation_sha'] and not r['worktree_dirty'] for r in [runs[-1]])
    methodology = {key: [r[key] for r in runs] for key in ['implementation_sha', 'grader_prompt_version', 'rubric_sha256', 'corpus_sha256', 'result_schema_sha256', 'grader_schema_version', 'grader_concurrency', 'trials']}
    for key in ['corpus_sha256', 'result_schema_sha256', 'grader_schema_version', 'grader_concurrency', 'trials', 'scenario_ids', 'agent_configuration', 'grader_configuration']:
        assert runs[0][key] == runs[1][key] == runs[2][key], key
    results = [read(p) for p in sorted((ROOT / names[-1]).glob('*.result.json'))]
    records = [[read(p) for p in sorted((ROOT / n).glob('*.evidence.json'))] for n in names]
    decisions = [dict(Counter(r.get('agent_step', {}).get('decision', {}).get('action', 'ERROR') for r in rs)) for rs in records]
    scenarios = {s: {'pr11': aggregates[0]['scenario_trial_results'][s], 'old_pr13': aggregates[1]['scenario_trial_results'][s], 'calibrated_pr13': values} for s, values in aggregates[-1]['scenario_trial_results'].items()}
    changes = {s: vals for s, vals in scenarios.items() if len({tuple(v) for v in vals.values()}) > 1}
    comparison[partition] = {'methodology': methodology, 'scenario_results': scenarios, 'scenario_changes': changes, 'decisions': decisions, 'metrics': {k: [a[k] for a in aggregates] for k in ['whole_intent_pass_rate', 'whole_intent_consistent_pass_rate', 'hard_semantic_violation_rate', 'hard_violation_codes', 'criterion_rates', 'failure_classes', 'whole_intent_results', 'fidelity_review_catch_rate', 'unnecessary_clarification_rate', 'missed_blocking_clarification_rate', 'review_required_count']}, 'groups': [{k: sum(v == [verdict]*3 for v in a['scenario_trial_results'].values()) for k, verdict in [('PASS3','PASS'),('FAIL3','FAIL'),('REVIEW_REQUIRED3','REVIEW_REQUIRED')]} | {'mixed':sum(len(set(v))>1 for v in a['scenario_trial_results'].values())} for a in aggregates]}
    diagnoses=[]
    for result in results:
        if result['whole_intent_result'] != 'PASS' or result['scenario_id'] in changes:
            record=read(ROOT/names[-1]/f"{result['scenario_id']}-trial-{result['trial_index']}.evidence.json")
            diagnoses.append({'scenario':result['scenario_id'], 'trial':result['trial_index'], 'whole':result['whole_intent_result'], 'hard':result['hard_violation_codes'], 'failure_classes':result['failure_classes'], 'notes':result['notes'], 'grades':[g for g in result['semantic_graders'] if g['judgment'] in ['FAIL','UNCERTAIN']], 'specification_issues':[{'criterion':g['judgment']['criterion'],'issue':g['specification_issue']} for g in record['grader_outputs'] if g.get('specification_issue')], 'decision':record.get('agent_step',{}).get('decision'), 'error':record.get('error')})
    write(partition+'-diagnostic-extract.json', diagnoses)
    ledger[partition] = {'usage':aggregates[-1]['usage'], 'wall_time_ms':aggregates[-1]['wall_time_ms']}
    print(partition, 'PASS', [fraction(a['whole_intent_pass_rate']) for a in aggregates], 'hard',[fraction(a['hard_semantic_violation_rate']) for a in aggregates], 'decisions', decisions)
    print(json.dumps(scenarios,indent=2))
smoke=read(ROOT/'pr13-calibrated-rerun-smoke'/'summary.json')
ledger['smoke']={'usage':smoke['usage'], 'wall_time_ms':smoke['wall_time_ms']}
pricing=read(OUT/'preflight-plan.json')['pricing_assumption']
totals=Counter()
for part, item in ledger.items():
    for role in ['agent','grader']:
        u=item['usage'][role]
        for k in ['calls','input_tokens','output_tokens']:
            totals[role+'_'+k] += u[k] or 0
        item.setdefault('estimated_usd',{})[role]=((u['input_tokens'] or 0)*pricing['input_usd_per_million']+(u['output_tokens'] or 0)*pricing['output_usd_per_million'])/1_000_000
    totals['wall_time_ms']+=item['wall_time_ms']
ledger['totals']=dict(totals)
ledger['estimated_total_usd']=sum(sum(v['estimated_usd'].values()) for k,v in ledger.items() if k not in ['totals','estimated_total_usd'])
ledger['pricing_assumption']=pricing
ledger['provider_reported_usd']=None
write('comparison.json',comparison)
write('usage-ledger.json',ledger)
write('evidence-sha256.json',{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for name in [v[-1] for v in PAIRS.values()] + ['pr13-calibrated-rerun-smoke'] for p in sorted((ROOT/name).glob('*')) if p.is_file()})
print('usage',json.dumps(ledger))
