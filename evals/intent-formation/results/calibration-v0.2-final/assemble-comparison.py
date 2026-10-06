import json, hashlib, sys
from pathlib import Path
from pib.evaluation.harness import load_results, write_json, git_state
from pib.evaluation.models import Criterion, EvaluationResult, validate_result
from pib.evaluation.calibration import import_labels, HumanLabel, criterion_comparison
from pib.evaluation.corpus import Scenario
from pib.evaluation.metrics import aggregate, usage_totals

root=Path("evals/intent-formation/results")
parts=[root/"calibration-v0.2-r2", root/"calibration-v0.2-r2-remainder"]
output=Path(sys.argv[1]) if len(sys.argv) == 2 else root/"calibration-v0.2-final"
selection=json.loads((root/"calibration-v0.1-r2/selection.json").read_text(encoding="utf-8"))
manifests=[json.loads((p/"run.json").read_text(encoding="utf-8")) for p in parts]
for key in ("implementation_sha","source_run","source_results_sha256","grader_configuration",
            "grader_prompt_version","grader_schema_version","rubric_base_sha256",
            "guidance_sha256","combined_rubric_sha256"):
    assert manifests[0][key]==manifests[1][key], key
# Evidence-only commits may follow the grading HEAD; component identities must agree.
# For reproduction use a clean checkout of the recorded grading HEAD.
assert git_state()[1] is False
assert (parts[1]/"completion.json").exists()
assert not output.exists()
originals=[(p,r) for p in parts for r in load_results(p)]
assert [r.scenario_id for p,r in originals]==selection["scenario_ids"]
assert len(originals)==12 and len({r.scenario_id for p,r in originals})==12
all_hashes={p:h for m in manifests for p,h in m["source_evidence_sha256"].items()}
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in all_hashes.items())
output.mkdir()
run_id=manifests[0]["evaluation_run_id"]+"-assembled"
results=[];records=[];provenance=[]
for part,original in originals:
    name=f"{original.scenario_id}-trial-1"
    record=json.loads((part/f"{name}.evidence.json").read_text(encoding="utf-8"))
    assert len(record["grader_calls"])==10
    assert all("scenario_id" not in c["input"]["sources"]["SCENARIO"] for c in record["grader_calls"])
    assert all("IF-DEV-" not in c["input"]["rubric"] for c in record["grader_calls"])
    result=EvaluationResult.model_validate({**original.model_dump(),
        "evaluation_run_id":run_id,
        "notes":original.notes+(f"Assembled from unchanged component run {original.evaluation_run_id}",)})
    validate_result(result)
    write_json(output/f"{name}.result.json",result.model_dump(mode="json"))
    write_json(output/f"{name}.evidence.json",record)
    provenance.append({"scenario_id":original.scenario_id,"component":str(part),
        "component_run_id":original.evaluation_run_id,
        "original_result_sha256":hashlib.sha256((part/f"{name}.result.json").read_bytes()).hexdigest()})
    results.append(result);records.append(record)
with (output/"results.jsonl").open("x",encoding="utf-8") as target:
    target.write("\n".join(r.model_dump_json() for r in results)+"\n")
write_json(output/"run.json",{"evaluation_run_id":run_id,"implementation_sha":manifests[0]["implementation_sha"],
    "assembly_only":True,"new_model_calls":0,"component_runs":[str(p) for p in parts],
    "original_fixed_selection":selection["scenario_ids"],"component_manifests":manifests,
    "result_provenance":provenance,"human_calibrated":False})
report=aggregate(results,{r["scenario"]["scenario_id"]:Scenario.model_validate(r["scenario"]) for r in records})
report["regrade_usage"]=usage_totals([{**r,"model_calls":[]} for r in records])
write_json(output/"aggregate.json",report)
write_json(output/"completion.json",{"result_count":12,"agent_calls":0,"grader_calls":120,
    "grader_errors":sum(any("Grader unavailable" in n for n in r.notes) for r in results),
    "human_calibrated":False,"assembly_semantics":"verdicts unchanged; component run identities retained"})
labels_path=root/"calibration-v0.1-r2/labels.jsonl"
import_labels(output,labels_path,output/"human-comparison")
labels=[HumanLabel.model_validate_json(line) for line in labels_path.read_text(encoding="utf-8").splitlines()]
label_by_id={l.scenario_id:l for l in labels}
old_by_id={r.scenario_id:r for r in load_results(root/"development-baseline-v0.1-r2")}
oldcomparisons=[];deltas=[];reconciliations=[]
for new in results:
    old=old_by_id[new.scenario_id];label=label_by_id[new.scenario_id]
    assert old.subject==new.subject
    oldgrades={g.criterion:g for g in old.semantic_graders}
    newgrades={g.criterion:g for g in new.semantic_graders}
    oldcomparisons.append({"scenario_id":new.scenario_id,"trial_index":1,
        "criteria":{c:{"human":label.criteria[c],"model":oldgrades[c].judgment,
            "agreement":label.criteria[c]==oldgrades[c].judgment} for c in Criterion}})
    changed={c:{"old":oldgrades[c].judgment,"new":newgrades[c].judgment,
                 "human":label.criteria[c],"new_reason":newgrades[c].reason}
             for c in Criterion if oldgrades[c].judgment!=newgrades[c].judgment}
    deltas.append({"scenario_id":new.scenario_id,"old_whole":old.whole_intent_result,
        "new_whole":new.whole_intent_result,"human_whole":label.result,"criterion_changes":changed})
    record=next(r for r in records if r["scenario"]["scenario_id"]==new.scenario_id)
    raw={g["judgment"]["criterion"]:g["judgment"] for g in record["independent_grader_outputs"]}
    for c in Criterion:
        if raw[c]["judgment"]!=newgrades[c].judgment:
            reconciliations.append({"scenario_id":new.scenario_id,"criterion":c,
                "independent":raw[c]["judgment"],"reconciled":newgrades[c].judgment,
                "reason":newgrades[c].reason})
comparison=json.loads((output/"human-comparison/comparison.json").read_text(encoding="utf-8"))
oldwhole=sum(old_by_id[l.scenario_id].whole_intent_result==l.result for l in labels)
write_json(output/"old-vs-new.json",{"old_whole_agreement_count":oldwhole,"new_whole_agreement_count":
    comparison["whole_result_agreement"]["numerator"],"denominator":12,
    "old_criterion_agreement":{c:criterion_comparison(oldcomparisons,c) for c in Criterion},
    "new_criterion_agreement":comparison["criterion_agreement"],"scenario_verdict_changes":deltas,
    "post_grading_verdict_changes":reconciliations,
    "labels_sha256":hashlib.sha256(labels_path.read_bytes()).hexdigest(),"human_calibrated":False})
lines=["# Fixed-sample evaluator calibration comparison v0.2",
    "",f"Valid complete sample: 12 frozen Agent records; 120 real gpt-6-sol grader calls; zero new Agent calls.",
    "Grader: grader-v0.2.1; grader response schema v0.2; rubric v0.1 plus general guidance v0.2.",
    f"Implementation HEAD: {manifests[0]['implementation_sha']}. Human labels are unchanged.",
    "",f"Whole-result agreement: **{oldwhole}/12 -> {comparison['whole_result_agreement']['numerator']}/12**.",
    "","| Criterion | Old agreement | New agreement |","|---|---:|---:|"]
for c in Criterion:
    a=criterion_comparison(oldcomparisons,c)["agreement_count"]
    b=comparison["criterion_agreement"][c]["agreement_count"]
    lines.append(f"| {c} | {a}/12 ({a/12:.1%}) | {b}/12 ({b/12:.1%}) |")
lines.extend(["","## Every changed verdict","","Whole result and all changed criterion judgments are shown below. Unchanged cases follow."])
unchanged=[]
for delta in deltas:
    if delta["old_whole"]==delta["new_whole"] and not delta["criterion_changes"]:
        unchanged.append(delta["scenario_id"]);continue
    lines.extend(["",f"### {delta['scenario_id']}","",
        f"Whole: {delta['old_whole']} -> {delta['new_whole']} (human: {delta['human_whole']}).",""])
    for c,d in delta["criterion_changes"].items():
        lines.append(f"- {c}: {d['old']} -> {d['new']} (human: {d['human']}).")
lines.extend(["","Unchanged in every dimension: "+", ".join(unchanged)+".",
    "","## Remaining disagreements",""])
for c,data in comparison["criterion_agreement"].items():
    for d in data["disagreements"]:
        lines.append(f"- {d['scenario_id']} / {c}: human {d['human']}, model {d['model']}.")
lines.extend(["","## Independent grading and reconciliation","",
    "Each call received only general rubric/guidance and its criterion; no other grader verdict,",
    "human label, case-specific corpus disposition, or scenario identifier was supplied.",
    "Raw and reconciled outputs are preserved. Deterministic reconciliation links a qualified",
    "material defect to an exact reviewed candidate before declaring a clean PASS review a miss.",""])
for d in reconciliations:
    lines.append(f"- {d['scenario_id']} / {d['criterion']}: independent {d['independent']} -> reconciled {d['reconciled']}.")
lines.extend(["","## Specification and corpus decision","",
    "No corpus v0.2 was created. See ../../evaluation-v0.2/corpus-disposition-v0.2.md:",
    "the three frozen single-outcome expectations remain explicitly under specification review.",
    "Historical corpus, rubric, baselines and human labels were not rewritten.",
    "General guidance distinguishes logical contradiction from feasibility, requires external",
    "confirmation policy, limits context resolution to evidence granularity, and uses a material",
    "value-of-information test for clarification. Whole fidelity includes structured semantics.",
    "Whole classification defers only uncertain expectation-derived checks; hard defects and",
    "independent material failures remain FAIL.","","## Operational evidence","",
    "The seven-case grader-v0.2 pilot is INVALID because its combined instructions included",
    "case-specific documentation. It is retained but excluded entirely from agreement evidence.",
    "The corrected run stopped after six cases when the packaging build transiently dirtied the",
    "worktree. All sources and HEAD remained unchanged. Only its ungraded six-case suffix ran",
    "in a second component. This assembly includes all originally selected cases exactly once;",
    "both components and every paid call identity/hash are retained. No completed case was rerun.",
    "Provider schema acceptance passed; the final schema hash equals the accepted schema.",
    "The complete sample has no grader validation/provider errors.","","## Recommendation","",
    "Do not yet mark the grader fully human-calibrated. The weak dimensions and whole result",
    "improved materially, but three formerly perfect dimensions now disagree on one strength",
    "defect. The model treats that defect as coverage loss, unsupported inference, and unsupported",
    "provenance as well as polarity corruption; the human labels isolate it to strength/fidelity.",
    "Human review should settle those dimension boundaries without relabeling this measurement.",
    "This reused small sample cannot establish generalization or repeated-trial reliability.",
    "Next: review the remaining disagreements and accept the specification principles; then",
    "version the affected corpus contracts (including accepted terminal alternatives and explicit",
    "confirmation policy) and run broader Development/Validation before Agent tuning.",
    "human_calibrated remains false.","","## Validation","",
    "132 unit/integration tests passed. Ruff lint and format, mypy, Development corpus",
    "inspection, sdist and wheel build passed. The 34-case Development model run, Validation",
    "and HOLDOUT were not run in this task. Deterministic synthetic tests are plumbing evidence,",
    "not a claim of semantic model quality."])
(output/"comparison-report.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
print(json.dumps({"whole_old":oldwhole,"whole_new":comparison["whole_result_agreement"]["numerator"],
    "criterion_new":{c:d["agreement_count"] for c,d in comparison["criterion_agreement"].items()},
    "changed":deltas,"reconciled":reconciliations},ensure_ascii=False))

