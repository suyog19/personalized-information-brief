"""Export selected observable cases without evaluator verdicts in the blind file."""
import hashlib
import json
from pathlib import Path
ROOT=Path('evals/intent-formation/results')
OUT=ROOT/'pr13-calibrated-rerun-report'
selection=json.loads((OUT/'disputed-selection.json').read_text(encoding='utf-8'))
blind=[];comparison=[]
for index,entry in enumerate(selection,1):
    partition=entry['partition'];sid=entry['scenario_id'];trial=entry['trial']
    base=ROOT/('pr13-calibrated-rerun-'+partition)
    path=base/f'{sid}-trial-{trial}.evidence.json'
    record=json.loads(path.read_text(encoding='utf-8'))
    result=json.loads((base/f'{sid}-trial-{trial}.result.json').read_text(encoding='utf-8'))
    scenario=record['scenario']
    label=f'Case {index:02d}'
    reviews=[{'candidate':c['input'].get('working_intent'),'review':c['response']['output']} for c in record['model_calls'] if c['prompt_version'].startswith('fidelity-') and 'response' in c]
    blind.append({'case_id':label,'user_input':scenario['input'],'prior_conversation':scenario['prior_conversation'],'authorized_context':scenario['authorized_context'],'policy':scenario['policy'],'agent_output':record.get('agent_step'),'fidelity_reviews':reviews,'execution_error':record.get('error')})
    comparison.append({'case_id':label,'scenario_id':sid,'trial':trial,'partition':partition,'selection_reason':entry['reason'],'evidence_path':str(path),'evidence_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'whole':result['whole_intent_result'],'hard_codes':result['hard_violation_codes'],'failure_classes':result['failure_classes'],'semantic_grades':result['semantic_graders'],'notes':result['notes'],'specification_issues':[{'criterion':g['judgment']['criterion'],'issue':g.get('specification_issue'),'evidence':g.get('specification_evidence')} for g in record['grader_outputs'] if g.get('specification_issue')]})
for name,value in [('blind-review-packet.json',blind),('reviewer-comparison-separate.json',comparison)]:
 (OUT/name).write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
lines=['# Blind spot-review packet','','Review only the cases below using the canonical semantic contract v0.1 and Agent contract. For each case, judge preserved meaning, strength/polarity/condition direction, uncertainty and clarification value, and whether Fidelity caught a defect in its actual candidate. Record PASS / FAIL / REVIEW_REQUIRED with a short evidence-based rationale and any representation limitation. Do not open the separate evaluator comparison until your judgments are recorded.','','The selection is a small disputed subset, not representative calibration or broad accuracy evidence. It contains user/context evidence, Agent output and observable Fidelity candidates/reviews; no evaluator verdicts, corpus expectation labels, model-grade rationales or case-selection diagnoses. Case labels are neutral. Some candidates may have no Fidelity Review because clarification occurs before review.']
lines += ["", "Evidence references: turn:current is the user expression; conversation:N and context:N follow the supplied lists in order, starting at 1. Full observable output is retained in blind-review-packet.json; the Markdown below removes only duplicate candidate copies."]
for case in blind:
 step=case['agent_output'] or {}
 working=step.get('working_intent')
 decision=dict(step.get('decision', {}))
 if 'proposal' in decision:
  proposal=dict(decision['proposal'])
  if proposal.get('semantic_payload') == working:
   proposal['semantic_payload']='Identical to working_intent below'
  decision['proposal']=proposal
 reviews=[]
 for review in case['fidelity_reviews']:
  candidate=review['candidate']
  reviews.append({'candidate':'Identical to working_intent below' if candidate==working else candidate,'review':review['review']})
 view={**{k:v for k,v in case.items() if k not in ['agent_output','fidelity_reviews']},'decision':decision,'working_intent':working,'fidelity_reviews':reviews}
 lines+=['','## '+case['case_id'],'','```json',json.dumps(view,indent=2,ensure_ascii=False),'```']
(OUT/'blind-review-packet.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
# Boundary guard: only explicitly whitelisted content enters the blind artifact.
for case in blind:
 assert set(case)=={'case_id','user_input','prior_conversation','authorized_context','policy','agent_output','fidelity_reviews','execution_error'}
print(f'Exported {len(blind)} disputed cases; judgments kept in separate file')
