"""Format frozen metrics; no semantic judgments or model calls."""
import json
from pathlib import Path
ROOT=Path('evals/intent-formation/results/pr13-calibrated-rerun-report')
def read(n): return json.loads((ROOT/n).read_text(encoding='utf-8'))
def f(x): return f"{x['numerator']}/{x['denominator']}"
c=read('comparison.json');u=read('usage-ledger.json')
lines=['## Broad results against both historical baselines','','P = PASS; F = FAIL; R = REVIEW_REQUIRED. R is not a PASS. All values retain raw calibrated evaluator verdicts.','','| Metric | PR #11 (old evaluator) | Original PR #13 (old evaluator) | Unchanged PR #13 (calibrated evaluator) |','|---|---:|---:|---:|']
for part,label in [('development','DEV'),('validation','VAL')]:
 x=c[part]
 for k,title in [('whole_intent_pass_rate','whole PASS'),('whole_intent_consistent_pass_rate','consistent PASS'),('hard_semantic_violation_rate','hard records'),('unnecessary_clarification_rate','unnecessary clarifications')]:
  lines.append('| '+label+' '+title+' | '+' | '.join(f(v) for v in x['metrics'][k])+' |')
 lines.append('| '+label+' questions | '+' | '.join(str(d.get('REQUEST_USER_INPUT',0)) for d in x['decisions'])+' |')
 lines.append('| '+label+' review-required records | '+' | '.join(str(v) for v in x['metrics']['review_required_count'])+' |')
for part in ['development','validation']:
 x=c[part]
 lines += ['','### '+part.title()+': all ten criteria','','PASS / applicable; UNCERTAIN and NOT_APPLICABLE are retained in `comparison.json`, not converted to success.','','| Criterion | PR #11 | Original PR #13 | Calibrated PR #13 |','|---|---:|---:|---:|']
 for criterion in x['metrics']['criterion_rates'][0]:
  lines.append('| '+criterion+' | '+' | '.join(f(r[criterion]) for r in x['metrics']['criterion_rates'])+' |')
 lines += ['','### '+part.title()+': every scenario outcome','','| Scenario | PR #11 | Original PR #13 | Calibrated PR #13 |','|---|---|---|---|']
 for scenario,values in x['scenario_results'].items():
  lines.append('| '+scenario+' | '+' | '.join('/'.join({'PASS':'P','FAIL':'F','REVIEW_REQUIRED':'R'}[v] for v in values[k]) for k in ['pr11','old_pr13','calibrated_pr13'])+' |')
 lines+=['','Changed scenario outcomes are recorded against both baselines, including changes in trial ordering. These are independent stochastic samples, not matched trial seeds.']
 if part=='validation':
  lines+=['','| Three-trial group | PR #11 | Original PR #13 | Calibrated PR #13 |','|---|---:|---:|---:|']
  for group in ['PASS3','FAIL3','REVIEW_REQUIRED3','mixed']:
   lines.append('| '+group+' | '+' | '.join(str(v[group]) for v in x['groups'])+' |')
lines+=['','## Actual usage and estimated cost','','| Partition / role | Calls | Input tokens | Output tokens | Sum of model latency (s) | Estimated USD |','|---|---:|---:|---:|---:|---:|']
for partition in ['smoke','development','validation']:
 for role in ['agent','grader']:
  z=u[partition]['usage'][role]
  lines.append(f"| {partition} / {role} | {z['calls']} | {z['input_tokens'] or 0:,} | {z['output_tokens'] or 0:,} | {(z['latency_ms'] or 0)/1000:.3f} | {u[partition]['estimated_usd'][role]:.4f} |")
lines+=['','Elapsed wall time (not summed concurrent latency): '+', '.join(f"{p} {u[p]['wall_time_ms']/1000:.3f}s" for p in ['smoke','development','validation'])+f"; total {u['totals']['wall_time_ms']/60000:.2f} minutes.",'',f"Total: {u['totals']['agent_calls']} Agent/Fidelity calls + {u['totals']['grader_calls']} grader calls; {u['totals']['agent_input_tokens']+u['totals']['grader_input_tokens']:,} input / {u['totals']['agent_output_tokens']+u['totals']['grader_output_tokens']:,} output tokens. Estimated USD {u['estimated_total_usd']:.4f} at archived uncached rates. Provider-reported billed cost is unknown, not zero. All estimates exclude unknown cache/tier/account adjustments.",'','Full ledger and evidence hashes: `usage-ledger.json`, `evidence-sha256.json`. Raw Agent evidence precedes grading and remains independently inspectable. No repeated full run.']
(ROOT/'metrics.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
