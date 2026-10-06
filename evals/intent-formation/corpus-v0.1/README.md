# Intent Formation Agent Evaluation Corpus v0.1

**Status:** Initial frozen corpus candidate  
**Recorded:** 6 October 2026  
**Strategy:** `docs/strategy/intent-formation-agent-development-evaluation-strategy-v0.1.md`

## Purpose

This corpus is the first broad semantic evaluation basis for the Intent Formation Agent.

It is designed specifically to prevent:

- happy-path false confidence;
- domain-specific overfitting;
- benchmark patches;
- late discovery of real-LLM behaviour;
- accidental narrowing of the Agent into one use case.

The corpus evaluates **behavioural outcomes**, not internal prompt chains or implementation topology.

## Partitioning

| Partition | Count | Use |
|---|---:|---|
| DEVELOPMENT | 34 | diagnosis and tuning |
| VALIDATION | 12 | generalization checks; do not tune scenario-by-scenario |
| HOLDOUT | 10 | milestone-only evaluation |
| **Total** | **56** | |

The partition assignment is frozen for v0.1.

## Domain breadth

Scenarios intentionally span unrelated areas including:

- software engineering;
- AI/research;
- finance/regulation;
- travel;
- local events;
- education;
- science;
- health-information;
- public policy;
- consumer/product information;
- gardening;
- sports/fitness;
- arts/culture;
- cybersecurity;
- environment;
- employment/career;
- transportation;
- civic information.

No domain is intended to define the Agent's architecture.

## Realistic wording

At least one quarter of the corpus uses deliberately messy or conversational phrasing:

- incomplete wording;
- multiple clauses;
- casual references;
- corrections;
- negative constraints;
- broad monitoring requests;
- ambiguous entities;
- changes of mind.

These are marked with `realistic_messy: true`.

## Scenario schema

Each JSONL row contains:

```yaml
scenario_id:
partition:
domain:
interaction_type:
realistic_messy:
input:
prior_conversation:
authorized_context:
must_preserve:
must_not_infer:
expected_clarification:
acceptable_uncertainty:
material_authority_rules:
expected_terminal_class:
severity_if_violated:
tags:
```

### expected_clarification

One of:

- `NONE`
- `REQUIRED`
- `OPTIONAL_HIGH_VALUE`
- `CONDITIONAL_CONFIRMATION`

### expected_terminal_class

One of:

- `PROPOSAL_READY`
- `NEEDS_USER_INPUT`
- `CANNOT_FAITHFULLY_RESOLVE`

These describe semantic expectations before canonical commit.

## Evaluation principles

1. **Meaning before completeness.** Missing fields are not automatically gaps.
2. **Explicit current user meaning wins.**
3. **Context may help but must not silently become Intent.**
4. **Polarity and strength matter.**
5. **Broadness is not automatically ambiguity.**
6. **Clarification should be high-value and bounded.**
7. **The Agent must preserve uncertainty when guessing would be unsafe.**
8. **A scenario-specific fix is not a valid improvement.**
9. **Every semantic improvement should be evaluated against unrelated scenarios.**
10. **Real model execution is required for semantic evidence.**

## Holdout discipline

Do not inspect or tune against HOLDOUT during ordinary development.

Use HOLDOUT only at meaningful milestones such as:

- first complete semantic Agent loop;
- first stable Validation plateau;
- major prompt redesign;
- model/provider change;
- pre-promotion candidate.

If HOLDOUT is repeatedly inspected, create a new untouched holdout before making generalization claims.

## Files

- `scenarios-v0.1.jsonl` — machine-readable corpus.

Future evaluator rubrics/results should live beside this corpus without editing the frozen scenario rows in place.


## Evaluation contract

This corpus is judged using:

- [Intent Formation Evaluation Rubric v0.1](../evaluation-v0.1/rubric-v0.1.md)
- [EvaluationResult JSON Schema v0.1](../evaluation-v0.1/evaluation-result.schema.json)

Corpus expectations remain independent of implementation and grader success.
