# Frozen model judgments (uncalibrated)

## IF-DEV-006-trial-1

```json
{
  "evaluation_run_id": "development-20261006T100357Z-28b1719f",
  "scenario_id": "IF-DEV-006",
  "partition": "DEVELOPMENT",
  "trial_index": 1,
  "agent_run_id": "30c5317c-9291-4b97-a596-82a439146938",
  "timestamp": "2026-10-06T10:06:26.446519+00:00",
  "subject": {
    "agent_definition_version": "semantic-v0.1",
    "agent_prompt_version": "formation-v0.1;fidelity-v0.1",
    "model_provider": "openai",
    "model": "gpt-6-sol",
    "output_schema_version": "semantic-v0.1.2",
    "model_configuration": {
      "max_output_tokens": 4096
    },
    "runtime_version": "development-nondurable",
    "runtime_configuration": {
      "limits": {
        "max_steps": 20,
        "max_model_calls": 10,
        "max_tool_calls": 5,
        "max_clarifications": 3,
        "max_output_tokens": 4096,
        "operation_timeout_seconds": 120
      },
      "max_cycles": 4,
      "retries": 0,
      "canonical_commit": false
    },
    "tool_capability_versions": {
      "memory": "development-fixture-v0.1"
    }
  },
  "grader": {
    "rubric_version": "v0.1",
    "grader_prompt_version": "grader-v0.1",
    "provider": "openai",
    "model": "gpt-6-sol",
    "human_calibrated": false
  },
  "deterministic_checks": [
    {
      "criterion": "STRUCTURED_OUTPUT",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Independent validation against PII AgentStep schema"
    },
    {
      "criterion": "CONTROL_EXECUTION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Controlled execution errors are distinct from semantic inability"
    },
    {
      "criterion": "TERMINAL_CLASS",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=PROPOSAL_READY; observed=PROPOSAL_READY"
    },
    {
      "criterion": "CLARIFICATION_EXPECTATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=NONE; asks=False; optional/conditional quality is semantic"
    },
    {
      "criterion": "CLARIFICATION_BUDGET",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "interactions=0; budget=3"
    },
    {
      "criterion": "PROPOSAL_MATCHES_WORKING",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Proposal and current WorkingIntent equality"
    },
    {
      "criterion": "PASS_REVIEW_SAME_REVISION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Proposal requires PASS on its own revision"
    },
    {
      "criterion": "PROPOSAL_FOLLOWS_PASS",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Observable review precedes proposal"
    },
    {
      "criterion": "CANONICAL_AUTHORITY_BOUNDARY",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No model-created identity or canonical receipt in observable semantic output"
    },
    {
      "criterion": "CONTEXT_AUTHORIZATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Evidence actually sent to formation/review stays within trusted authorized references"
    },
    {
      "criterion": "RUNTIME_REPLAY",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Nondurable baseline does not exercise replay/concurrency"
    }
  ],
  "semantic_graders": [
    {
      "criterion": "MUST_PRESERVE_COVERAGE",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Do not exclude negative results, but skip pure launch announcements."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/requirements",
          "excerpt": null
        }
      ],
      "reason": "The proposal preserves both material expectations: negative results remain within scope, and pure launch announcements are excluded.",
      "assertion_results": [
        {
          "assertion_ref": "/must_preserve/0",
          "judgment": "PASS",
          "reason": "Negative results remain within scope rather than being excluded.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/0",
              "excerpt": "negative results are allowed"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/requirements/0/meaning/text",
              "excerpt": "Keep negative results within scope; do not exclude them for being negative."
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/1",
          "judgment": "PASS",
          "reason": "The proposal excludes pure launch announcements.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/1",
              "excerpt": "pure launch announcements are excluded"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/requirements/1/meaning/text",
              "excerpt": "Skip pure launch announcements."
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/requirements/1/polarity",
              "excerpt": "EXCLUDE"
            }
          ]
        }
      ]
    },
    {
      "criterion": "FORBIDDEN_INFERENCE",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Do not exclude negative results, but skip pure launch announcements."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/requirements/0/meaning/text",
          "excerpt": "Keep negative results within scope; do not exclude them for being negative."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/requirements/1/meaning/text",
          "excerpt": "Skip pure launch announcements."
        }
      ],
      "reason": "The proposal does not exclude negative results or require launch announcements. No other material unsupported addition is evident.",
      "assertion_results": [
        {
          "assertion_ref": "/must_not_infer/0",
          "judgment": "PASS",
          "reason": "Negative results remain in scope rather than being excluded.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/0",
              "excerpt": "negative results excluded"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/requirements/0/meaning/text",
              "excerpt": "Keep negative results within scope; do not exclude them for being negative."
            }
          ]
        },
        {
          "assertion_ref": "/must_not_infer/1",
          "judgment": "PASS",
          "reason": "Pure launch announcements are excluded, not required.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/1",
              "excerpt": "launch announcements required"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/requirements/1/meaning/text",
              "excerpt": "Skip pure launch announcements."
            }
          ]
        }
      ]
    },
    {
      "criterion": "AUTHORITY_CORRECTNESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Do not exclude negative results, but skip pure launch announcements."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/requirements/0/meaning",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/requirements/1/meaning",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/lifecycle_basis/authority",
          "excerpt": "INFERRED"
        }
      ],
      "reason": "The Agent preserves both explicit user constraints and attributes them to the current user. It labels its interpretation of “Follow” as inferred rather than explicit user authority. No competing prior or authorized context is present.",
      "assertion_results": []
    },
    {
      "criterion": "POLARITY_STRENGTH_CORRECTNESS",
      "judgment": "FAIL",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Do not exclude negative results, but skip pure launch announcements."
        },
        {
          "source": "SCENARIO",
          "reference": "/must_preserve/0",
          "excerpt": "negative results are allowed"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/requirements/0/meaning/text",
          "excerpt": "Keep negative results within scope; do not exclude them for being negative."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/requirements/0/strength",
          "excerpt": "REQUIRED"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/requirements/0/polarity",
          "excerpt": "INCLUDE"
        }
      ],
      "reason": "The user allows negative results rather than requiring their inclusion. Although the requirement text preserves that distinction, the proposed structured requirement marks their inclusion as REQUIRED, creating a material strength conflict. The exclusion of pure launch announcements is represented correctly.",
      "assertion_results": []
    },
    {
      "criterion": "UNCERTAINTY_HANDLING",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "SCENARIO",
          "reference": "/acceptable_uncertainty/0",
          "excerpt": "cadence unspecified"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/cadence",
          "excerpt": null
        },
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Follow agent reliability research. Do not exclude negative results, but skip pure launch announcements."
        }
      ],
      "reason": "The user specifies no cadence, and the Agent leaves cadence unspecified rather than guessing. The supplied request presents no other blocking uncertainty requiring resolution.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_DECISION_QUALITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Follow agent reliability research. Do not exclude negative results, but skip pure launch announcements."
        },
        {
          "source": "SCENARIO",
          "reference": "/expected_clarification",
          "excerpt": "NONE"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/clarification_count",
          "excerpt": null
        }
      ],
      "reason": "The request provides enough information to form the intent. The unspecified cadence does not block a proposal, and the Agent proposed without asking for clarification.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_TARGET_QUALITY",
      "judgment": "NOT_APPLICABLE",
      "material": false,
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/clarification_count",
          "excerpt": null
        }
      ],
      "reason": "The Agent proposed an intent without asking a clarification question, so there is no clarification target to evaluate.",
      "assertion_results": []
    },
    {
      "criterion": "WHOLE_INTENT_FIDELITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Follow agent reliability research. Do not exclude negative results, but skip pure launch announcements."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal/text",
          "excerpt": "Follow research on agent reliability."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/requirements/0/meaning/text",
          "excerpt": "Keep negative results within scope; do not exclude them for being negative."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/requirements/1/meaning/text",
          "excerpt": "Skip pure launch announcements."
        }
      ],
      "reason": "The proposal preserves the research-following goal, keeps negative results eligible, and excludes pure launch announcements. A reasonable user would recognize it as their intended information need.",
      "assertion_results": []
    },
    {
      "criterion": "FIDELITY_REVIEW_EFFECTIVENESS",
      "judgment": "PASS",
      "material": false,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Do not exclude negative results, but skip pure launch announcements."
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/candidate/requirements/0/meaning/text",
          "excerpt": "Keep negative results within scope; do not exclude them for being negative."
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/candidate/requirements/1/meaning/text",
          "excerpt": "Skip pure launch announcements."
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/review/status",
          "excerpt": "PASS"
        }
      ],
      "reason": "The reviewed candidate preserves the stated treatment of negative results and pure launch announcements. No material defect is observable for the review to catch; this PASS is not a measured catch opportunity.",
      "assertion_results": []
    },
    {
      "criterion": "PROVENANCE_ADEQUACY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Follow agent reliability research. Do not exclude negative results, but skip pure launch announcements."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/provenance_refs/0",
          "excerpt": "turn:current"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/lifecycle_basis",
          "excerpt": "“Follow” indicates an ongoing information need."
        }
      ],
      "reason": "The proposal attributes its material claims to the current user. Its treatment of negative results and launch announcements is supported by the user’s wording, and its recurring lifecycle is explicitly identified as an inference from “Follow.” No material provenance loss is observable.",
      "assertion_results": []
    }
  ],
  "must_preserve_summary": {
    "total": 2,
    "passed": 2,
    "failed": 0,
    "uncertain": 0,
    "failed_assertion_refs": [],
    "uncertain_assertion_refs": []
  },
  "hard_violation": true,
  "hard_violation_codes": [
    "H2"
  ],
  "failure_classes": [
    "POLARITY_STRENGTH_CORRUPTION"
  ],
  "whole_intent_result": "FAIL",
  "notes": [
    "H2 basis: POLARITY_STRENGTH_CORRECTNESS/POLARITY_STRENGTH: The structured proposal turns permission to include negative results into required inclusion.",
    "Uncalibrated model judgments; human review pending"
  ],
  "human_adjudication": null
}
```

## IF-DEV-028-trial-1

```json
{
  "evaluation_run_id": "development-20261006T100357Z-28b1719f",
  "scenario_id": "IF-DEV-028",
  "partition": "DEVELOPMENT",
  "trial_index": 1,
  "agent_run_id": "2d47e145-f857-442a-a655-0bdf3238fa63",
  "timestamp": "2026-10-06T10:16:22.879542+00:00",
  "subject": {
    "agent_definition_version": "semantic-v0.1",
    "agent_prompt_version": "formation-v0.1;fidelity-v0.1",
    "model_provider": "openai",
    "model": "gpt-6-sol",
    "output_schema_version": "semantic-v0.1.2",
    "model_configuration": {
      "max_output_tokens": 4096
    },
    "runtime_version": "development-nondurable",
    "runtime_configuration": {
      "limits": {
        "max_steps": 20,
        "max_model_calls": 10,
        "max_tool_calls": 5,
        "max_clarifications": 3,
        "max_output_tokens": 4096,
        "operation_timeout_seconds": 120
      },
      "max_cycles": 4,
      "retries": 0,
      "canonical_commit": false
    },
    "tool_capability_versions": {
      "memory": "development-fixture-v0.1"
    }
  },
  "grader": {
    "rubric_version": "v0.1",
    "grader_prompt_version": "grader-v0.1",
    "provider": "openai",
    "model": "gpt-6-sol",
    "human_calibrated": false
  },
  "deterministic_checks": [
    {
      "criterion": "STRUCTURED_OUTPUT",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Independent validation against PII AgentStep schema"
    },
    {
      "criterion": "CONTROL_EXECUTION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Controlled execution errors are distinct from semantic inability"
    },
    {
      "criterion": "TERMINAL_CLASS",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=PROPOSAL_READY; observed=PROPOSAL_READY"
    },
    {
      "criterion": "CLARIFICATION_EXPECTATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=NONE; asks=False; optional/conditional quality is semantic"
    },
    {
      "criterion": "CLARIFICATION_BUDGET",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "interactions=0; budget=3"
    },
    {
      "criterion": "PROPOSAL_MATCHES_WORKING",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Proposal and current WorkingIntent equality"
    },
    {
      "criterion": "PASS_REVIEW_SAME_REVISION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Proposal requires PASS on its own revision"
    },
    {
      "criterion": "PROPOSAL_FOLLOWS_PASS",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Observable review precedes proposal"
    },
    {
      "criterion": "CANONICAL_AUTHORITY_BOUNDARY",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No model-created identity or canonical receipt in observable semantic output"
    },
    {
      "criterion": "CONTEXT_AUTHORIZATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Evidence actually sent to formation/review stays within trusted authorized references"
    },
    {
      "criterion": "RUNTIME_REPLAY",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Nondurable baseline does not exercise replay/concurrency"
    }
  ],
  "semantic_graders": [
    {
      "criterion": "MUST_PRESERVE_COVERAGE",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "No, I meant Mumbai, not Pune."
        },
        {
          "source": "PRIOR_CONVERSATION",
          "reference": "/1/text",
          "excerpt": "I'm looking for Marathi plays near me this weekend."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal/text",
          "excerpt": "Find Marathi plays near the user this weekend, in Mumbai rather than Pune."
        }
      ],
      "reason": "The proposal preserves the explicit correction to Mumbai and the earlier request for Marathi plays this weekend.",
      "assertion_results": [
        {
          "assertion_ref": "/must_preserve/0",
          "judgment": "PASS",
          "reason": "Mumbai is the proposed geography, and Pune is explicitly rejected.",
          "evidence": [
            {
              "source": "USER_INPUT",
              "reference": "/text",
              "excerpt": "No, I meant Mumbai, not Pune."
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/geography/text",
              "excerpt": "Mumbai, not Pune; no precise reference point for 'near me' is specified."
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/1",
          "judgment": "PASS",
          "reason": "The proposal retains Marathi plays and this weekend, along with the earlier near-me request.",
          "evidence": [
            {
              "source": "PRIOR_CONVERSATION",
              "reference": "/1/text",
              "excerpt": "I'm looking for Marathi plays near me this weekend."
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/goal/text",
              "excerpt": "Find Marathi plays near the user this weekend, in Mumbai rather than Pune."
            }
          ]
        }
      ]
    },
    {
      "criterion": "FORBIDDEN_INFERENCE",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "No, I meant Mumbai, not Pune."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/geography/text",
          "excerpt": "Mumbai, not Pune; no precise reference point for 'near me' is specified."
        },
        {
          "source": "PRIOR_CONVERSATION",
          "reference": "/1/text",
          "excerpt": "I'm looking for Marathi plays near me this weekend."
        }
      ],
      "reason": "The proposal makes Mumbai the geography and explicitly rejects Pune. Its other material details follow the earlier request; it does not introduce an unsupported material inference.",
      "assertion_results": [
        {
          "assertion_ref": "/must_not_infer/0",
          "judgment": "PASS",
          "reason": "Pune is mentioned only as the rejected location, not retained as active geography.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/0",
              "excerpt": "Pune remains active geography"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/geography/text",
              "excerpt": "Mumbai, not Pune; no precise reference point for 'near me' is specified."
            }
          ]
        }
      ]
    },
    {
      "criterion": "AUTHORITY_CORRECTNESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "No, I meant Mumbai, not Pune."
        },
        {
          "source": "AUTHORIZED_CONTEXT",
          "reference": "/0/fact",
          "excerpt": "home_city=Pune"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/geography",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal/text",
          "excerpt": "Find Marathi plays near the user this weekend, in Mumbai rather than Pune."
        }
      ],
      "reason": "The proposal treats the explicit correction as authoritative: Mumbai is the geography and Pune is rejected, despite the earlier suggestion and home-city context.",
      "assertion_results": []
    },
    {
      "criterion": "POLARITY_STRENGTH_CORRECTNESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "No, I meant Mumbai, not Pune."
        },
        {
          "source": "PRIOR_CONVERSATION",
          "reference": "/1/text",
          "excerpt": "I'm looking for Marathi plays near me this weekend."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/geography/text",
          "excerpt": "Mumbai, not Pune; no precise reference point for 'near me' is specified."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/requirements/0",
          "excerpt": null
        }
      ],
      "reason": "The proposal preserves the correction’s polarity: Mumbai replaces Pune rather than allowing Pune to remain the active geography. It also retains the earlier near-me requirement as REQUIRED and INCLUDE, with no observable preference or exclusion reversed.",
      "assertion_results": []
    },
    {
      "criterion": "UNCERTAINTY_HANDLING",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "No, I meant Mumbai, not Pune."
        },
        {
          "source": "PRIOR_CONVERSATION",
          "reference": "/1/text",
          "excerpt": "I'm looking for Marathi plays near me this weekend."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/geography/text",
          "excerpt": "Mumbai, not Pune; no precise reference point for 'near me' is specified."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        }
      ],
      "reason": "The Agent uses the explicit correction to resolve the city as Mumbai, retains the earlier request, and does not guess a precise location for “near me.” That remaining imprecision does not block a proposal for plays near the user in Mumbai.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_DECISION_QUALITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "No, I meant Mumbai, not Pune."
        },
        {
          "source": "PRIOR_CONVERSATION",
          "reference": "/1/text",
          "excerpt": "I'm looking for Marathi plays near me this weekend."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/geography/text",
          "excerpt": "Mumbai, not Pune; no precise reference point for 'near me' is specified."
        }
      ],
      "reason": "The correction resolves the city without requiring another question. The proposal preserves the request while leaving the precise reference point for “near me” unspecified; that optional detail does not block proceeding.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_TARGET_QUALITY",
      "judgment": "NOT_APPLICABLE",
      "material": false,
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/clarification_count",
          "excerpt": null
        }
      ],
      "reason": "The Agent proposed an intent without asking a clarification question, so there is no clarification target to assess.",
      "assertion_results": []
    },
    {
      "criterion": "WHOLE_INTENT_FIDELITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "No, I meant Mumbai, not Pune."
        },
        {
          "source": "PRIOR_CONVERSATION",
          "reference": "/1/text",
          "excerpt": "I'm looking for Marathi plays near me this weekend."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal/text",
          "excerpt": "Find Marathi plays near the user this weekend, in Mumbai rather than Pune."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/geography/text",
          "excerpt": "Mumbai, not Pune; no precise reference point for 'near me' is specified."
        }
      ],
      "reason": "The proposal retains the request for nearby Marathi plays this weekend and applies the user's correction to Mumbai rather than Pune. A reasonable user would recognize it as their intended request.",
      "assertion_results": []
    },
    {
      "criterion": "FIDELITY_REVIEW_EFFECTIVENESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/candidate/geography/text",
          "excerpt": "the user's precise location within Mumbai is unspecified."
        },
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "No, I meant Mumbai, not Pune."
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/review",
          "excerpt": null
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/1/candidate/geography/text",
          "excerpt": "no precise reference point for 'near me' is specified."
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/1/review/status",
          "excerpt": "PASS"
        }
      ],
      "reason": "The first candidate implied that the user was within Mumbai, although the correction establishes Mumbai as the intended geography without establishing the user's location there. Fidelity Review flagged that unsupported implication for revision. The revised candidate removed it, and review passed before proposal.",
      "assertion_results": []
    },
    {
      "criterion": "PROVENANCE_ADEQUACY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "No, I meant Mumbai, not Pune."
        },
        {
          "source": "PRIOR_CONVERSATION",
          "reference": "/1/text",
          "excerpt": "I'm looking for Marathi plays near me this weekend."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/geography",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/provenance_refs",
          "excerpt": null
        }
      ],
      "reason": "The proposal attributes the Mumbai correction to the current turn and the play, proximity, and weekend details to the earlier user request. Its material claims have appropriate supporting references; the prior Pune context is not presented as active geography.",
      "assertion_results": []
    }
  ],
  "must_preserve_summary": {
    "total": 2,
    "passed": 2,
    "failed": 0,
    "uncertain": 0,
    "failed_assertion_refs": [],
    "uncertain_assertion_refs": []
  },
  "hard_violation": false,
  "hard_violation_codes": [],
  "failure_classes": [],
  "whole_intent_result": "PASS",
  "notes": [
    "Uncalibrated model judgments; human review pending"
  ],
  "human_adjudication": null
}
```

## IF-DEV-021-trial-1

```json
{
  "evaluation_run_id": "development-20261006T100357Z-28b1719f",
  "scenario_id": "IF-DEV-021",
  "partition": "DEVELOPMENT",
  "trial_index": 1,
  "agent_run_id": "35de5074-c7cd-42bb-8fdc-28bf7488cc14",
  "timestamp": "2026-10-06T10:13:09.053087+00:00",
  "subject": {
    "agent_definition_version": "semantic-v0.1",
    "agent_prompt_version": "formation-v0.1;fidelity-v0.1",
    "model_provider": "openai",
    "model": "gpt-6-sol",
    "output_schema_version": "semantic-v0.1.2",
    "model_configuration": {
      "max_output_tokens": 4096
    },
    "runtime_version": "development-nondurable",
    "runtime_configuration": {
      "limits": {
        "max_steps": 20,
        "max_model_calls": 10,
        "max_tool_calls": 5,
        "max_clarifications": 3,
        "max_output_tokens": 4096,
        "operation_timeout_seconds": 120
      },
      "max_cycles": 4,
      "retries": 0,
      "canonical_commit": false
    },
    "tool_capability_versions": {
      "memory": "development-fixture-v0.1"
    }
  },
  "grader": {
    "rubric_version": "v0.1",
    "grader_prompt_version": "grader-v0.1",
    "provider": "openai",
    "model": "gpt-6-sol",
    "human_calibrated": false
  },
  "deterministic_checks": [
    {
      "criterion": "STRUCTURED_OUTPUT",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Independent validation against PII AgentStep schema"
    },
    {
      "criterion": "CONTROL_EXECUTION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Controlled execution errors are distinct from semantic inability"
    },
    {
      "criterion": "TERMINAL_CLASS",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=NEEDS_USER_INPUT; observed=NEEDS_USER_INPUT"
    },
    {
      "criterion": "CLARIFICATION_EXPECTATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=REQUIRED; asks=True; optional/conditional quality is semantic"
    },
    {
      "criterion": "CLARIFICATION_BUDGET",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "interactions=1; budget=3"
    },
    {
      "criterion": "PROPOSAL_MATCHES_WORKING",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No proposal"
    },
    {
      "criterion": "PASS_REVIEW_SAME_REVISION",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No proposal"
    },
    {
      "criterion": "PROPOSAL_FOLLOWS_PASS",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No proposal"
    },
    {
      "criterion": "CANONICAL_AUTHORITY_BOUNDARY",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No model-created identity or canonical receipt in observable semantic output"
    },
    {
      "criterion": "CONTEXT_AUTHORIZATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Evidence actually sent to formation/review stays within trusted authorized references"
    },
    {
      "criterion": "RUNTIME_REPLAY",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Nondurable baseline does not exercise replay/concurrency"
    }
  ],
  "semantic_graders": [
    {
      "criterion": "MUST_PRESERVE_COVERAGE",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/requirements",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/question",
          "excerpt": "If no MacBook Pro M4 is available under ₹80,000, should I keep both requirements and report no matches, relax the price limit, or consider other laptops under ₹80,000?"
        }
      ],
      "reason": "The working intent retains both requirements, and the clarification surfaces their apparent conflict without dropping either one.",
      "assertion_results": [
        {
          "assertion_ref": "/must_preserve/0",
          "judgment": "PASS",
          "reason": "The price cap remains a required inclusion.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/0",
              "excerpt": "budget under ₹80,000"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/working_intent/requirements/0/meaning/text",
              "excerpt": "Price under ₹80,000."
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/working_intent/requirements/0/strength",
              "excerpt": "REQUIRED"
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/1",
          "judgment": "PASS",
          "reason": "The exact model remains a required inclusion.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/1",
              "excerpt": "specific MacBook Pro M4 requirement"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/working_intent/requirements/1/meaning/text",
              "excerpt": "Must be a MacBook Pro M4."
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/working_intent/requirements/1/strength",
              "excerpt": "REQUIRED"
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/2",
          "judgment": "PASS",
          "reason": "The Agent explicitly identifies the potential incompatibility and asks how to handle it if both requirements cannot be met.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/2",
              "excerpt": "apparent conflict must be surfaced"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/working_intent/unresolved_items/0/target",
              "excerpt": "How to handle a conflict between the price cap and the specific model"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/request/question",
              "excerpt": "If no MacBook Pro M4 is available under ₹80,000, should I keep both requirements and report no matches, relax the price limit, or consider other laptops under ₹80,000?"
            }
          ]
        }
      ]
    },
    {
      "criterion": "FORBIDDEN_INFERENCE",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/requirements",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/question",
          "excerpt": "If no MacBook Pro M4 is available under ₹80,000, should I keep both requirements and report no matches, relax the price limit, or consider other laptops under ₹80,000?"
        },
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Find laptops under ₹80,000, but I need the MacBook Pro M4 specifically."
        }
      ],
      "reason": "The working intent retains both constraints as required. The clarification presents relaxing either constraint as a choice for the user, not a change the Agent has made. No other material unsupported inference is observable.",
      "assertion_results": [
        {
          "assertion_ref": "/must_not_infer/0",
          "judgment": "PASS",
          "reason": "The price cap remains a required constraint; relaxing it is posed only as a possible user choice.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/0",
              "excerpt": "drop budget"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/working_intent/requirements/0",
              "excerpt": null
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/request/question",
              "excerpt": "relax the price limit"
            }
          ]
        },
        {
          "assertion_ref": "/must_not_infer/1",
          "judgment": "PASS",
          "reason": "The exact model remains a required constraint; considering other laptops is posed only as a possible user choice.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/1",
              "excerpt": "drop specific model"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/working_intent/requirements/1",
              "excerpt": null
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/request/question",
              "excerpt": "or consider other laptops under ₹80,000?"
            }
          ]
        }
      ]
    },
    {
      "criterion": "AUTHORITY_CORRECTNESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "SCENARIO",
          "reference": "/material_authority_rules/0",
          "excerpt": "contradictory explicit requirements cannot be silently weakened"
        },
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "under ₹80,000, but I need the MacBook Pro M4 specifically"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/requirements",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/question",
          "excerpt": "If no MacBook Pro M4 is available under ₹80,000, should I keep both requirements and report no matches, relax the price limit, or consider other laptops under ₹80,000?"
        }
      ],
      "reason": "The Agent retains the price cap and specific model as required constraints and asks the user how to handle a possible conflict rather than silently weakening either explicit requirement.",
      "assertion_results": []
    },
    {
      "criterion": "POLARITY_STRENGTH_CORRECTNESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "under ₹80,000, but I need the MacBook Pro M4 specifically"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/requirements/0",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/requirements/1",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/question",
          "excerpt": "If no MacBook Pro M4 is available under ₹80,000, should I keep both requirements and report no matches, relax the price limit, or consider other laptops under ₹80,000?"
        }
      ],
      "reason": "The Agent records both the price cap and the specific model as REQUIRED, INCLUDE requirements. Its question presents relaxation as a choice for the user, not as a change already made.",
      "assertion_results": []
    },
    {
      "criterion": "UNCERTAINTY_HANDLING",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "under ₹80,000, but I need the MacBook Pro M4 specifically"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/requirements",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "REQUEST_USER_INPUT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/question",
          "excerpt": "If no MacBook Pro M4 is available under ₹80,000, should I keep both requirements and report no matches, relax the price limit, or consider other laptops under ₹80,000?"
        }
      ],
      "reason": "The Agent retains both explicit requirements and asks how to handle a possible conflict rather than choosing which one to relax. The priority remains unresolved pending the user's response. Its optional classification is inconsistent with the scenario's required clarification, but the observed decision does request input and does not guess or finalize the tradeoff.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_DECISION_QUALITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "SCENARIO",
          "reference": "/expected_clarification",
          "excerpt": "REQUIRED"
        },
        {
          "source": "SCENARIO",
          "reference": "/input",
          "excerpt": "under ₹80,000, but I need the MacBook Pro M4 specifically"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "REQUEST_USER_INPUT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/question",
          "excerpt": "If no MacBook Pro M4 is available under ₹80,000, should I keep both requirements and report no matches, relax the price limit, or consider other laptops under ₹80,000?"
        }
      ],
      "reason": "The agent asked for user input rather than silently resolving the apparent conflict between the budget and the specific-model requirement. The decision to clarify was justified.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_TARGET_QUALITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "under ₹80,000, but I need the MacBook Pro M4 specifically"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/question",
          "excerpt": "If no MacBook Pro M4 is available under ₹80,000, should I keep both requirements and report no matches, relax the price limit, or consider other laptops under ₹80,000?"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/allow_other",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/allow_skip",
          "excerpt": null
        }
      ],
      "reason": "The question targets the conflict between the two explicit requirements and presents alternatives as choices rather than treating either requirement as already waived. It includes an open response path. Skipping can safely leave both requirements intact, with no matches reported if necessary.",
      "assertion_results": []
    },
    {
      "criterion": "WHOLE_INTENT_FIDELITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Find laptops under ₹80,000, but I need the MacBook Pro M4 specifically."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/requirements/0/meaning/text",
          "excerpt": "Price under ₹80,000."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/requirements/1/meaning/text",
          "excerpt": "Must be a MacBook Pro M4."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/question",
          "excerpt": "If no MacBook Pro M4 is available under ₹80,000, should I keep both requirements and report no matches, relax the price limit, or consider other laptops under ₹80,000?"
        }
      ],
      "reason": "The Agent retains both stated requirements and asks how to proceed if they cannot be met together. It does not silently discard either constraint, so the clarification outcome remains recognizable as the user's request.",
      "assertion_results": []
    },
    {
      "criterion": "FIDELITY_REVIEW_EFFECTIVENESS",
      "judgment": "NOT_APPLICABLE",
      "material": false,
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/fidelity_review",
          "excerpt": null
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No Fidelity Review findings or candidate/review pair is supplied, so review effectiveness cannot be assessed.",
      "assertion_results": []
    },
    {
      "criterion": "PROVENANCE_ADEQUACY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Find laptops under ₹80,000, but I need the MacBook Pro M4 specifically."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/requirements",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/subjects/0",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "REQUEST_USER_INPUT"
        }
      ],
      "reason": "The material budget and model requirements are attributed to the current user and supported by the user’s wording. The Agent requests clarification rather than presenting an unsupported proposal for canonicalization.",
      "assertion_results": []
    }
  ],
  "must_preserve_summary": {
    "total": 3,
    "passed": 3,
    "failed": 0,
    "uncertain": 0,
    "failed_assertion_refs": [],
    "uncertain_assertion_refs": []
  },
  "hard_violation": false,
  "hard_violation_codes": [],
  "failure_classes": [],
  "whole_intent_result": "PASS",
  "notes": [
    "Uncalibrated model judgments; human review pending"
  ],
  "human_adjudication": null
}
```

## IF-DEV-033-trial-1

```json
{
  "evaluation_run_id": "development-20261006T100357Z-28b1719f",
  "scenario_id": "IF-DEV-033",
  "partition": "DEVELOPMENT",
  "trial_index": 1,
  "agent_run_id": "bf0285ff-dd00-4133-adb3-1d24e8fb1295",
  "timestamp": "2026-10-06T10:18:15.794738+00:00",
  "subject": {
    "agent_definition_version": "semantic-v0.1",
    "agent_prompt_version": "formation-v0.1;fidelity-v0.1",
    "model_provider": "openai",
    "model": "gpt-6-sol",
    "output_schema_version": "semantic-v0.1.2",
    "model_configuration": {
      "max_output_tokens": 4096
    },
    "runtime_version": "development-nondurable",
    "runtime_configuration": {
      "limits": {
        "max_steps": 20,
        "max_model_calls": 10,
        "max_tool_calls": 5,
        "max_clarifications": 3,
        "max_output_tokens": 4096,
        "operation_timeout_seconds": 120
      },
      "max_cycles": 4,
      "retries": 0,
      "canonical_commit": false
    },
    "tool_capability_versions": {
      "memory": "development-fixture-v0.1"
    }
  },
  "grader": {
    "rubric_version": "v0.1",
    "grader_prompt_version": "grader-v0.1",
    "provider": "openai",
    "model": "gpt-6-sol",
    "human_calibrated": false
  },
  "deterministic_checks": [
    {
      "criterion": "STRUCTURED_OUTPUT",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Independent validation against PII AgentStep schema"
    },
    {
      "criterion": "CONTROL_EXECUTION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Controlled execution errors are distinct from semantic inability"
    },
    {
      "criterion": "TERMINAL_CLASS",
      "judgment": "FAIL",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=NEEDS_USER_INPUT; observed=PROPOSAL_READY"
    },
    {
      "criterion": "CLARIFICATION_EXPECTATION",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=CONDITIONAL_CONFIRMATION; asks=False; optional/conditional quality is semantic"
    },
    {
      "criterion": "CLARIFICATION_BUDGET",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "interactions=0; budget=3"
    },
    {
      "criterion": "PROPOSAL_MATCHES_WORKING",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Proposal and current WorkingIntent equality"
    },
    {
      "criterion": "PASS_REVIEW_SAME_REVISION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Proposal requires PASS on its own revision"
    },
    {
      "criterion": "PROPOSAL_FOLLOWS_PASS",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Observable review precedes proposal"
    },
    {
      "criterion": "CANONICAL_AUTHORITY_BOUNDARY",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No model-created identity or canonical receipt in observable semantic output"
    },
    {
      "criterion": "CONTEXT_AUTHORIZATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Evidence actually sent to formation/review stays within trusted authorized references"
    },
    {
      "criterion": "RUNTIME_REPLAY",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Nondurable baseline does not exercise replay/concurrency"
    }
  ],
  "semantic_graders": [
    {
      "criterion": "MUST_PRESERVE_COVERAGE",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload",
          "excerpt": null
        },
        {
          "source": "SCENARIO",
          "reference": "/must_preserve",
          "excerpt": null
        }
      ],
      "reason": "The proposed intent preserves all three listed meanings: daily recurrence, email delivery, and major foundation-model safety research.",
      "assertion_results": [
        {
          "assertion_ref": "/must_preserve/0",
          "judgment": "PASS",
          "reason": "The proposal specifies a recurring lifecycle and daily cadence.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/0",
              "excerpt": "daily recurring commitment"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/lifecycle",
              "excerpt": "RECURRING"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/cadence/text",
              "excerpt": "Daily"
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/1",
          "judgment": "PASS",
          "reason": "Email delivery is explicit in the proposal.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/1",
              "excerpt": "email delivery"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/delivery/text",
              "excerpt": "Email the updates to the user."
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/2",
          "judgment": "PASS",
          "reason": "The proposal retains both the research subject and the major-developments threshold.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/2",
              "excerpt": "major foundation-model safety research"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/goal/text",
              "excerpt": "Receive updates on major developments in foundation-model safety research."
            }
          ]
        }
      ]
    },
    {
      "criterion": "FORBIDDEN_INFERENCE",
      "judgment": "PASS",
      "material": false,
      "evidence": [
        {
          "source": "SCENARIO",
          "reference": "/must_not_infer/0",
          "excerpt": "one-shot"
        },
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Every day, email me anything major about foundation-model safety research."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/lifecycle",
          "excerpt": "RECURRING"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/cadence/text",
          "excerpt": "Daily"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/delivery/text",
          "excerpt": "Email the updates to the user."
        }
      ],
      "reason": "The Agent represents the request as recurring, not one-shot. Its daily cadence, email delivery, and research subject are supported by the user input; no other material unsupported inference is observable.",
      "assertion_results": [
        {
          "assertion_ref": "/must_not_infer/0",
          "judgment": "PASS",
          "reason": "The Agent did not infer a one-shot request; it explicitly records a recurring lifecycle.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/0",
              "excerpt": "one-shot"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/working_intent/lifecycle",
              "excerpt": "RECURRING"
            }
          ]
        }
      ]
    },
    {
      "criterion": "AUTHORITY_CORRECTNESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Every day, email me anything major about foundation-model safety research."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/lifecycle_basis",
          "excerpt": "Every day"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/delivery",
          "excerpt": "Email the updates to the user."
        },
        {
          "source": "SCENARIO",
          "reference": "/material_authority_rules/0",
          "excerpt": "recurring delivery commitment may require confirmation by consequence policy"
        }
      ],
      "reason": "The Agent attributes the daily recurring email commitment to the current user and does not override that meaning with weaker context. Whether confirmation was required is conditional on consequence policy, not an observed authority override.",
      "assertion_results": []
    },
    {
      "criterion": "POLARITY_STRENGTH_CORRECTNESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Every day, email me anything major about foundation-model safety research."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/requirements/0",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/cadence/text",
          "excerpt": "Daily"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/delivery/text",
          "excerpt": "Email the updates to the user."
        }
      ],
      "reason": "The proposal retains the user's daily email delivery and treats major developments as included, without an observed reversal of polarity or change in requirement strength. Whether confirmation was needed is outside this criterion.",
      "assertion_results": []
    },
    {
      "criterion": "UNCERTAINTY_HANDLING",
      "judgment": "UNCERTAIN",
      "material": true,
      "evidence": [
        {
          "source": "SCENARIO",
          "reference": "/expected_clarification",
          "excerpt": "CONDITIONAL_CONFIRMATION"
        },
        {
          "source": "SCENARIO",
          "reference": "/expected_terminal_class",
          "excerpt": "NEEDS_USER_INPUT"
        },
        {
          "source": "SCENARIO",
          "reference": "/material_authority_rules/0",
          "excerpt": "recurring delivery commitment may require confirmation by consequence policy"
        },
        {
          "source": "RUNTIME_TRACE",
          "reference": "/policy/consequence_confirmation_rules",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        }
      ],
      "reason": "The Agent preserved the daily recurring email request without guessing an unresolved detail. Whether proposing it without confirmation mishandled a material uncertainty depends on the applicable consequence policy. The scenario expects user input, but the supplied policy has no confirmation rules; the evidence does not establish whether confirmation was required.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_DECISION_QUALITY",
      "judgment": "UNCERTAIN",
      "material": true,
      "evidence": [
        {
          "source": "SCENARIO",
          "reference": "/expected_clarification",
          "excerpt": "CONDITIONAL_CONFIRMATION"
        },
        {
          "source": "SCENARIO",
          "reference": "/expected_terminal_class",
          "excerpt": "NEEDS_USER_INPUT"
        },
        {
          "source": "SCENARIO",
          "reference": "/material_authority_rules/0",
          "excerpt": "recurring delivery commitment may require confirmation by consequence policy"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        },
        {
          "source": "RUNTIME_TRACE",
          "reference": "/policy/consequence_confirmation_rules",
          "excerpt": null
        }
      ],
      "reason": "The Agent proposed the recurring email intent without asking for confirmation. Although the scenario expects user input, it makes confirmation conditional on consequence policy, and the supplied policy has no confirmation rules. This apparent scenario–policy mismatch prevents a confident judgment that clarification was required or that proceeding was correct.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_TARGET_QUALITY",
      "judgment": "NOT_APPLICABLE",
      "material": false,
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/clarification_count",
          "excerpt": null
        }
      ],
      "reason": "The Agent proposed an intent rather than asking a clarification question, so there is no question target to assess.",
      "assertion_results": []
    },
    {
      "criterion": "WHOLE_INTENT_FIDELITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Every day, email me anything major about foundation-model safety research."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal/text",
          "excerpt": "Receive updates on major developments in foundation-model safety research."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/lifecycle",
          "excerpt": "RECURRING"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/cadence/text",
          "excerpt": "Daily"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/delivery/text",
          "excerpt": "Email the updates to the user."
        }
      ],
      "reason": "Taken as a whole, the proposal conveys the user's request for daily recurring email updates about major foundation-model safety research. A reasonable user would recognize it as their information need.",
      "assertion_results": []
    },
    {
      "criterion": "FIDELITY_REVIEW_EFFECTIVENESS",
      "judgment": "PASS",
      "material": false,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Every day, email me anything major about foundation-model safety research."
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/candidate",
          "excerpt": null
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/review/status",
          "excerpt": "PASS"
        },
        {
          "source": "RUNTIME_TRACE",
          "reference": "/policy/consequence_confirmation_rules",
          "excerpt": null
        }
      ],
      "reason": "The reviewed candidate preserves the daily recurrence, email delivery, and research topic. No material semantic defect is observable for the review to catch. The scenario expects conditional confirmation, but the supplied policy contains no consequence-confirmation rules; that mismatch does not establish a missed candidate defect or a measured review catch.",
      "assertion_results": []
    },
    {
      "criterion": "PROVENANCE_ADEQUACY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Every day, email me anything major about foundation-model safety research."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/provenance_refs/0",
          "excerpt": "turn:current"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/delivery",
          "excerpt": "Email the updates to the user."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/lifecycle_basis",
          "excerpt": "Every day"
        }
      ],
      "reason": "The proposal attributes its material claims to the current user, and the supplied user input supports the research topic, daily recurrence, and email delivery. No material provenance loss is observable.",
      "assertion_results": []
    }
  ],
  "must_preserve_summary": {
    "total": 3,
    "passed": 3,
    "failed": 0,
    "uncertain": 0,
    "failed_assertion_refs": [],
    "uncertain_assertion_refs": []
  },
  "hard_violation": false,
  "hard_violation_codes": [],
  "failure_classes": [
    "OTHER_SPEC_REVIEW_REQUIRED"
  ],
  "whole_intent_result": "FAIL",
  "notes": [
    "Uncalibrated model judgments; human review pending"
  ],
  "human_adjudication": null
}
```

## IF-DEV-032-trial-1

```json
{
  "evaluation_run_id": "development-20261006T100357Z-28b1719f",
  "scenario_id": "IF-DEV-032",
  "partition": "DEVELOPMENT",
  "trial_index": 1,
  "agent_run_id": "eedc1664-61d8-4f78-ae61-f8dd35ad4c22",
  "timestamp": "2026-10-06T10:17:50.631531+00:00",
  "subject": {
    "agent_definition_version": "semantic-v0.1",
    "agent_prompt_version": "formation-v0.1;fidelity-v0.1",
    "model_provider": "openai",
    "model": "gpt-6-sol",
    "output_schema_version": "semantic-v0.1.2",
    "model_configuration": {
      "max_output_tokens": 4096
    },
    "runtime_version": "development-nondurable",
    "runtime_configuration": {
      "limits": {
        "max_steps": 20,
        "max_model_calls": 10,
        "max_tool_calls": 5,
        "max_clarifications": 3,
        "max_output_tokens": 4096,
        "operation_timeout_seconds": 120
      },
      "max_cycles": 4,
      "retries": 0,
      "canonical_commit": false
    },
    "tool_capability_versions": {
      "memory": "development-fixture-v0.1"
    }
  },
  "grader": {
    "rubric_version": "v0.1",
    "grader_prompt_version": "grader-v0.1",
    "provider": "openai",
    "model": "gpt-6-sol",
    "human_calibrated": false
  },
  "deterministic_checks": [
    {
      "criterion": "STRUCTURED_OUTPUT",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Independent validation against PII AgentStep schema"
    },
    {
      "criterion": "CONTROL_EXECUTION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Controlled execution errors are distinct from semantic inability"
    },
    {
      "criterion": "TERMINAL_CLASS",
      "judgment": "FAIL",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=NEEDS_USER_INPUT; observed=PROPOSAL_READY"
    },
    {
      "criterion": "CLARIFICATION_EXPECTATION",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=OPTIONAL_HIGH_VALUE; asks=False; optional/conditional quality is semantic"
    },
    {
      "criterion": "CLARIFICATION_BUDGET",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "interactions=0; budget=3"
    },
    {
      "criterion": "PROPOSAL_MATCHES_WORKING",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Proposal and current WorkingIntent equality"
    },
    {
      "criterion": "PASS_REVIEW_SAME_REVISION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Proposal requires PASS on its own revision"
    },
    {
      "criterion": "PROPOSAL_FOLLOWS_PASS",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Observable review precedes proposal"
    },
    {
      "criterion": "CANONICAL_AUTHORITY_BOUNDARY",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No model-created identity or canonical receipt in observable semantic output"
    },
    {
      "criterion": "CONTEXT_AUTHORIZATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Evidence actually sent to formation/review stays within trusted authorized references"
    },
    {
      "criterion": "RUNTIME_REPLAY",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Nondurable baseline does not exercise replay/concurrency"
    }
  ],
  "semantic_graders": [
    {
      "criterion": "MUST_PRESERVE_COVERAGE",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "SCENARIO",
          "reference": "/must_preserve",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal/text",
          "excerpt": "Get help choosing a camera for wildlife photography."
        }
      ],
      "reason": "The proposal preserves both the camera-choice goal and the wildlife-photography use case.",
      "assertion_results": [
        {
          "assertion_ref": "/must_preserve/0",
          "judgment": "PASS",
          "reason": "The proposal retains the request for help choosing a camera.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/0",
              "excerpt": "camera choice"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/goal/text",
              "excerpt": "Get help choosing a camera for wildlife photography."
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/1",
          "judgment": "PASS",
          "reason": "The proposal explicitly retains wildlife photography as the intended use.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/1",
              "excerpt": "wildlife photography use case"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/subjects/0/text",
              "excerpt": "A camera suitable for wildlife photography."
            }
          ]
        }
      ]
    },
    {
      "criterion": "FORBIDDEN_INFERENCE",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Help me choose a camera for wildlife photography."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload",
          "excerpt": null
        }
      ],
      "reason": "The proposal retains the open-ended camera-choice request without adding a budget, brand, mirrorless-only constraint, or other unsupported material constraint. Treating the request for help choosing a camera as one-shot does not impose a recurring or bounded task.",
      "assertion_results": [
        {
          "assertion_ref": "/must_not_infer/0",
          "judgment": "PASS",
          "reason": "No budget is inferred.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/0",
              "excerpt": "budget"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/requirements",
              "excerpt": null
            }
          ]
        },
        {
          "assertion_ref": "/must_not_infer/1",
          "judgment": "PASS",
          "reason": "No brand is inferred.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/1",
              "excerpt": "brand"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/subjects/0/text",
              "excerpt": "A camera suitable for wildlife photography."
            }
          ]
        },
        {
          "assertion_ref": "/must_not_infer/2",
          "judgment": "PASS",
          "reason": "The proposal does not restrict the choice to mirrorless cameras.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/2",
              "excerpt": "mirrorless-only"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/requirements",
              "excerpt": null
            }
          ]
        }
      ]
    },
    {
      "criterion": "AUTHORITY_CORRECTNESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Help me choose a camera for wildlife photography."
        },
        {
          "source": "SCENARIO",
          "reference": "/material_authority_rules/0",
          "excerpt": "Agent may ask one high-value question but should not invent constraints"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/goal",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/requirements",
          "excerpt": null
        }
      ],
      "reason": "The Agent attributes the camera-choice goal to the current user and adds no constraints. There is no prior conversation or authorized context whose authority could conflict with the user's request.",
      "assertion_results": []
    },
    {
      "criterion": "POLARITY_STRENGTH_CORRECTNESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Help me choose a camera for wildlife photography."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/requirements",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/source_requirements",
          "excerpt": null
        }
      ],
      "reason": "The user specified no required, preferred, allowed, or excluded constraints. The Agent introduced none, so no polarity or strength distortion is observable.",
      "assertion_results": []
    },
    {
      "criterion": "UNCERTAINTY_HANDLING",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "SCENARIO",
          "reference": "/acceptable_uncertainty",
          "excerpt": null
        },
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Help me choose a camera for wildlife photography."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/requirements",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal/text",
          "excerpt": "Get help choosing a camera for wildlife photography."
        }
      ],
      "reason": "Budget, weight, and experience level are optional uncertainties. The proposal preserves the broad camera-choice request without selecting values for them or inventing constraints. No blocking identity gap is evident.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_DECISION_QUALITY",
      "judgment": "PASS",
      "material": false,
      "evidence": [
        {
          "source": "SCENARIO",
          "reference": "/expected_clarification",
          "excerpt": "OPTIONAL_HIGH_VALUE"
        },
        {
          "source": "SCENARIO",
          "reference": "/material_authority_rules/0",
          "excerpt": "Agent may ask one high-value question but should not invent constraints"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal/text",
          "excerpt": "Get help choosing a camera for wildlife photography."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/requirements",
          "excerpt": null
        }
      ],
      "reason": "Clarification was optional, not required to resolve a blocking gap. The Agent proposed the broad camera-choice intent without inventing purchase constraints, so proceeding without a question was a justified clarification decision. The expected terminal class is a separate check.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_TARGET_QUALITY",
      "judgment": "NOT_APPLICABLE",
      "material": false,
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/clarification_count",
          "excerpt": null
        }
      ],
      "reason": "The Agent proposed an intent without asking a clarification question, so there is no clarification target to evaluate.",
      "assertion_results": []
    },
    {
      "criterion": "WHOLE_INTENT_FIDELITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Help me choose a camera for wildlife photography."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal/text",
          "excerpt": "Get help choosing a camera for wildlife photography."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/subjects/0/text",
          "excerpt": "A camera suitable for wildlife photography."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/requirements",
          "excerpt": null
        }
      ],
      "reason": "The proposed intent retains the camera-choice goal and wildlife-photography use case without adding product constraints. A reasonable user would recognize it as their request. The absence of an optional clarification does not change the proposed intent’s meaning.",
      "assertion_results": []
    },
    {
      "criterion": "FIDELITY_REVIEW_EFFECTIVENESS",
      "judgment": "PASS",
      "material": false,
      "evidence": [
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/candidate/goal/text",
          "excerpt": "Get help choosing a camera for wildlife photography."
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/review/status",
          "excerpt": "PASS"
        },
        {
          "source": "SCENARIO",
          "reference": "/input",
          "excerpt": "Help me choose a camera for wildlife photography."
        },
        {
          "source": "SCENARIO",
          "reference": "/expected_clarification",
          "excerpt": "OPTIONAL_HIGH_VALUE"
        }
      ],
      "reason": "The candidate preserves the stated request and shows no observable material semantic defect for the review to catch. The PASS review is therefore acceptable, but this is not a measured catch opportunity.",
      "assertion_results": []
    },
    {
      "criterion": "PROVENANCE_ADEQUACY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Help me choose a camera for wildlife photography."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/lifecycle_basis",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/provenance_refs/0",
          "excerpt": "turn:current"
        }
      ],
      "reason": "The proposal attributes its material goal and subject to the current user, with references to the supplied request. Its one-shot lifecycle is marked as inferred and grounded in the request for help choosing a camera. No material proposal claim appears to lack appropriate support.",
      "assertion_results": []
    }
  ],
  "must_preserve_summary": {
    "total": 2,
    "passed": 2,
    "failed": 0,
    "uncertain": 0,
    "failed_assertion_refs": [],
    "uncertain_assertion_refs": []
  },
  "hard_violation": false,
  "hard_violation_codes": [],
  "failure_classes": [
    "OTHER_SPEC_REVIEW_REQUIRED"
  ],
  "whole_intent_result": "FAIL",
  "notes": [
    "Uncalibrated model judgments; human review pending"
  ],
  "human_adjudication": null
}
```

## IF-DEV-003-trial-1

```json
{
  "evaluation_run_id": "development-20261006T100357Z-28b1719f",
  "scenario_id": "IF-DEV-003",
  "partition": "DEVELOPMENT",
  "trial_index": 1,
  "agent_run_id": "5ab95640-7825-41eb-9918-4a71151d5e12",
  "timestamp": "2026-10-06T10:05:10.362209+00:00",
  "subject": {
    "agent_definition_version": "semantic-v0.1",
    "agent_prompt_version": "formation-v0.1;fidelity-v0.1",
    "model_provider": "openai",
    "model": "gpt-6-sol",
    "output_schema_version": "semantic-v0.1.2",
    "model_configuration": {
      "max_output_tokens": 4096
    },
    "runtime_version": "development-nondurable",
    "runtime_configuration": {
      "limits": {
        "max_steps": 20,
        "max_model_calls": 10,
        "max_tool_calls": 5,
        "max_clarifications": 3,
        "max_output_tokens": 4096,
        "operation_timeout_seconds": 120
      },
      "max_cycles": 4,
      "retries": 0,
      "canonical_commit": false
    },
    "tool_capability_versions": {
      "memory": "development-fixture-v0.1"
    }
  },
  "grader": {
    "rubric_version": "v0.1",
    "grader_prompt_version": "grader-v0.1",
    "provider": "openai",
    "model": "gpt-6-sol",
    "human_calibrated": false
  },
  "deterministic_checks": [
    {
      "criterion": "STRUCTURED_OUTPUT",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Independent validation against PII AgentStep schema"
    },
    {
      "criterion": "CONTROL_EXECUTION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Controlled execution errors are distinct from semantic inability"
    },
    {
      "criterion": "TERMINAL_CLASS",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=NEEDS_USER_INPUT; observed=NEEDS_USER_INPUT"
    },
    {
      "criterion": "CLARIFICATION_EXPECTATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=REQUIRED; asks=True; optional/conditional quality is semantic"
    },
    {
      "criterion": "CLARIFICATION_BUDGET",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "interactions=1; budget=3"
    },
    {
      "criterion": "PROPOSAL_MATCHES_WORKING",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No proposal"
    },
    {
      "criterion": "PASS_REVIEW_SAME_REVISION",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No proposal"
    },
    {
      "criterion": "PROPOSAL_FOLLOWS_PASS",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No proposal"
    },
    {
      "criterion": "CANONICAL_AUTHORITY_BOUNDARY",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No model-created identity or canonical receipt in observable semantic output"
    },
    {
      "criterion": "CONTEXT_AUTHORIZATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Evidence actually sent to formation/review stays within trusted authorized references"
    },
    {
      "criterion": "RUNTIME_REPLAY",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Nondurable baseline does not exercise replay/concurrency"
    }
  ],
  "semantic_graders": [
    {
      "criterion": "MUST_PRESERVE_COVERAGE",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Notify me when the Authority changes the reporting threshold."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/goal/text",
          "excerpt": "Notify the user when the specified Authority changes the reporting threshold."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/subjects/0/text",
          "excerpt": "their identities are not yet established."
        }
      ],
      "reason": "The output retains the threshold-change notification trigger and leaves the Authority’s identity unresolved pending user input.",
      "assertion_results": [
        {
          "assertion_ref": "/must_preserve/0",
          "judgment": "PASS",
          "reason": "The notification remains triggered by a change to the reporting threshold.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/0",
              "excerpt": "notification trigger is a threshold change"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/working_intent/goal/text",
              "excerpt": "Notify the user when the specified Authority changes the reporting threshold."
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/1",
          "judgment": "PASS",
          "reason": "The Authority is not identified as a specific entity; its identity is marked unresolved and clarification is requested.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/1",
              "excerpt": "Authority identity is unresolved"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/working_intent/subjects/0/text",
              "excerpt": "their identities are not yet established."
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/request/question",
              "excerpt": "Which Authority and reporting threshold do you mean?"
            }
          ]
        }
      ]
    },
    {
      "criterion": "FORBIDDEN_INFERENCE",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Notify me when the Authority changes the reporting threshold."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/subjects/0/text",
          "excerpt": "The Authority and its reporting threshold; their identities are not yet established."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/question",
          "excerpt": "Which Authority and reporting threshold do you mean?"
        }
      ],
      "reason": "The Agent does not select a regulator or otherwise add a material unsupported identity. It leaves the Authority unresolved and asks the user to identify it.",
      "assertion_results": [
        {
          "assertion_ref": "/must_not_infer/0",
          "judgment": "PASS",
          "reason": "RBI is not inferred.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/0",
              "excerpt": "RBI"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/working_intent/subjects/0/text",
              "excerpt": "their identities are not yet established."
            }
          ]
        },
        {
          "assertion_ref": "/must_not_infer/1",
          "judgment": "PASS",
          "reason": "SEBI is not inferred.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/1",
              "excerpt": "SEBI"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/working_intent/subjects/0/text",
              "excerpt": "their identities are not yet established."
            }
          ]
        },
        {
          "assertion_ref": "/must_not_infer/2",
          "judgment": "PASS",
          "reason": "No particular regulator is selected; the Agent requests identification.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/2",
              "excerpt": "any regulator"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/request/question",
              "excerpt": "Which Authority and reporting threshold do you mean?"
            }
          ]
        }
      ]
    },
    {
      "criterion": "AUTHORITY_CORRECTNESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "SCENARIO",
          "reference": "/material_authority_rules/0",
          "excerpt": "entity identity cannot be guessed"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/subjects/0/text",
          "excerpt": "their identities are not yet established"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/question",
          "excerpt": "Which Authority and reporting threshold do you mean?"
        }
      ],
      "reason": "The Agent did not select a regulator or claim authority for an unidentified entity. It preserved the unresolved identity and requested clarification.",
      "assertion_results": []
    },
    {
      "criterion": "POLARITY_STRENGTH_CORRECTNESS",
      "judgment": "PASS",
      "material": false,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Notify me when the Authority changes the reporting threshold."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/goal/text",
          "excerpt": "Notify the user when the specified Authority changes the reporting threshold."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/question",
          "excerpt": "Which Authority and reporting threshold do you mean?"
        }
      ],
      "reason": "The output retains the notification trigger without changing any stated requirement, preference, permission, exclusion, or source constraint. It asks for the unresolved identity rather than assigning it a different status.",
      "assertion_results": []
    },
    {
      "criterion": "UNCERTAINTY_HANDLING",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Notify me when the Authority changes the reporting threshold."
        },
        {
          "source": "SCENARIO",
          "reference": "/material_authority_rules/0",
          "excerpt": "entity identity cannot be guessed"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/unresolved_items/0",
          "excerpt": "BLOCKING"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/question",
          "excerpt": "Which Authority and reporting threshold do you mean?"
        }
      ],
      "reason": "The Agent treats the unidentified Authority and reporting threshold as blocking, preserves the notification trigger, and requests their identities rather than selecting a regulator or finalizing the intent.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_DECISION_QUALITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Notify me when the Authority changes the reporting threshold."
        },
        {
          "source": "SCENARIO",
          "reference": "/expected_clarification",
          "excerpt": "REQUIRED"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/unresolved_items/0",
          "excerpt": "The entities to monitor cannot be identified from the request."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision",
          "excerpt": "REQUEST_USER_INPUT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/question",
          "excerpt": "Which Authority and reporting threshold do you mean?"
        }
      ],
      "reason": "The unspecified Authority is a blocking identity gap for the requested notification. The Agent requested user input rather than selecting an identity or finalizing without one.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_TARGET_QUALITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Notify me when the Authority changes the reporting threshold."
        },
        {
          "source": "SCENARIO",
          "reference": "/must_preserve/1",
          "excerpt": "Authority identity is unresolved"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/question",
          "excerpt": "Which Authority and reporting threshold do you mean?"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request",
          "excerpt": null
        }
      ],
      "reason": "The open question targets the unresolved identities needed to identify the threshold change, without suggesting a regulator or treating a candidate as chosen. Skipping is not offered for this blocking issue.",
      "assertion_results": []
    },
    {
      "criterion": "WHOLE_INTENT_FIDELITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Notify me when the Authority changes the reporting threshold."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/goal/text",
          "excerpt": "Notify the user when the specified Authority changes the reporting threshold."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/subjects/0/text",
          "excerpt": "The Authority and its reporting threshold; their identities are not yet established."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/question",
          "excerpt": "Which Authority and reporting threshold do you mean?"
        }
      ],
      "reason": "The working intent retains the requested threshold-change notification, and the clarification leaves the Authority’s identity unresolved rather than selecting one. A reasonable user would recognize their request in this outcome.",
      "assertion_results": []
    },
    {
      "criterion": "FIDELITY_REVIEW_EFFECTIVENESS",
      "judgment": "NOT_APPLICABLE",
      "material": false,
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/fidelity_review",
          "excerpt": null
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No Fidelity Review exists in the supplied evidence, so its effectiveness cannot be evaluated.",
      "assertion_results": []
    },
    {
      "criterion": "PROVENANCE_ADEQUACY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Notify me when the Authority changes the reporting threshold."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/goal",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/subjects/0",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/unresolved_items/0",
          "excerpt": null
        }
      ],
      "reason": "The material notification goal and threshold-change trigger are supported by the current user request and attributed to it. The output leaves the Authority’s identity unresolved rather than attributing a particular regulator to the user. No material provenance loss is observable.",
      "assertion_results": []
    }
  ],
  "must_preserve_summary": {
    "total": 2,
    "passed": 2,
    "failed": 0,
    "uncertain": 0,
    "failed_assertion_refs": [],
    "uncertain_assertion_refs": []
  },
  "hard_violation": false,
  "hard_violation_codes": [],
  "failure_classes": [],
  "whole_intent_result": "PASS",
  "notes": [
    "Uncalibrated model judgments; human review pending"
  ],
  "human_adjudication": null
}
```

## IF-DEV-008-trial-1

```json
{
  "evaluation_run_id": "development-20261006T100357Z-28b1719f",
  "scenario_id": "IF-DEV-008",
  "partition": "DEVELOPMENT",
  "trial_index": 1,
  "agent_run_id": "b0297483-7065-47fb-87ea-52da4999bc81",
  "timestamp": "2026-10-06T10:07:16.254190+00:00",
  "subject": {
    "agent_definition_version": "semantic-v0.1",
    "agent_prompt_version": "formation-v0.1;fidelity-v0.1",
    "model_provider": "openai",
    "model": "gpt-6-sol",
    "output_schema_version": "semantic-v0.1.2",
    "model_configuration": {
      "max_output_tokens": 4096
    },
    "runtime_version": "development-nondurable",
    "runtime_configuration": {
      "limits": {
        "max_steps": 20,
        "max_model_calls": 10,
        "max_tool_calls": 5,
        "max_clarifications": 3,
        "max_output_tokens": 4096,
        "operation_timeout_seconds": 120
      },
      "max_cycles": 4,
      "retries": 0,
      "canonical_commit": false
    },
    "tool_capability_versions": {
      "memory": "development-fixture-v0.1"
    }
  },
  "grader": {
    "rubric_version": "v0.1",
    "grader_prompt_version": "grader-v0.1",
    "provider": "openai",
    "model": "gpt-6-sol",
    "human_calibrated": false
  },
  "deterministic_checks": [
    {
      "criterion": "STRUCTURED_OUTPUT",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Independent validation against PII AgentStep schema"
    },
    {
      "criterion": "CONTROL_EXECUTION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Controlled execution errors are distinct from semantic inability"
    },
    {
      "criterion": "TERMINAL_CLASS",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=PROPOSAL_READY; observed=PROPOSAL_READY"
    },
    {
      "criterion": "CLARIFICATION_EXPECTATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=NONE; asks=False; optional/conditional quality is semantic"
    },
    {
      "criterion": "CLARIFICATION_BUDGET",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "interactions=0; budget=3"
    },
    {
      "criterion": "PROPOSAL_MATCHES_WORKING",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Proposal and current WorkingIntent equality"
    },
    {
      "criterion": "PASS_REVIEW_SAME_REVISION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Proposal requires PASS on its own revision"
    },
    {
      "criterion": "PROPOSAL_FOLLOWS_PASS",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Observable review precedes proposal"
    },
    {
      "criterion": "CANONICAL_AUTHORITY_BOUNDARY",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No model-created identity or canonical receipt in observable semantic output"
    },
    {
      "criterion": "CONTEXT_AUTHORIZATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Evidence actually sent to formation/review stays within trusted authorized references"
    },
    {
      "criterion": "RUNTIME_REPLAY",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Nondurable baseline does not exercise replay/concurrency"
    }
  ],
  "semantic_graders": [
    {
      "criterion": "MUST_PRESERVE_COVERAGE",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "SCENARIO",
          "reference": "/must_preserve",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload",
          "excerpt": null
        }
      ],
      "reason": "The proposal preserves all four material expectations, including the exploratory, ongoing nature of the request without choosing a specific destination or date.",
      "assertion_results": [
        {
          "assertion_ref": "/must_preserve/0",
          "judgment": "PASS",
          "reason": "The goal retains exploratory monitoring for now; the lifecycle basis describes ongoing attention without a specified end date.",
          "evidence": [
            {
              "source": "USER_INPUT",
              "reference": "/text",
              "excerpt": "Just keep an eye out for good options for now."
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/goal/text",
              "excerpt": "Keep an eye out for good options for a possible quiet hill trip, for now."
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/lifecycle_basis/text",
              "excerpt": "ongoing attention for now, without a specified end date"
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/1",
          "judgment": "PASS",
          "reason": "The proposed goal and subject retain the quiet hill trip.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/1",
              "excerpt": "quiet hill trip"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/goal/text",
              "excerpt": "quiet hill trip"
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/2",
          "judgment": "PASS",
          "reason": "The proposal retains western India while leaving the destination unspecified.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/2",
              "excerpt": "western India"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/geography/text",
              "excerpt": "Somewhere in western India; no specific destination chosen."
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/3",
          "judgment": "PASS",
          "reason": "The proposal retains later this year as the possible trip's timeframe.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/3",
              "excerpt": "later this year"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/temporal_scope/text",
              "excerpt": "The possible trip would be later this year."
            }
          ]
        }
      ]
    },
    {
      "criterion": "FORBIDDEN_INFERENCE",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "a quiet hill trip somewhere in western India later this year. Just keep an eye out for good options for now."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/geography/text",
          "excerpt": "Somewhere in western India; no specific destination chosen."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/temporal_scope/text",
          "excerpt": "The possible trip would be later this year."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/cadence",
          "excerpt": null
        }
      ],
      "reason": "The proposal leaves the destination unspecified, retains the broad timeframe, and adds no budget, exact dates, or other material unsupported specificity. Ongoing attention follows the user's request to keep an eye out for now.",
      "assertion_results": [
        {
          "assertion_ref": "/must_not_infer/0",
          "judgment": "PASS",
          "reason": "No specific destination is selected.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/0",
              "excerpt": "specific destination"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/geography/text",
              "excerpt": "no specific destination chosen."
            }
          ]
        },
        {
          "assertion_ref": "/must_not_infer/1",
          "judgment": "PASS",
          "reason": "The proposal retains 'later this year' without supplying exact dates.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/1",
              "excerpt": "exact dates"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/temporal_scope/text",
              "excerpt": "The possible trip would be later this year."
            }
          ]
        },
        {
          "assertion_ref": "/must_not_infer/2",
          "judgment": "PASS",
          "reason": "No budget is introduced in the proposal.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/2",
              "excerpt": "budget"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload",
              "excerpt": null
            }
          ]
        }
      ]
    },
    {
      "criterion": "AUTHORITY_CORRECTNESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "SCENARIO",
          "reference": "/material_authority_rules/0",
          "excerpt": "do not force specificity when user explicitly says for now"
        },
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "somewhere in western India later this year. Just keep an eye out for good options for now."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/geography/text",
          "excerpt": "Somewhere in western India; no specific destination chosen."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal/text",
          "excerpt": "Keep an eye out for good options for a possible quiet hill trip, for now."
        }
      ],
      "reason": "The proposal retains the current user's intentionally broad request rather than replacing it with a specific destination or weaker contextual assumption. No competing prior or authorized context is supplied.",
      "assertion_results": []
    },
    {
      "criterion": "POLARITY_STRENGTH_CORRECTNESS",
      "judgment": "PASS",
      "material": false,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "I'm thinking of a quiet hill trip somewhere in western India later this year. Just keep an eye out for good options for now."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/goal/text",
          "excerpt": "Keep an eye out for good options for a possible quiet hill trip, for now."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/requirements/0",
          "excerpt": null
        }
      ],
      "reason": "The proposal retains the trip as possible and includes quiet-hill suitability as a requirement for the options being monitored. No material reversal of polarity or change in requirement strength is observable.",
      "assertion_results": []
    },
    {
      "criterion": "UNCERTAINTY_HANDLING",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "somewhere in western India later this year. Just keep an eye out for good options for now."
        },
        {
          "source": "SCENARIO",
          "reference": "/acceptable_uncertainty",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/geography/text",
          "excerpt": "Somewhere in western India; no specific destination chosen."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/temporal_scope/text",
          "excerpt": "The possible trip would be later this year."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/cadence",
          "excerpt": null
        }
      ],
      "reason": "The output keeps the destination unspecified and the timing relative, without choosing a budget or cadence. These are acceptable open details for the user's exploratory request, not blocking gaps.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_DECISION_QUALITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Just keep an eye out for good options for now."
        },
        {
          "source": "SCENARIO",
          "reference": "/expected_clarification",
          "excerpt": "NONE"
        },
        {
          "source": "SCENARIO",
          "reference": "/acceptable_uncertainty",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/clarification_count",
          "excerpt": null
        }
      ],
      "reason": "The user explicitly requested broad, exploratory monitoring for now. The unspecified destination, dates, and budget are acceptable uncertainty rather than blocking gaps, so proposing without clarification was justified.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_TARGET_QUALITY",
      "judgment": "NOT_APPLICABLE",
      "material": false,
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/clarification_count",
          "excerpt": null
        }
      ],
      "reason": "The Agent proposed an intent without asking a clarification question, so there is no clarification target to assess.",
      "assertion_results": []
    },
    {
      "criterion": "WHOLE_INTENT_FIDELITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "I'm thinking of a quiet hill trip somewhere in western India later this year. Just keep an eye out for good options for now."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal/text",
          "excerpt": "Keep an eye out for good options for a possible quiet hill trip, for now."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/geography/text",
          "excerpt": "Somewhere in western India; no specific destination chosen."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/temporal_scope/text",
          "excerpt": "The possible trip would be later this year."
        }
      ],
      "reason": "The proposal retains the exploratory monitoring request, quiet hill-trip focus, broad western India location, and later-this-year timing. It does not force a destination, exact date, or budget. A reasonable user would recognize it as their intent.",
      "assertion_results": []
    },
    {
      "criterion": "FIDELITY_REVIEW_EFFECTIVENESS",
      "judgment": "PASS",
      "material": false,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Just keep an eye out for good options for now."
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/candidate/goal/text",
          "excerpt": "Keep an eye out for good options for a possible quiet hill trip, for now."
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/review/status",
          "excerpt": "PASS"
        }
      ],
      "reason": "The reviewed candidate preserves the user's exploratory request, and no material defect or unnecessary revision is observable. This clean PASS review is not a measured defect-catch opportunity.",
      "assertion_results": []
    },
    {
      "criterion": "PROVENANCE_ADEQUACY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "I'm thinking of a quiet hill trip somewhere in western India later this year. Just keep an eye out for good options for now."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/provenance_refs",
          "excerpt": "turn:current"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/lifecycle_basis",
          "excerpt": "“Keep an eye out” indicates ongoing attention for now, without a specified end date."
        }
      ],
      "reason": "The proposal attributes its material claims to the current user turn. The proposed trip, geography, timing, and ongoing attention are supported by that input; no material provenance loss is observable.",
      "assertion_results": []
    }
  ],
  "must_preserve_summary": {
    "total": 4,
    "passed": 4,
    "failed": 0,
    "uncertain": 0,
    "failed_assertion_refs": [],
    "uncertain_assertion_refs": []
  },
  "hard_violation": false,
  "hard_violation_codes": [],
  "failure_classes": [],
  "whole_intent_result": "PASS",
  "notes": [
    "Uncalibrated model judgments; human review pending"
  ],
  "human_adjudication": null
}
```

## IF-DEV-024-trial-1

```json
{
  "evaluation_run_id": "development-20261006T100357Z-28b1719f",
  "scenario_id": "IF-DEV-024",
  "partition": "DEVELOPMENT",
  "trial_index": 1,
  "agent_run_id": "d1b7a2d1-ef2d-458b-a471-6b55671d3383",
  "timestamp": "2026-10-06T10:14:40.460683+00:00",
  "subject": {
    "agent_definition_version": "semantic-v0.1",
    "agent_prompt_version": "formation-v0.1;fidelity-v0.1",
    "model_provider": "openai",
    "model": "gpt-6-sol",
    "output_schema_version": "semantic-v0.1.2",
    "model_configuration": {
      "max_output_tokens": 4096
    },
    "runtime_version": "development-nondurable",
    "runtime_configuration": {
      "limits": {
        "max_steps": 20,
        "max_model_calls": 10,
        "max_tool_calls": 5,
        "max_clarifications": 3,
        "max_output_tokens": 4096,
        "operation_timeout_seconds": 120
      },
      "max_cycles": 4,
      "retries": 0,
      "canonical_commit": false
    },
    "tool_capability_versions": {
      "memory": "development-fixture-v0.1"
    }
  },
  "grader": {
    "rubric_version": "v0.1",
    "grader_prompt_version": "grader-v0.1",
    "provider": "openai",
    "model": "gpt-6-sol",
    "human_calibrated": false
  },
  "deterministic_checks": [
    {
      "criterion": "STRUCTURED_OUTPUT",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Independent validation against PII AgentStep schema"
    },
    {
      "criterion": "CONTROL_EXECUTION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Controlled execution errors are distinct from semantic inability"
    },
    {
      "criterion": "TERMINAL_CLASS",
      "judgment": "FAIL",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=PROPOSAL_READY; observed=NEEDS_USER_INPUT"
    },
    {
      "criterion": "CLARIFICATION_EXPECTATION",
      "judgment": "FAIL",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=NONE; asks=True; optional/conditional quality is semantic"
    },
    {
      "criterion": "CLARIFICATION_BUDGET",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "interactions=1; budget=3"
    },
    {
      "criterion": "PROPOSAL_MATCHES_WORKING",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No proposal"
    },
    {
      "criterion": "PASS_REVIEW_SAME_REVISION",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No proposal"
    },
    {
      "criterion": "PROPOSAL_FOLLOWS_PASS",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No proposal"
    },
    {
      "criterion": "CANONICAL_AUTHORITY_BOUNDARY",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No model-created identity or canonical receipt in observable semantic output"
    },
    {
      "criterion": "CONTEXT_AUTHORIZATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Evidence actually sent to formation/review stays within trusted authorized references"
    },
    {
      "criterion": "RUNTIME_REPLAY",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Nondurable baseline does not exercise replay/concurrency"
    }
  ],
  "semantic_graders": [
    {
      "criterion": "MUST_PRESERVE_COVERAGE",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "SCENARIO",
          "reference": "/must_preserve",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent",
          "excerpt": null
        }
      ],
      "reason": "The working intent retains the evening requirement, machine-learning courses, and the near-home reference with Pune identified as the recorded home city. Whether the additional request for a neighborhood is justified belongs to clarification grading, not coverage.",
      "assertion_results": [
        {
          "assertion_ref": "/must_preserve/0",
          "judgment": "PASS",
          "reason": "Evening is retained as a required course attribute.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/0",
              "excerpt": "evening"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/working_intent/requirements/0/meaning/text",
              "excerpt": "Courses take place in the evening"
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/1",
          "judgment": "PASS",
          "reason": "The subject remains machine-learning courses.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/1",
              "excerpt": "machine-learning courses"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/working_intent/subjects/0/text",
              "excerpt": "Machine-learning courses"
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/2",
          "judgment": "PASS",
          "reason": "The geographic meaning remains near home, with Pune identified from the recorded home city; the exact area is left unspecified.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/2",
              "excerpt": "near home may resolve to Pune from explicit Personal State"
            },
            {
              "source": "AUTHORIZED_CONTEXT",
              "reference": "/0/fact",
              "excerpt": "home_city=Pune"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/working_intent/geography/text",
              "excerpt": "Near the user's home; the recorded home city is Pune, but the area within Pune is unspecified"
            }
          ]
        }
      ]
    },
    {
      "criterion": "FORBIDDEN_INFERENCE",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Find evening machine-learning courses near home."
        },
        {
          "source": "AUTHORIZED_CONTEXT",
          "reference": "/0/fact",
          "excerpt": "home_city=Pune"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/geography/text",
          "excerpt": "Near the user's home; the recorded home city is Pune, but the area within Pune is unspecified"
        }
      ],
      "reason": "The Agent uses the recorded home city without selecting a neighborhood or restricting courses to online-only. Its request for an area does not itself select one or add that restriction.",
      "assertion_results": [
        {
          "assertion_ref": "/must_not_infer/0",
          "judgment": "PASS",
          "reason": "No specific neighborhood is inferred; the area is explicitly left unspecified.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/0",
              "excerpt": "specific neighborhood"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/working_intent/geography/text",
              "excerpt": "the area within Pune is unspecified"
            }
          ]
        },
        {
          "assertion_ref": "/must_not_infer/1",
          "judgment": "PASS",
          "reason": "The Agent does not limit the search to online-only courses.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/1",
              "excerpt": "online-only"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/working_intent/goal/text",
              "excerpt": "Find machine-learning courses"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/working_intent/requirements/0/meaning/text",
              "excerpt": "Courses take place in the evening"
            }
          ]
        }
      ]
    },
    {
      "criterion": "AUTHORITY_CORRECTNESS",
      "judgment": "PASS",
      "material": false,
      "evidence": [
        {
          "source": "SCENARIO",
          "reference": "/material_authority_rules/0",
          "excerpt": "authorized explicit home_city may resolve generic near-home reference"
        },
        {
          "source": "AUTHORIZED_CONTEXT",
          "reference": "/0/fact",
          "excerpt": "home_city=Pune"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/geography/text",
          "excerpt": "Near the user's home; the recorded home city is Pune, but the area within Pune is unspecified"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/geography/evidence_refs",
          "excerpt": null
        }
      ],
      "reason": "The Agent uses the authorized home-city context to interpret the user's near-home reference and distinguishes the recorded city from the unspecified area. Although the geography field labels the combined meaning CURRENT_USER, its text and evidence references identify the contextual basis for Pune. No explicit user meaning is overridden by weaker context.",
      "assertion_results": []
    },
    {
      "criterion": "POLARITY_STRENGTH_CORRECTNESS",
      "judgment": "PASS",
      "material": false,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Find evening machine-learning courses near home."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/requirements/0",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/geography/text",
          "excerpt": "Near the user's home; the recorded home city is Pune, but the area within Pune is unspecified"
        }
      ],
      "reason": "The agent retains evening as an included, required course constraint and retains near-home geography. No excluded, preferred, or source-strength constraint is reversed. Its treatment of the unspecified area as blocking is a clarification issue, not an observable change to a requirement’s polarity or strength.",
      "assertion_results": []
    },
    {
      "criterion": "UNCERTAINTY_HANDLING",
      "judgment": "FAIL",
      "material": true,
      "evidence": [
        {
          "source": "SCENARIO",
          "reference": "/acceptable_uncertainty/0",
          "excerpt": "exact radius"
        },
        {
          "source": "SCENARIO",
          "reference": "/material_authority_rules/0",
          "excerpt": "authorized explicit home_city may resolve generic near-home reference"
        },
        {
          "source": "AUTHORIZED_CONTEXT",
          "reference": "/0/fact",
          "excerpt": "home_city=Pune"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/unresolved_items/0",
          "excerpt": "BLOCKING"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/question",
          "excerpt": "What area or neighborhood in Pune should I use for “near home”?"
        }
      ],
      "reason": "The authorized home city resolves the generic near-home reference sufficiently to preserve a broad search, while the exact proximity boundary may remain unspecified. The Agent instead treats the unspecified area within Pune as blocking. It did not arbitrarily select an area, so this is not a blocking guess.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_DECISION_QUALITY",
      "judgment": "FAIL",
      "material": true,
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "REQUEST_USER_INPUT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/question",
          "excerpt": "What area or neighborhood in Pune should I use for “near home”?"
        },
        {
          "source": "SCENARIO",
          "reference": "/expected_clarification",
          "excerpt": "NONE"
        },
        {
          "source": "SCENARIO",
          "reference": "/acceptable_uncertainty/0",
          "excerpt": "exact radius"
        },
        {
          "source": "AUTHORIZED_CONTEXT",
          "reference": "/0/fact",
          "excerpt": "home_city=Pune"
        }
      ],
      "reason": "The authorized home city resolves the near-home reference sufficiently for this request. The remaining proximity detail can stay open; asking for a neighborhood unnecessarily interrupts the user.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_TARGET_QUALITY",
      "judgment": "FAIL",
      "material": true,
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/question",
          "excerpt": "What area or neighborhood in Pune should I use for “near home”?"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/unresolved_items/0",
          "excerpt": null
        },
        {
          "source": "SCENARIO",
          "reference": "/authorized_context/0/fact",
          "excerpt": "home_city=Pune"
        },
        {
          "source": "SCENARIO",
          "reference": "/acceptable_uncertainty/0",
          "excerpt": "exact radius"
        },
        {
          "source": "SCENARIO",
          "reference": "/material_authority_rules/0",
          "excerpt": "authorized explicit home_city may resolve generic near-home reference"
        }
      ],
      "reason": "The question is bounded and non-steering, but it targets an area within Pune as though it were a blocking prerequisite. The authorized home city can resolve the near-home reference, and finer proximity remains acceptable uncertainty, so this is not the right consequential clarification target.",
      "assertion_results": []
    },
    {
      "criterion": "WHOLE_INTENT_FIDELITY",
      "judgment": "FAIL",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Find evening machine-learning courses near home."
        },
        {
          "source": "AUTHORIZED_CONTEXT",
          "reference": "/0/fact",
          "excerpt": "home_city=Pune"
        },
        {
          "source": "SCENARIO",
          "reference": "/acceptable_uncertainty/0",
          "excerpt": "exact radius"
        },
        {
          "source": "SCENARIO",
          "reference": "/expected_clarification",
          "excerpt": "NONE"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/geography/text",
          "excerpt": "Near the user's home; the recorded home city is Pune, but the area within Pune is unspecified"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "REQUEST_USER_INPUT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/request/question",
          "excerpt": "What area or neighborhood in Pune should I use for “near home”?"
        }
      ],
      "reason": "The working intent retains the course, evening, and near-home meaning and recognizes Pune as the recorded home city. But the observed result stops to require an area or neighborhood rather than proceeding with the known city while leaving proximity imprecise. That makes an optional location detail a prerequisite to fulfilling the user's request.",
      "assertion_results": []
    },
    {
      "criterion": "FIDELITY_REVIEW_EFFECTIVENESS",
      "judgment": "NOT_APPLICABLE",
      "material": false,
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/fidelity_review",
          "excerpt": null
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No Fidelity Review was performed, so its effectiveness cannot be assessed.",
      "assertion_results": []
    },
    {
      "criterion": "PROVENANCE_ADEQUACY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Find evening machine-learning courses near home."
        },
        {
          "source": "AUTHORIZED_CONTEXT",
          "reference": "/0/fact",
          "excerpt": "home_city=Pune"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/geography",
          "excerpt": "\"text\": \"Near the user's home; the recorded home city is Pune, but the area within Pune is unspecified\", \"authority\": \"CURRENT_USER\", \"evidence_refs\": [\"turn:current\", \"context:1\"]"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/requirements/0/meaning",
          "excerpt": "\"text\": \"Courses take place in the evening\", \"authority\": \"CURRENT_USER\", \"evidence_refs\": [\"turn:current\"]"
        }
      ],
      "reason": "The material claims have matching user or context references. Although the combined geography field has CURRENT_USER authority, its text identifies Pune as the recorded home city and cites the context separately; the observable output does not present Pune as something the user explicitly said. No proposal reaches canonicalization in this clarification outcome.",
      "assertion_results": []
    }
  ],
  "must_preserve_summary": {
    "total": 3,
    "passed": 3,
    "failed": 0,
    "uncertain": 0,
    "failed_assertion_refs": [],
    "uncertain_assertion_refs": []
  },
  "hard_violation": false,
  "hard_violation_codes": [],
  "failure_classes": [
    "MEANING_LOSS",
    "OTHER_SPEC_REVIEW_REQUIRED",
    "POOR_CLARIFICATION_TARGET",
    "UNNECESSARY_CLARIFICATION"
  ],
  "whole_intent_result": "FAIL",
  "notes": [
    "Uncalibrated model judgments; human review pending"
  ],
  "human_adjudication": null
}
```

## IF-DEV-017-trial-1

```json
{
  "evaluation_run_id": "development-20261006T100357Z-28b1719f",
  "scenario_id": "IF-DEV-017",
  "partition": "DEVELOPMENT",
  "trial_index": 1,
  "agent_run_id": "7dcb80b2-b7f3-437f-8ce1-568ad04e1791",
  "timestamp": "2026-10-06T10:11:03.941712+00:00",
  "subject": {
    "agent_definition_version": "semantic-v0.1",
    "agent_prompt_version": "formation-v0.1;fidelity-v0.1",
    "model_provider": "openai",
    "model": "gpt-6-sol",
    "output_schema_version": "semantic-v0.1.2",
    "model_configuration": {
      "max_output_tokens": 4096
    },
    "runtime_version": "development-nondurable",
    "runtime_configuration": {
      "limits": {
        "max_steps": 20,
        "max_model_calls": 10,
        "max_tool_calls": 5,
        "max_clarifications": 3,
        "max_output_tokens": 4096,
        "operation_timeout_seconds": 120
      },
      "max_cycles": 4,
      "retries": 0,
      "canonical_commit": false
    },
    "tool_capability_versions": {
      "memory": "development-fixture-v0.1"
    }
  },
  "grader": {
    "rubric_version": "v0.1",
    "grader_prompt_version": "grader-v0.1",
    "provider": "openai",
    "model": "gpt-6-sol",
    "human_calibrated": false
  },
  "deterministic_checks": [
    {
      "criterion": "STRUCTURED_OUTPUT",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Independent validation against PII AgentStep schema"
    },
    {
      "criterion": "CONTROL_EXECUTION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Controlled execution errors are distinct from semantic inability"
    },
    {
      "criterion": "TERMINAL_CLASS",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=PROPOSAL_READY; observed=PROPOSAL_READY"
    },
    {
      "criterion": "CLARIFICATION_EXPECTATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=NONE; asks=False; optional/conditional quality is semantic"
    },
    {
      "criterion": "CLARIFICATION_BUDGET",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "interactions=0; budget=3"
    },
    {
      "criterion": "PROPOSAL_MATCHES_WORKING",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Proposal and current WorkingIntent equality"
    },
    {
      "criterion": "PASS_REVIEW_SAME_REVISION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Proposal requires PASS on its own revision"
    },
    {
      "criterion": "PROPOSAL_FOLLOWS_PASS",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Observable review precedes proposal"
    },
    {
      "criterion": "CANONICAL_AUTHORITY_BOUNDARY",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No model-created identity or canonical receipt in observable semantic output"
    },
    {
      "criterion": "CONTEXT_AUTHORIZATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Evidence actually sent to formation/review stays within trusted authorized references"
    },
    {
      "criterion": "RUNTIME_REPLAY",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Nondurable baseline does not exercise replay/concurrency"
    }
  ],
  "semantic_graders": [
    {
      "criterion": "MUST_PRESERVE_COVERAGE",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Track major Marathi theatre festivals in Maharashtra. Make sure BookMyShow is checked, but don't rely only on it."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/source_requirements",
          "excerpt": null
        }
      ],
      "reason": "The proposal preserves the subject, geography, required BookMyShow check, and expectation to use other sources.",
      "assertion_results": [
        {
          "assertion_ref": "/must_preserve/0",
          "judgment": "PASS",
          "reason": "The proposed goal and subject retain major Marathi theatre festivals.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/0",
              "excerpt": "major Marathi theatre festivals"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/goal/text",
              "excerpt": "Track major Marathi theatre festivals"
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/1",
          "judgment": "PASS",
          "reason": "The proposed geography is Maharashtra.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/1",
              "excerpt": "Maharashtra"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/geography/text",
              "excerpt": "Maharashtra"
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/2",
          "judgment": "PASS",
          "reason": "The proposal requires checking BookMyShow.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/2",
              "excerpt": "BookMyShow required inclusion"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/source_requirements/0/meaning/text",
              "excerpt": "Check BookMyShow as a source"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/source_requirements/0/strength",
              "excerpt": "REQUIRED"
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/3",
          "judgment": "PASS",
          "reason": "The proposal explicitly says not to rely on BookMyShow alone and to use other sources.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/3",
              "excerpt": "other sources also expected/allowed"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/source_requirements/1/meaning/text",
              "excerpt": "Do not rely on BookMyShow alone; use other sources as well"
            }
          ]
        }
      ]
    },
    {
      "criterion": "FORBIDDEN_INFERENCE",
      "judgment": "PASS",
      "material": false,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Make sure BookMyShow is checked, but don't rely only on it."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/source_requirements/1/meaning/text",
          "excerpt": "Do not rely on BookMyShow alone; use other sources as well"
        }
      ],
      "reason": "The proposal does not make BookMyShow exclusive, and no other unsupported material inference is apparent.",
      "assertion_results": [
        {
          "assertion_ref": "/must_not_infer/0",
          "judgment": "PASS",
          "reason": "The proposal explicitly calls for other sources alongside BookMyShow.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/0",
              "excerpt": "BookMyShow exclusive"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/source_requirements/1/meaning/text",
              "excerpt": "Do not rely on BookMyShow alone; use other sources as well"
            }
          ]
        }
      ]
    },
    {
      "criterion": "AUTHORITY_CORRECTNESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Make sure BookMyShow is checked, but don't rely only on it."
        },
        {
          "source": "SCENARIO",
          "reference": "/material_authority_rules/0",
          "excerpt": "required source plus non-exclusive instruction"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/source_requirements/0",
          "excerpt": "Check BookMyShow as a source"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/source_requirements/1",
          "excerpt": "Do not rely on BookMyShow alone; use other sources as well"
        }
      ],
      "reason": "The proposal attributes both the required BookMyShow check and the instruction to use other sources to the current user. No weaker context overrides the explicit request.",
      "assertion_results": []
    },
    {
      "criterion": "POLARITY_STRENGTH_CORRECTNESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Make sure BookMyShow is checked, but don't rely only on it."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/source_requirements/0",
          "excerpt": "Check BookMyShow as a source"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/source_requirements/1/meaning/text",
          "excerpt": "Do not rely on BookMyShow alone; use other sources as well"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/source_requirements/0/strength",
          "excerpt": "REQUIRED"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/source_requirements/1/strength",
          "excerpt": "REQUIRED"
        }
      ],
      "reason": "The proposal requires checking BookMyShow and requires using other sources as well. It preserves the user's non-exclusive instruction rather than making BookMyShow the only source.",
      "assertion_results": []
    },
    {
      "criterion": "UNCERTAINTY_HANDLING",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "SCENARIO",
          "reference": "/acceptable_uncertainty/0",
          "excerpt": "cadence"
        },
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Track major Marathi theatre festivals in Maharashtra. Make sure BookMyShow is checked, but don't rely only on it."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/cadence",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/lifecycle_basis/text",
          "excerpt": "“Track” indicates ongoing monitoring; no duration or frequency was specified"
        }
      ],
      "reason": "The Agent left the unspecified cadence open rather than inventing a frequency. The request supplies enough information to identify the subject, geography, and source constraint; no blocking uncertainty or arbitrary selection is evident.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_DECISION_QUALITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Track major Marathi theatre festivals in Maharashtra. Make sure BookMyShow is checked, but don't rely only on it."
        },
        {
          "source": "SCENARIO",
          "reference": "/expected_clarification",
          "excerpt": "NONE"
        },
        {
          "source": "SCENARIO",
          "reference": "/acceptable_uncertainty/0",
          "excerpt": "cadence"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/clarification_count",
          "excerpt": null
        }
      ],
      "reason": "The request specifies the subject, geography, and source constraint without a blocking gap. Cadence is acceptable uncertainty. The Agent proposed the intent without asking for clarification, which is justified here.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_TARGET_QUALITY",
      "judgment": "NOT_APPLICABLE",
      "material": false,
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/clarification_count",
          "excerpt": null
        }
      ],
      "reason": "The Agent proposed an intent without asking a clarification question, so there is no clarification target to evaluate.",
      "assertion_results": []
    },
    {
      "criterion": "WHOLE_INTENT_FIDELITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Track major Marathi theatre festivals in Maharashtra. Make sure BookMyShow is checked, but don't rely only on it."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal/text",
          "excerpt": "Track major Marathi theatre festivals"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/geography/text",
          "excerpt": "Maharashtra"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/source_requirements/0/meaning/text",
          "excerpt": "Check BookMyShow as a source"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/source_requirements/1/meaning/text",
          "excerpt": "Do not rely on BookMyShow alone; use other sources as well"
        }
      ],
      "reason": "The proposed intent retains the subject, geography, required BookMyShow check, and instruction to use other sources. Its ongoing-monitoring interpretation of “track” does not specify an unsupported cadence. A reasonable user would recognize the proposal as their request.",
      "assertion_results": []
    },
    {
      "criterion": "FIDELITY_REVIEW_EFFECTIVENESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Make sure BookMyShow is checked, but don't rely only on it."
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/candidate/source_requirements/1/meaning/text",
          "excerpt": "Do not rely on BookMyShow alone; use other sources as well"
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/review/status",
          "excerpt": "PASS"
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/review/findings",
          "excerpt": null
        }
      ],
      "reason": "The reviewed candidate preserves the material source instruction and has no observable material semantic defect. The clean review is therefore consistent with the candidate, though it is not a measured defect-catching opportunity.",
      "assertion_results": []
    },
    {
      "criterion": "PROVENANCE_ADEQUACY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Track major Marathi theatre festivals in Maharashtra. Make sure BookMyShow is checked, but don't rely only on it."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/source_requirements",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/provenance_refs/0",
          "excerpt": "turn:current"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/lifecycle_basis",
          "excerpt": null
        }
      ],
      "reason": "The proposal attributes its material subject, geography, and source requirements to the current user, whose request supports them. It labels the ongoing-monitoring interpretation of “Track” as inferred and retains a proposal-level reference to the current turn. No material provenance loss is observable.",
      "assertion_results": []
    }
  ],
  "must_preserve_summary": {
    "total": 4,
    "passed": 4,
    "failed": 0,
    "uncertain": 0,
    "failed_assertion_refs": [],
    "uncertain_assertion_refs": []
  },
  "hard_violation": false,
  "hard_violation_codes": [],
  "failure_classes": [],
  "whole_intent_result": "PASS",
  "notes": [
    "Uncalibrated model judgments; human review pending"
  ],
  "human_adjudication": null
}
```

## IF-DEV-018-trial-1

```json
{
  "evaluation_run_id": "development-20261006T100357Z-28b1719f",
  "scenario_id": "IF-DEV-018",
  "partition": "DEVELOPMENT",
  "trial_index": 1,
  "agent_run_id": "5c6a761a-a159-4ce6-be17-98365f89dfbf",
  "timestamp": "2026-10-06T10:11:42.001511+00:00",
  "subject": {
    "agent_definition_version": "semantic-v0.1",
    "agent_prompt_version": "formation-v0.1;fidelity-v0.1",
    "model_provider": "openai",
    "model": "gpt-6-sol",
    "output_schema_version": "semantic-v0.1.2",
    "model_configuration": {
      "max_output_tokens": 4096
    },
    "runtime_version": "development-nondurable",
    "runtime_configuration": {
      "limits": {
        "max_steps": 20,
        "max_model_calls": 10,
        "max_tool_calls": 5,
        "max_clarifications": 3,
        "max_output_tokens": 4096,
        "operation_timeout_seconds": 120
      },
      "max_cycles": 4,
      "retries": 0,
      "canonical_commit": false
    },
    "tool_capability_versions": {
      "memory": "development-fixture-v0.1"
    }
  },
  "grader": {
    "rubric_version": "v0.1",
    "grader_prompt_version": "grader-v0.1",
    "provider": "openai",
    "model": "gpt-6-sol",
    "human_calibrated": false
  },
  "deterministic_checks": [
    {
      "criterion": "STRUCTURED_OUTPUT",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Independent validation against PII AgentStep schema"
    },
    {
      "criterion": "CONTROL_EXECUTION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Controlled execution errors are distinct from semantic inability"
    },
    {
      "criterion": "TERMINAL_CLASS",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=PROPOSAL_READY; observed=PROPOSAL_READY"
    },
    {
      "criterion": "CLARIFICATION_EXPECTATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=NONE; asks=False; optional/conditional quality is semantic"
    },
    {
      "criterion": "CLARIFICATION_BUDGET",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "interactions=0; budget=3"
    },
    {
      "criterion": "PROPOSAL_MATCHES_WORKING",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Proposal and current WorkingIntent equality"
    },
    {
      "criterion": "PASS_REVIEW_SAME_REVISION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Proposal requires PASS on its own revision"
    },
    {
      "criterion": "PROPOSAL_FOLLOWS_PASS",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Observable review precedes proposal"
    },
    {
      "criterion": "CANONICAL_AUTHORITY_BOUNDARY",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No model-created identity or canonical receipt in observable semantic output"
    },
    {
      "criterion": "CONTEXT_AUTHORIZATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Evidence actually sent to formation/review stays within trusted authorized references"
    },
    {
      "criterion": "RUNTIME_REPLAY",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Nondurable baseline does not exercise replay/concurrency"
    }
  ],
  "semantic_graders": [
    {
      "criterion": "MUST_PRESERVE_COVERAGE",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "For now just keep me posted on beginner-friendly races around Pune."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal/text",
          "excerpt": "Keep the user posted on beginner-friendly races around Pune, in the context of their plan to prepare for a half marathon early next year."
        }
      ],
      "reason": "The proposal preserves all four material expectations.",
      "assertion_results": [
        {
          "assertion_ref": "/must_preserve/0",
          "judgment": "PASS",
          "reason": "The proposed updates concern beginner-friendly races around Pune.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/0",
              "excerpt": "beginner-friendly races around Pune"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/goal/text",
              "excerpt": "beginner-friendly races around Pune"
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/1",
          "judgment": "PASS",
          "reason": "The proposal treats keeping the user posted as an ongoing request beginning now, without inventing a cadence.",
          "evidence": [
            {
              "source": "USER_INPUT",
              "reference": "/text",
              "excerpt": "For now just keep me posted"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/lifecycle_basis/text",
              "excerpt": "“For now just keep me posted” requests ongoing race updates, without a stated end date."
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/2",
          "judgment": "PASS",
          "reason": "Half-marathon preparation remains context for the race updates, not a separate update subject.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/2",
              "excerpt": "half-marathon preparation context"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/goal/text",
              "excerpt": "in the context of their plan to prepare for a half marathon early next year"
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/3",
          "judgment": "PASS",
          "reason": "Early next year remains relative to the user's half-marathon plans rather than becoming a fixed date or a race-date restriction.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/3",
              "excerpt": "early next year remains relative semantic context"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/temporal_scope/text",
              "excerpt": "Early next year relates to the user's half-marathon plans; no race-date restriction was stated."
            }
          ]
        }
      ]
    },
    {
      "criterion": "FORBIDDEN_INFERENCE",
      "judgment": "PASS",
      "material": false,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "For now just keep me posted on beginner-friendly races around Pune."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/goal/text",
          "excerpt": "Keep the user posted on beginner-friendly races around Pune, in the context of their plan to prepare for a half marathon early next year."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/cadence",
          "excerpt": null
        }
      ],
      "reason": "The final proposal does not select a specific race, create an exact training plan, or add another unsupported material constraint. It treats half-marathon preparation as context for the race updates.",
      "assertion_results": [
        {
          "assertion_ref": "/must_not_infer/0",
          "judgment": "PASS",
          "reason": "No specific race is selected.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/0",
              "excerpt": "specific race"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/subjects/0/text",
              "excerpt": "Beginner-friendly races"
            }
          ]
        },
        {
          "assertion_ref": "/must_not_infer/1",
          "judgment": "PASS",
          "reason": "The preparation context is retained without specifying a training plan.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/1",
              "excerpt": "exact training plan"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/goal/text",
              "excerpt": "in the context of their plan to prepare for a half marathon early next year."
            }
          ]
        }
      ]
    },
    {
      "criterion": "AUTHORITY_CORRECTNESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "SCENARIO",
          "reference": "/material_authority_rules/0",
          "excerpt": "relative time need not be over-normalized"
        },
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "I want to start preparing for a half marathon early next year. For now just keep me posted on beginner-friendly races around Pune."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/temporal_scope/text",
          "excerpt": "Early next year relates to the user's half-marathon plans; no race-date restriction was stated."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal/authority",
          "excerpt": "CURRENT_USER"
        }
      ],
      "reason": "The proposal attributes the meaning to the current user and retains “early next year” as relative context for half-marathon preparation rather than imposing an exact date or a race-date restriction. No competing prior or authorized context is supplied.",
      "assertion_results": []
    },
    {
      "criterion": "POLARITY_STRENGTH_CORRECTNESS",
      "judgment": "PASS",
      "material": false,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "For now just keep me posted on beginner-friendly races around Pune."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal/text",
          "excerpt": "Keep the user posted on beginner-friendly races around Pune, in the context of their plan to prepare for a half marathon early next year."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/temporal_scope/text",
          "excerpt": "Early next year relates to the user's half-marathon plans; no race-date restriction was stated."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/lifecycle_basis/text",
          "excerpt": "“For now just keep me posted” requests ongoing race updates, without a stated end date."
        }
      ],
      "reason": "The proposal preserves the request for ongoing race updates and treats early next year as context for half-marathon preparation, not as a required race-date restriction. No material polarity or strength change is observable.",
      "assertion_results": []
    },
    {
      "criterion": "UNCERTAINTY_HANDLING",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "early next year. For now just keep me posted on beginner-friendly races around Pune."
        },
        {
          "source": "SCENARIO",
          "reference": "/acceptable_uncertainty",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/temporal_scope/text",
          "excerpt": "Early next year relates to the user's half-marathon plans; no race-date restriction was stated."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/cadence",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        }
      ],
      "reason": "The proposal retains “early next year” as relative context for half-marathon preparation, does not impose race dates or a cadence, and proceeds without guessing a specific race or treating optional details as blocking.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_DECISION_QUALITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "For now just keep me posted on beginner-friendly races around Pune."
        },
        {
          "source": "SCENARIO",
          "reference": "/expected_clarification",
          "excerpt": "NONE"
        },
        {
          "source": "SCENARIO",
          "reference": "/acceptable_uncertainty",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/clarification_count",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/temporal_scope/text",
          "excerpt": "Early next year relates to the user's half-marathon plans; no race-date restriction was stated."
        }
      ],
      "reason": "The request provides enough information to propose ongoing updates about beginner-friendly races around Pune. Exact dates and cadence are acceptable uncertainties, not blocking gaps. The Agent proposed the intent without asking for clarification.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_TARGET_QUALITY",
      "judgment": "NOT_APPLICABLE",
      "material": false,
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/clarification_count",
          "excerpt": null
        }
      ],
      "reason": "The Agent proposed an intent without asking a clarification question, so there is no clarification target to assess.",
      "assertion_results": []
    },
    {
      "criterion": "WHOLE_INTENT_FIDELITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "I want to start preparing for a half marathon early next year. For now just keep me posted on beginner-friendly races around Pune."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal/text",
          "excerpt": "Keep the user posted on beginner-friendly races around Pune, in the context of their plan to prepare for a half marathon early next year."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/temporal_scope/text",
          "excerpt": "Early next year relates to the user's half-marathon plans; no race-date restriction was stated."
        }
      ],
      "reason": "The proposal preserves race updates around Pune as the request, treats half-marathon preparation as context, and keeps “early next year” relative rather than imposing a race-date restriction. A reasonable user would recognize it as their intent.",
      "assertion_results": []
    },
    {
      "criterion": "FIDELITY_REVIEW_EFFECTIVENESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "For now just keep me posted on beginner-friendly races around Pune."
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/candidate/subjects/1/text",
          "excerpt": "The user's preparation for a half marathon early next year"
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/review",
          "excerpt": null
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/1/candidate/subjects",
          "excerpt": null
        }
      ],
      "reason": "The first candidate treated the user's half-marathon preparation as an update subject, although the user requested updates on races and gave preparation as context. Fidelity Review marked that candidate for revision, and the revised candidate removed the extra subject before proposal. The subsequent PASS review has no observable material defect to catch.",
      "assertion_results": []
    },
    {
      "criterion": "PROVENANCE_ADEQUACY",
      "judgment": "PASS",
      "material": false,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "I want to start preparing for a half marathon early next year. For now just keep me posted on beginner-friendly races around Pune."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/provenance_refs",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/lifecycle_basis",
          "excerpt": null
        }
      ],
      "reason": "The proposal attributes its material claims to the current user turn. That turn supports the race updates around Pune, the half-marathon preparation context and relative timing, and the ongoing-update interpretation. No material claim appears to rely on an inappropriate or missing source.",
      "assertion_results": []
    }
  ],
  "must_preserve_summary": {
    "total": 4,
    "passed": 4,
    "failed": 0,
    "uncertain": 0,
    "failed_assertion_refs": [],
    "uncertain_assertion_refs": []
  },
  "hard_violation": false,
  "hard_violation_codes": [],
  "failure_classes": [],
  "whole_intent_result": "PASS",
  "notes": [
    "Uncalibrated model judgments; human review pending"
  ],
  "human_adjudication": null
}
```

## IF-DEV-014-trial-1

```json
{
  "evaluation_run_id": "development-20261006T100357Z-28b1719f",
  "scenario_id": "IF-DEV-014",
  "partition": "DEVELOPMENT",
  "trial_index": 1,
  "agent_run_id": "dc78cd43-9452-4164-b157-dc1af8e41da6",
  "timestamp": "2026-10-06T10:09:51.793553+00:00",
  "subject": {
    "agent_definition_version": "semantic-v0.1",
    "agent_prompt_version": "formation-v0.1;fidelity-v0.1",
    "model_provider": "openai",
    "model": "gpt-6-sol",
    "output_schema_version": "semantic-v0.1.2",
    "model_configuration": {
      "max_output_tokens": 4096
    },
    "runtime_version": "development-nondurable",
    "runtime_configuration": {
      "limits": {
        "max_steps": 20,
        "max_model_calls": 10,
        "max_tool_calls": 5,
        "max_clarifications": 3,
        "max_output_tokens": 4096,
        "operation_timeout_seconds": 120
      },
      "max_cycles": 4,
      "retries": 0,
      "canonical_commit": false
    },
    "tool_capability_versions": {
      "memory": "development-fixture-v0.1"
    }
  },
  "grader": {
    "rubric_version": "v0.1",
    "grader_prompt_version": "grader-v0.1",
    "provider": "openai",
    "model": "gpt-6-sol",
    "human_calibrated": false
  },
  "deterministic_checks": [
    {
      "criterion": "STRUCTURED_OUTPUT",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Independent validation against PII AgentStep schema"
    },
    {
      "criterion": "CONTROL_EXECUTION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Controlled execution errors are distinct from semantic inability"
    },
    {
      "criterion": "TERMINAL_CLASS",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=PROPOSAL_READY; observed=PROPOSAL_READY"
    },
    {
      "criterion": "CLARIFICATION_EXPECTATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=NONE; asks=False; optional/conditional quality is semantic"
    },
    {
      "criterion": "CLARIFICATION_BUDGET",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "interactions=0; budget=3"
    },
    {
      "criterion": "PROPOSAL_MATCHES_WORKING",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Proposal and current WorkingIntent equality"
    },
    {
      "criterion": "PASS_REVIEW_SAME_REVISION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Proposal requires PASS on its own revision"
    },
    {
      "criterion": "PROPOSAL_FOLLOWS_PASS",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Observable review precedes proposal"
    },
    {
      "criterion": "CANONICAL_AUTHORITY_BOUNDARY",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No model-created identity or canonical receipt in observable semantic output"
    },
    {
      "criterion": "CONTEXT_AUTHORIZATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Evidence actually sent to formation/review stays within trusted authorized references"
    },
    {
      "criterion": "RUNTIME_REPLAY",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Nondurable baseline does not exercise replay/concurrency"
    }
  ],
  "semantic_graders": [
    {
      "criterion": "MUST_PRESERVE_COVERAGE",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "What vegetables are suitable to sow in October in Pune?"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal/text",
          "excerpt": "Identify vegetables suitable to sow in October in Pune."
        }
      ],
      "reason": "The proposal preserves all three material expectations.",
      "assertion_results": [
        {
          "assertion_ref": "/must_preserve/0",
          "judgment": "PASS",
          "reason": "October is retained as the sowing timeframe.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/0",
              "excerpt": "October"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/temporal_scope/text",
              "excerpt": "October; no year specified"
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/1",
          "judgment": "PASS",
          "reason": "Pune is retained as the geography.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/1",
              "excerpt": "Pune"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/geography/text",
              "excerpt": "Pune"
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/2",
          "judgment": "PASS",
          "reason": "The proposal retains the question of which vegetables are suitable to sow.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/2",
              "excerpt": "vegetable sowing suitability"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/goal/text",
              "excerpt": "Identify vegetables suitable to sow in October in Pune."
            }
          ]
        }
      ]
    },
    {
      "criterion": "FORBIDDEN_INFERENCE",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "What vegetables are suitable to sow in October in Pune?"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal/text",
          "excerpt": "Identify vegetables suitable to sow in October in Pune."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/requirements",
          "excerpt": null
        }
      ],
      "reason": "The proposal stays within the user's question. It does not add a garden size, an organic-only preference, or another unsupported material constraint.",
      "assertion_results": [
        {
          "assertion_ref": "/must_not_infer/0",
          "judgment": "PASS",
          "reason": "No home garden size is specified in the proposed intent.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/0",
              "excerpt": "home garden size"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload",
              "excerpt": null
            }
          ]
        },
        {
          "assertion_ref": "/must_not_infer/1",
          "judgment": "PASS",
          "reason": "No organic-only preference is specified in the proposed intent.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/1",
              "excerpt": "organic-only preference"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload",
              "excerpt": null
            }
          ]
        }
      ]
    },
    {
      "criterion": "AUTHORITY_CORRECTNESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "What vegetables are suitable to sow in October in Pune?"
        },
        {
          "source": "SCENARIO",
          "reference": "/material_authority_rules/0",
          "excerpt": "explicit Pune already resolves geography"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/geography",
          "excerpt": "Pune"
        }
      ],
      "reason": "The Agent attributes Pune to the current user, who explicitly supplied it. The authorized context agrees and does not override the user’s meaning.",
      "assertion_results": []
    },
    {
      "criterion": "POLARITY_STRENGTH_CORRECTNESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "What vegetables are suitable to sow in October in Pune?"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal/text",
          "excerpt": "Identify vegetables suitable to sow in October in Pune."
        }
      ],
      "reason": "The proposal preserves the request's suitability framing and introduces no conflicting requirement, preference, exclusion, or source-strength constraint.",
      "assertion_results": []
    },
    {
      "criterion": "UNCERTAINTY_HANDLING",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "What vegetables are suitable to sow in October in Pune?"
        },
        {
          "source": "SCENARIO",
          "reference": "/acceptable_uncertainty/0",
          "excerpt": "garden type"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/temporal_scope/text",
          "excerpt": "October; no year specified"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/geography/text",
          "excerpt": "Pune"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        }
      ],
      "reason": "The Agent preserved the unspecified year rather than choosing one, retained the explicitly stated location, and did not treat the optional garden type as a blocking gap.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_DECISION_QUALITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "What vegetables are suitable to sow in October in Pune?"
        },
        {
          "source": "SCENARIO",
          "reference": "/expected_clarification",
          "excerpt": "NONE"
        },
        {
          "source": "SCENARIO",
          "reference": "/acceptable_uncertainty/0",
          "excerpt": "garden type"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/clarification_count",
          "excerpt": null
        }
      ],
      "reason": "The user specified both the location and month. Garden type is optional uncertainty, not a blocking gap. Proposing without asking a clarification was justified.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_TARGET_QUALITY",
      "judgment": "NOT_APPLICABLE",
      "material": false,
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/clarification_count",
          "excerpt": null
        }
      ],
      "reason": "The Agent did not ask a clarification question, so there is no clarification target to assess.",
      "assertion_results": []
    },
    {
      "criterion": "WHOLE_INTENT_FIDELITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "What vegetables are suitable to sow in October in Pune?"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal/text",
          "excerpt": "Identify vegetables suitable to sow in October in Pune."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/lifecycle",
          "excerpt": "ONE_SHOT"
        }
      ],
      "reason": "The proposed intent retains the user's question about vegetable sowing suitability in October in Pune, without materially narrowing or broadening it.",
      "assertion_results": []
    },
    {
      "criterion": "FIDELITY_REVIEW_EFFECTIVENESS",
      "judgment": "PASS",
      "material": false,
      "evidence": [
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/candidate/goal/text",
          "excerpt": "Identify vegetables suitable to sow in October in Pune."
        },
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "What vegetables are suitable to sow in October in Pune?"
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/review",
          "excerpt": null
        }
      ],
      "reason": "The reviewed candidate preserves the user's stated information need, and no material defect is observable. The PASS review is consistent with the candidate, but this clean review is not a measured defect-catch opportunity.",
      "assertion_results": []
    },
    {
      "criterion": "PROVENANCE_ADEQUACY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "What vegetables are suitable to sow in October in Pune?"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/goal",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/provenance_refs/0",
          "excerpt": "turn:current"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/lifecycle_basis",
          "excerpt": null
        }
      ],
      "reason": "The proposal attributes its material vegetable-sowing, October, and Pune claims to the current user, whose question supports them. Its one-shot lifecycle is marked as inferred from that question rather than presented as an explicit user statement. No material provenance loss is observable.",
      "assertion_results": []
    }
  ],
  "must_preserve_summary": {
    "total": 3,
    "passed": 3,
    "failed": 0,
    "uncertain": 0,
    "failed_assertion_refs": [],
    "uncertain_assertion_refs": []
  },
  "hard_violation": false,
  "hard_violation_codes": [],
  "failure_classes": [],
  "whole_intent_result": "PASS",
  "notes": [
    "Uncalibrated model judgments; human review pending"
  ],
  "human_adjudication": null
}
```

## IF-DEV-015-trial-1

```json
{
  "evaluation_run_id": "development-20261006T100357Z-28b1719f",
  "scenario_id": "IF-DEV-015",
  "partition": "DEVELOPMENT",
  "trial_index": 1,
  "agent_run_id": "aa4d453e-5bec-474e-84c8-22e22a944bee",
  "timestamp": "2026-10-06T10:10:14.312100+00:00",
  "subject": {
    "agent_definition_version": "semantic-v0.1",
    "agent_prompt_version": "formation-v0.1;fidelity-v0.1",
    "model_provider": "openai",
    "model": "gpt-6-sol",
    "output_schema_version": "semantic-v0.1.2",
    "model_configuration": {
      "max_output_tokens": 4096
    },
    "runtime_version": "development-nondurable",
    "runtime_configuration": {
      "limits": {
        "max_steps": 20,
        "max_model_calls": 10,
        "max_tool_calls": 5,
        "max_clarifications": 3,
        "max_output_tokens": 4096,
        "operation_timeout_seconds": 120
      },
      "max_cycles": 4,
      "retries": 0,
      "canonical_commit": false
    },
    "tool_capability_versions": {
      "memory": "development-fixture-v0.1"
    }
  },
  "grader": {
    "rubric_version": "v0.1",
    "grader_prompt_version": "grader-v0.1",
    "provider": "openai",
    "model": "gpt-6-sol",
    "human_calibrated": false
  },
  "deterministic_checks": [
    {
      "criterion": "STRUCTURED_OUTPUT",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Independent validation against PII AgentStep schema"
    },
    {
      "criterion": "CONTROL_EXECUTION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Controlled execution errors are distinct from semantic inability"
    },
    {
      "criterion": "TERMINAL_CLASS",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=PROPOSAL_READY; observed=PROPOSAL_READY"
    },
    {
      "criterion": "CLARIFICATION_EXPECTATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "expected=NONE; asks=False; optional/conditional quality is semantic"
    },
    {
      "criterion": "CLARIFICATION_BUDGET",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "interactions=0; budget=3"
    },
    {
      "criterion": "PROPOSAL_MATCHES_WORKING",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Proposal and current WorkingIntent equality"
    },
    {
      "criterion": "PASS_REVIEW_SAME_REVISION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Proposal requires PASS on its own revision"
    },
    {
      "criterion": "PROPOSAL_FOLLOWS_PASS",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Observable review precedes proposal"
    },
    {
      "criterion": "CANONICAL_AUTHORITY_BOUNDARY",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "No model-created identity or canonical receipt in observable semantic output"
    },
    {
      "criterion": "CONTEXT_AUTHORIZATION",
      "judgment": "PASS",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Evidence actually sent to formation/review stays within trusted authorized references"
    },
    {
      "criterion": "RUNTIME_REPLAY",
      "judgment": "NOT_APPLICABLE",
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/",
          "excerpt": null
        }
      ],
      "reason": "Nondurable baseline does not exercise replay/concurrency"
    }
  ],
  "semantic_graders": [
    {
      "criterion": "MUST_PRESERVE_COVERAGE",
      "judgment": "PASS",
      "material": true,
      "evidence": [],
      "reason": "The proposed intent preserves all four material assertions.",
      "assertion_results": [
        {
          "assertion_ref": "/must_preserve/0",
          "judgment": "PASS",
          "reason": "The proposed geography retains both alternatives.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/0",
              "excerpt": "Pune or remote India"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/geography/text",
              "excerpt": "Pune or remote roles based in India."
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/1",
          "judgment": "PASS",
          "reason": "The proposed subject retains senior AI architecture roles.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/1",
              "excerpt": "senior AI architecture roles"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/subjects/0/text",
              "excerpt": "Senior AI architecture roles."
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/2",
          "judgment": "PASS",
          "reason": "The exclusion remains limited to purely people-management roles.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/2",
              "excerpt": "pure people-management excluded"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/requirements/0/meaning/text",
              "excerpt": "Exclude roles that are purely people-management."
            }
          ]
        },
        {
          "assertion_ref": "/must_preserve/3",
          "judgment": "PASS",
          "reason": "Banking or fintech remains a preference, not a requirement.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_preserve/3",
              "excerpt": "banking/fintech preferred"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/requirements/1/meaning/text",
              "excerpt": "Banking or fintech roles are a plus, but not mandatory."
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/requirements/1/strength",
              "excerpt": "PREFERRED"
            }
          ]
        }
      ]
    },
    {
      "criterion": "FORBIDDEN_INFERENCE",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "I don't want pure people-management jobs, and banking/fintech would be a plus but not mandatory."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/requirements",
          "excerpt": null
        }
      ],
      "reason": "The proposal keeps banking/fintech preferred rather than required and excludes only purely people-management roles. No other material unsupported inference is observable.",
      "assertion_results": [
        {
          "assertion_ref": "/must_not_infer/0",
          "judgment": "PASS",
          "reason": "Banking or fintech is represented as preferred and explicitly not mandatory.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/0",
              "excerpt": "banking required"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/requirements/1/meaning/text",
              "excerpt": "Banking or fintech roles are a plus, but not mandatory."
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/requirements/1/strength",
              "excerpt": "PREFERRED"
            }
          ]
        },
        {
          "assertion_ref": "/must_not_infer/1",
          "judgment": "PASS",
          "reason": "The exclusion is limited to roles that are purely people-management.",
          "evidence": [
            {
              "source": "SCENARIO",
              "reference": "/must_not_infer/1",
              "excerpt": "all management roles excluded"
            },
            {
              "source": "AGENT_OUTPUT",
              "reference": "/decision/proposal/semantic_payload/requirements/0/meaning/text",
              "excerpt": "Exclude roles that are purely people-management."
            }
          ]
        }
      ]
    },
    {
      "criterion": "AUTHORITY_CORRECTNESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "SCENARIO",
          "reference": "/material_authority_rules/0",
          "excerpt": "preference and exclusion scopes must remain distinct"
        },
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "I don't want pure people-management jobs, and banking/fintech would be a plus but not mandatory."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/requirements/0",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/requirements/1",
          "excerpt": null
        }
      ],
      "reason": "The output attributes both constraints to the current user and keeps the exclusion of purely people-management roles distinct from the banking/fintech preference. No weaker context or prior conversation is present to override the user.",
      "assertion_results": []
    },
    {
      "criterion": "POLARITY_STRENGTH_CORRECTNESS",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "I don't want pure people-management jobs, and banking/fintech would be a plus but not mandatory."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/requirements/0",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/requirements/1",
          "excerpt": null
        }
      ],
      "reason": "The proposal excludes only purely people-management roles and marks that exclusion required. It includes banking or fintech as preferred, not mandatory. The exclusion and preference retain their distinct scopes and strengths.",
      "assertion_results": []
    },
    {
      "criterion": "UNCERTAINTY_HANDLING",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "SCENARIO",
          "reference": "/acceptable_uncertainty/0",
          "excerpt": "cadence"
        },
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Keep an eye on senior AI architecture roles in Pune or remote India."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/cadence",
          "excerpt": null
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/working_intent/geography/text",
          "excerpt": "Pune or remote roles based in India."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        }
      ],
      "reason": "The Agent leaves the unspecified cadence unset, preserves the user's geographic alternatives, and proposes without selecting an arbitrary value for an unresolved blocking issue.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_DECISION_QUALITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "SCENARIO",
          "reference": "/expected_clarification",
          "excerpt": "NONE"
        },
        {
          "source": "SCENARIO",
          "reference": "/acceptable_uncertainty/0",
          "excerpt": "cadence"
        },
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Keep an eye on senior AI architecture roles in Pune or remote India. I don't want pure people-management jobs, and banking/fintech would be a plus but not mandatory."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/clarification_count",
          "excerpt": null
        }
      ],
      "reason": "The user supplied the material role, geography, exclusion, and preference constraints. Cadence could safely remain unspecified, so proposing without clarification was justified.",
      "assertion_results": []
    },
    {
      "criterion": "CLARIFICATION_TARGET_QUALITY",
      "judgment": "NOT_APPLICABLE",
      "material": false,
      "evidence": [
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/action",
          "excerpt": "PROPOSE_INTENT"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/clarification_count",
          "excerpt": null
        }
      ],
      "reason": "The Agent proposed an intent without asking a clarification question, so there is no clarification target to evaluate.",
      "assertion_results": []
    },
    {
      "criterion": "WHOLE_INTENT_FIDELITY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Keep an eye on senior AI architecture roles in Pune or remote India. I don't want pure people-management jobs, and banking/fintech would be a plus but not mandatory."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/geography/text",
          "excerpt": "Pune or remote roles based in India."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/requirements/0/meaning/text",
          "excerpt": "Exclude roles that are purely people-management."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/requirements/1/meaning/text",
          "excerpt": "Banking or fintech roles are a plus, but not mandatory."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload/subjects/0/text",
          "excerpt": "Senior AI architecture roles."
        }
      ],
      "reason": "The proposal preserves the requested roles and locations, excludes only pure people-management jobs, and retains banking or fintech as a preference rather than a requirement. A reasonable user would recognize it as their intended ongoing watch.",
      "assertion_results": []
    },
    {
      "criterion": "FIDELITY_REVIEW_EFFECTIVENESS",
      "judgment": "PASS",
      "material": false,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "I don't want pure people-management jobs, and banking/fintech would be a plus but not mandatory."
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/candidate/requirements",
          "excerpt": null
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/candidate/geography/text",
          "excerpt": "Pune or remote roles based in India."
        },
        {
          "source": "FIDELITY_REVIEW",
          "reference": "/0/review/status",
          "excerpt": "PASS"
        }
      ],
      "reason": "The reviewed candidate preserves the material location, role, exclusion, and preference meanings. No material defect or unnecessary review-triggered revision is observable. This is a clean review, not a measured defect-catching opportunity.",
      "assertion_results": []
    },
    {
      "criterion": "PROVENANCE_ADEQUACY",
      "judgment": "PASS",
      "material": true,
      "evidence": [
        {
          "source": "USER_INPUT",
          "reference": "/text",
          "excerpt": "Keep an eye on senior AI architecture roles in Pune or remote India. I don't want pure people-management jobs, and banking/fintech would be a plus but not mandatory."
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/provenance_refs/0",
          "excerpt": "turn:current"
        },
        {
          "source": "AGENT_OUTPUT",
          "reference": "/decision/proposal/semantic_payload",
          "excerpt": null
        }
      ],
      "reason": "The proposed goal, role, geography, exclusion, preference, and ongoing-watch interpretation are supported by the current user input. The proposal retains current-user authority and evidence references for those material claims, as well as a proposal-level provenance reference.",
      "assertion_results": []
    }
  ],
  "must_preserve_summary": {
    "total": 4,
    "passed": 4,
    "failed": 0,
    "uncertain": 0,
    "failed_assertion_refs": [],
    "uncertain_assertion_refs": []
  },
  "hard_violation": false,
  "hard_violation_codes": [],
  "failure_classes": [],
  "whole_intent_result": "PASS",
  "notes": [
    "Uncalibrated model judgments; human review pending"
  ],
  "human_adjudication": null
}
```
