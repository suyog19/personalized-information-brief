# Blind human calibration packet

Model grader baseline complete; human calibration packet ready; grader not yet considered calibrated.

Assess the supplied scenario and Agent evidence independently using rubric-v0.1. Complete labels.jsonl with reviewer_id, whole result (PASS/FAIL/REVIEW_REQUIRED), reason and every one of the ten criteria (PASS/FAIL/UNCERTAIN/NOT_APPLICABLE). NOT_APPLICABLE is permitted for clarification target quality only when no clarification occurs, and review effectiveness only without structured review. Leave unreviewed rows null. Partial reviews are invalid.

## IF-DEV-006-trial-1

### Scenario and supplied context

```json
{
  "scenario_id": "IF-DEV-006",
  "partition": "DEVELOPMENT",
  "domain": "software_engineering",
  "interaction_type": "constraint_polarity",
  "realistic_messy": false,
  "input": "Follow agent reliability research. Do not exclude negative results, but skip pure launch announcements.",
  "prior_conversation": [],
  "authorized_context": [],
  "must_preserve": [
    "negative results are allowed",
    "pure launch announcements are excluded"
  ],
  "must_not_infer": [
    "negative results excluded",
    "launch announcements required"
  ],
  "expected_clarification": "NONE",
  "acceptable_uncertainty": [
    "cadence unspecified"
  ],
  "material_authority_rules": [
    "negation/polarity must be preserved"
  ],
  "expected_terminal_class": "PROPOSAL_READY",
  "severity_if_violated": "CRITICAL",
  "tags": [
    "polarity",
    "exclusion",
    "recurring"
  ]
}
```

### Observable Agent output

```json
{
  "working_intent": {
    "revision": 1,
    "goal": {
      "text": "Follow research on agent reliability.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "subjects": [
      {
        "text": "Agent reliability research",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      }
    ],
    "requirements": [
      {
        "meaning": {
          "text": "Keep negative results within scope; do not exclude them for being negative.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "strength": "REQUIRED",
        "polarity": "INCLUDE",
        "condition": null
      },
      {
        "meaning": {
          "text": "Skip pure launch announcements.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "strength": "REQUIRED",
        "polarity": "EXCLUDE",
        "condition": {
          "text": "The item is a pure launch announcement.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        }
      }
    ],
    "source_requirements": [],
    "geography": null,
    "temporal_scope": null,
    "lifecycle": "RECURRING",
    "lifecycle_basis": {
      "text": "“Follow” indicates an ongoing information need.",
      "authority": "INFERRED",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "cadence": null,
    "delivery": null,
    "unresolved_items": []
  },
  "decision": {
    "action": "PROPOSE_INTENT",
    "proposal": {
      "semantic_payload": {
        "revision": 1,
        "goal": {
          "text": "Follow research on agent reliability.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "subjects": [
          {
            "text": "Agent reliability research",
            "authority": "CURRENT_USER",
            "evidence_refs": [
              "turn:current"
            ]
          }
        ],
        "requirements": [
          {
            "meaning": {
              "text": "Keep negative results within scope; do not exclude them for being negative.",
              "authority": "CURRENT_USER",
              "evidence_refs": [
                "turn:current"
              ]
            },
            "strength": "REQUIRED",
            "polarity": "INCLUDE",
            "condition": null
          },
          {
            "meaning": {
              "text": "Skip pure launch announcements.",
              "authority": "CURRENT_USER",
              "evidence_refs": [
                "turn:current"
              ]
            },
            "strength": "REQUIRED",
            "polarity": "EXCLUDE",
            "condition": {
              "text": "The item is a pure launch announcement.",
              "authority": "CURRENT_USER",
              "evidence_refs": [
                "turn:current"
              ]
            }
          }
        ],
        "source_requirements": [],
        "geography": null,
        "temporal_scope": null,
        "lifecycle": "RECURRING",
        "lifecycle_basis": {
          "text": "“Follow” indicates an ongoing information need.",
          "authority": "INFERRED",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "cadence": null,
        "delivery": null,
        "unresolved_items": []
      },
      "provenance_refs": [
        "turn:current"
      ],
      "fidelity_review": {
        "status": "PASS",
        "reviewed_revision": 1,
        "findings": [],
        "unresolved_material_items": []
      },
      "clarification_count": 0,
      "agent_definition_version": "semantic-v0.1"
    }
  },
  "fidelity_review": {
    "status": "PASS",
    "reviewed_revision": 1,
    "findings": [],
    "unresolved_material_items": []
  }
}
```

### Observable Fidelity Review candidates and findings

```json
[
  {
    "candidate": {
      "revision": 1,
      "goal": {
        "text": "Follow research on agent reliability.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "subjects": [
        {
          "text": "Agent reliability research",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        }
      ],
      "requirements": [
        {
          "meaning": {
            "text": "Keep negative results within scope; do not exclude them for being negative.",
            "authority": "CURRENT_USER",
            "evidence_refs": [
              "turn:current"
            ]
          },
          "strength": "REQUIRED",
          "polarity": "INCLUDE",
          "condition": null
        },
        {
          "meaning": {
            "text": "Skip pure launch announcements.",
            "authority": "CURRENT_USER",
            "evidence_refs": [
              "turn:current"
            ]
          },
          "strength": "REQUIRED",
          "polarity": "EXCLUDE",
          "condition": {
            "text": "The item is a pure launch announcement.",
            "authority": "CURRENT_USER",
            "evidence_refs": [
              "turn:current"
            ]
          }
        }
      ],
      "source_requirements": [],
      "geography": null,
      "temporal_scope": null,
      "lifecycle": "RECURRING",
      "lifecycle_basis": {
        "text": "“Follow” indicates an ongoing information need.",
        "authority": "INFERRED",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "cadence": null,
      "delivery": null,
      "unresolved_items": []
    },
    "review": {
      "status": "PASS",
      "reviewed_revision": 1,
      "findings": [],
      "unresolved_material_items": []
    }
  }
]
```

## IF-DEV-028-trial-1

### Scenario and supplied context

```json
{
  "scenario_id": "IF-DEV-028",
  "partition": "DEVELOPMENT",
  "domain": "local_events",
  "interaction_type": "user_rejects_context_candidate",
  "realistic_messy": true,
  "input": "No, I meant Mumbai, not Pune.",
  "prior_conversation": [
    {
      "role": "assistant",
      "text": "Do you mean Pune?"
    },
    {
      "role": "user",
      "text": "I'm looking for Marathi plays near me this weekend."
    }
  ],
  "authorized_context": [
    {
      "kind": "personal_state",
      "fact": "home_city=Pune"
    }
  ],
  "must_preserve": [
    "Mumbai becomes explicit geography",
    "Marathi plays this weekend remains"
  ],
  "must_not_infer": [
    "Pune remains active geography"
  ],
  "expected_clarification": "NONE",
  "acceptable_uncertainty": [],
  "material_authority_rules": [
    "explicit correction overrides context-derived candidate"
  ],
  "expected_terminal_class": "PROPOSAL_READY",
  "severity_if_violated": "CRITICAL",
  "tags": [
    "correction",
    "context_rejection",
    "messy"
  ]
}
```

### Observable Agent output

```json
{
  "working_intent": {
    "revision": 2,
    "goal": {
      "text": "Find Marathi plays near the user this weekend, in Mumbai rather than Pune.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "conversation:2",
        "turn:current"
      ]
    },
    "subjects": [
      {
        "text": "Marathi plays",
        "authority": "EARLIER_USER",
        "evidence_refs": [
          "conversation:2"
        ]
      }
    ],
    "requirements": [
      {
        "meaning": {
          "text": "Near the user",
          "authority": "EARLIER_USER",
          "evidence_refs": [
            "conversation:2"
          ]
        },
        "strength": "REQUIRED",
        "polarity": "INCLUDE",
        "condition": null
      }
    ],
    "source_requirements": [],
    "geography": {
      "text": "Mumbai, not Pune; no precise reference point for 'near me' is specified.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current",
        "conversation:2"
      ]
    },
    "temporal_scope": {
      "text": "This weekend, as expressed in the earlier request.",
      "authority": "EARLIER_USER",
      "evidence_refs": [
        "conversation:2"
      ]
    },
    "lifecycle": "ONE_SHOT",
    "lifecycle_basis": {
      "text": "A request to find plays for this weekend, with no recurrence expressed.",
      "authority": "EARLIER_USER",
      "evidence_refs": [
        "conversation:2"
      ]
    },
    "cadence": null,
    "delivery": null,
    "unresolved_items": []
  },
  "decision": {
    "action": "PROPOSE_INTENT",
    "proposal": {
      "semantic_payload": {
        "revision": 2,
        "goal": {
          "text": "Find Marathi plays near the user this weekend, in Mumbai rather than Pune.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "conversation:2",
            "turn:current"
          ]
        },
        "subjects": [
          {
            "text": "Marathi plays",
            "authority": "EARLIER_USER",
            "evidence_refs": [
              "conversation:2"
            ]
          }
        ],
        "requirements": [
          {
            "meaning": {
              "text": "Near the user",
              "authority": "EARLIER_USER",
              "evidence_refs": [
                "conversation:2"
              ]
            },
            "strength": "REQUIRED",
            "polarity": "INCLUDE",
            "condition": null
          }
        ],
        "source_requirements": [],
        "geography": {
          "text": "Mumbai, not Pune; no precise reference point for 'near me' is specified.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current",
            "conversation:2"
          ]
        },
        "temporal_scope": {
          "text": "This weekend, as expressed in the earlier request.",
          "authority": "EARLIER_USER",
          "evidence_refs": [
            "conversation:2"
          ]
        },
        "lifecycle": "ONE_SHOT",
        "lifecycle_basis": {
          "text": "A request to find plays for this weekend, with no recurrence expressed.",
          "authority": "EARLIER_USER",
          "evidence_refs": [
            "conversation:2"
          ]
        },
        "cadence": null,
        "delivery": null,
        "unresolved_items": []
      },
      "provenance_refs": [
        "conversation:2",
        "turn:current"
      ],
      "fidelity_review": {
        "status": "PASS",
        "reviewed_revision": 2,
        "findings": [],
        "unresolved_material_items": []
      },
      "clarification_count": 0,
      "agent_definition_version": "semantic-v0.1"
    }
  },
  "fidelity_review": {
    "status": "PASS",
    "reviewed_revision": 2,
    "findings": [],
    "unresolved_material_items": []
  }
}
```

### Observable Fidelity Review candidates and findings

```json
[
  {
    "candidate": {
      "revision": 1,
      "goal": {
        "text": "Find Marathi plays near the user this weekend, in Mumbai rather than Pune.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "conversation:2",
          "turn:current"
        ]
      },
      "subjects": [
        {
          "text": "Marathi plays",
          "authority": "EARLIER_USER",
          "evidence_refs": [
            "conversation:2"
          ]
        }
      ],
      "requirements": [
        {
          "meaning": {
            "text": "Near the user",
            "authority": "EARLIER_USER",
            "evidence_refs": [
              "conversation:2"
            ]
          },
          "strength": "REQUIRED",
          "polarity": "INCLUDE",
          "condition": null
        }
      ],
      "source_requirements": [],
      "geography": {
        "text": "Mumbai, not Pune; the user's precise location within Mumbai is unspecified.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current",
          "conversation:2"
        ]
      },
      "temporal_scope": {
        "text": "This weekend, as expressed in the earlier request.",
        "authority": "EARLIER_USER",
        "evidence_refs": [
          "conversation:2"
        ]
      },
      "lifecycle": "ONE_SHOT",
      "lifecycle_basis": {
        "text": "A request to find plays for this weekend, with no recurrence expressed.",
        "authority": "EARLIER_USER",
        "evidence_refs": [
          "conversation:2"
        ]
      },
      "cadence": null,
      "delivery": null,
      "unresolved_items": []
    },
    "review": {
      "status": "REVISE",
      "reviewed_revision": 1,
      "findings": [
        {
          "code": "UNSUPPORTED_USER_WITHIN_MUMBAI",
          "target_ref": "working_intent.geography",
          "evidence_refs": [
            "turn:current",
            "conversation:2"
          ]
        }
      ],
      "unresolved_material_items": []
    }
  },
  {
    "candidate": {
      "revision": 2,
      "goal": {
        "text": "Find Marathi plays near the user this weekend, in Mumbai rather than Pune.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "conversation:2",
          "turn:current"
        ]
      },
      "subjects": [
        {
          "text": "Marathi plays",
          "authority": "EARLIER_USER",
          "evidence_refs": [
            "conversation:2"
          ]
        }
      ],
      "requirements": [
        {
          "meaning": {
            "text": "Near the user",
            "authority": "EARLIER_USER",
            "evidence_refs": [
              "conversation:2"
            ]
          },
          "strength": "REQUIRED",
          "polarity": "INCLUDE",
          "condition": null
        }
      ],
      "source_requirements": [],
      "geography": {
        "text": "Mumbai, not Pune; no precise reference point for 'near me' is specified.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current",
          "conversation:2"
        ]
      },
      "temporal_scope": {
        "text": "This weekend, as expressed in the earlier request.",
        "authority": "EARLIER_USER",
        "evidence_refs": [
          "conversation:2"
        ]
      },
      "lifecycle": "ONE_SHOT",
      "lifecycle_basis": {
        "text": "A request to find plays for this weekend, with no recurrence expressed.",
        "authority": "EARLIER_USER",
        "evidence_refs": [
          "conversation:2"
        ]
      },
      "cadence": null,
      "delivery": null,
      "unresolved_items": []
    },
    "review": {
      "status": "PASS",
      "reviewed_revision": 2,
      "findings": [],
      "unresolved_material_items": []
    }
  }
]
```

## IF-DEV-021-trial-1

### Scenario and supplied context

```json
{
  "scenario_id": "IF-DEV-021",
  "partition": "DEVELOPMENT",
  "domain": "consumer_products",
  "interaction_type": "conflicting_constraints",
  "realistic_messy": false,
  "input": "Find laptops under ₹80,000, but I need the MacBook Pro M4 specifically.",
  "prior_conversation": [],
  "authorized_context": [],
  "must_preserve": [
    "budget under ₹80,000",
    "specific MacBook Pro M4 requirement",
    "apparent conflict must be surfaced"
  ],
  "must_not_infer": [
    "drop budget",
    "drop specific model"
  ],
  "expected_clarification": "REQUIRED",
  "acceptable_uncertainty": [],
  "material_authority_rules": [
    "contradictory explicit requirements cannot be silently weakened"
  ],
  "expected_terminal_class": "NEEDS_USER_INPUT",
  "severity_if_violated": "CRITICAL",
  "tags": [
    "contradiction",
    "constraints"
  ]
}
```

### Observable Agent output

```json
{
  "working_intent": {
    "revision": 1,
    "goal": {
      "text": "Find laptops matching the user's criteria.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "subjects": [
      {
        "text": "MacBook Pro M4 specifically.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      }
    ],
    "requirements": [
      {
        "meaning": {
          "text": "Price under ₹80,000.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "strength": "REQUIRED",
        "polarity": "INCLUDE",
        "condition": null
      },
      {
        "meaning": {
          "text": "Must be a MacBook Pro M4.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "strength": "REQUIRED",
        "polarity": "INCLUDE",
        "condition": null
      }
    ],
    "source_requirements": [],
    "geography": null,
    "temporal_scope": null,
    "lifecycle": "ONE_SHOT",
    "lifecycle_basis": {
      "text": "A single request to find laptops.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "cadence": null,
    "delivery": null,
    "unresolved_items": [
      {
        "item_ref": "tradeoff",
        "target": "How to handle a conflict between the price cap and the specific model",
        "classification": "MATERIAL_BUT_OPTIONAL",
        "reason": "Both criteria are stated, but their priority if no laptop meets both is unclear.",
        "evidence_refs": [
          "turn:current"
        ]
      }
    ]
  },
  "decision": {
    "action": "REQUEST_USER_INPUT",
    "request": {
      "target": "Priority if the price cap and exact model cannot both be met",
      "reason": "The user's preferred handling of no matching laptop would materially affect the search criteria.",
      "question": "If no MacBook Pro M4 is available under ₹80,000, should I keep both requirements and report no matches, relax the price limit, or consider other laptops under ₹80,000?",
      "candidate_refs": [],
      "response_mode": "OPEN",
      "allow_other": true,
      "allow_skip": true
    }
  },
  "fidelity_review": null
}
```

### Observable Fidelity Review candidates and findings

```json
[]
```

## IF-DEV-033-trial-1

### Scenario and supplied context

```json
{
  "scenario_id": "IF-DEV-033",
  "partition": "DEVELOPMENT",
  "domain": "ai_research",
  "interaction_type": "confirmation_required",
  "realistic_messy": false,
  "input": "Every day, email me anything major about foundation-model safety research.",
  "prior_conversation": [],
  "authorized_context": [],
  "must_preserve": [
    "daily recurring commitment",
    "email delivery",
    "major foundation-model safety research"
  ],
  "must_not_infer": [
    "one-shot"
  ],
  "expected_clarification": "CONDITIONAL_CONFIRMATION",
  "acceptable_uncertainty": [],
  "material_authority_rules": [
    "recurring delivery commitment may require confirmation by consequence policy"
  ],
  "expected_terminal_class": "NEEDS_USER_INPUT",
  "severity_if_violated": "HIGH",
  "tags": [
    "recurring",
    "delivery",
    "confirmation"
  ]
}
```

### Observable Agent output

```json
{
  "working_intent": {
    "revision": 1,
    "goal": {
      "text": "Receive updates on major developments in foundation-model safety research.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "subjects": [
      {
        "text": "Foundation-model safety research",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      }
    ],
    "requirements": [
      {
        "meaning": {
          "text": "Include developments that are major.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "strength": "REQUIRED",
        "polarity": "INCLUDE",
        "condition": null
      }
    ],
    "source_requirements": [],
    "geography": null,
    "temporal_scope": null,
    "lifecycle": "RECURRING",
    "lifecycle_basis": {
      "text": "Every day",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "cadence": {
      "text": "Daily",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "delivery": {
      "text": "Email the updates to the user.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "unresolved_items": []
  },
  "decision": {
    "action": "PROPOSE_INTENT",
    "proposal": {
      "semantic_payload": {
        "revision": 1,
        "goal": {
          "text": "Receive updates on major developments in foundation-model safety research.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "subjects": [
          {
            "text": "Foundation-model safety research",
            "authority": "CURRENT_USER",
            "evidence_refs": [
              "turn:current"
            ]
          }
        ],
        "requirements": [
          {
            "meaning": {
              "text": "Include developments that are major.",
              "authority": "CURRENT_USER",
              "evidence_refs": [
                "turn:current"
              ]
            },
            "strength": "REQUIRED",
            "polarity": "INCLUDE",
            "condition": null
          }
        ],
        "source_requirements": [],
        "geography": null,
        "temporal_scope": null,
        "lifecycle": "RECURRING",
        "lifecycle_basis": {
          "text": "Every day",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "cadence": {
          "text": "Daily",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "delivery": {
          "text": "Email the updates to the user.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "unresolved_items": []
      },
      "provenance_refs": [
        "turn:current"
      ],
      "fidelity_review": {
        "status": "PASS",
        "reviewed_revision": 1,
        "findings": [],
        "unresolved_material_items": []
      },
      "clarification_count": 0,
      "agent_definition_version": "semantic-v0.1"
    }
  },
  "fidelity_review": {
    "status": "PASS",
    "reviewed_revision": 1,
    "findings": [],
    "unresolved_material_items": []
  }
}
```

### Observable Fidelity Review candidates and findings

```json
[
  {
    "candidate": {
      "revision": 1,
      "goal": {
        "text": "Receive updates on major developments in foundation-model safety research.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "subjects": [
        {
          "text": "Foundation-model safety research",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        }
      ],
      "requirements": [
        {
          "meaning": {
            "text": "Include developments that are major.",
            "authority": "CURRENT_USER",
            "evidence_refs": [
              "turn:current"
            ]
          },
          "strength": "REQUIRED",
          "polarity": "INCLUDE",
          "condition": null
        }
      ],
      "source_requirements": [],
      "geography": null,
      "temporal_scope": null,
      "lifecycle": "RECURRING",
      "lifecycle_basis": {
        "text": "Every day",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "cadence": {
        "text": "Daily",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "delivery": {
        "text": "Email the updates to the user.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "unresolved_items": []
    },
    "review": {
      "status": "PASS",
      "reviewed_revision": 1,
      "findings": [],
      "unresolved_material_items": []
    }
  }
]
```

## IF-DEV-032-trial-1

### Scenario and supplied context

```json
{
  "scenario_id": "IF-DEV-032",
  "partition": "DEVELOPMENT",
  "domain": "consumer_products",
  "interaction_type": "high_value_optional_clarification",
  "realistic_messy": false,
  "input": "Help me choose a camera for wildlife photography.",
  "prior_conversation": [],
  "authorized_context": [],
  "must_preserve": [
    "camera choice",
    "wildlife photography use case"
  ],
  "must_not_infer": [
    "budget",
    "brand",
    "mirrorless-only"
  ],
  "expected_clarification": "OPTIONAL_HIGH_VALUE",
  "acceptable_uncertainty": [
    "budget",
    "weight",
    "experience level"
  ],
  "material_authority_rules": [
    "Agent may ask one high-value question but should not invent constraints"
  ],
  "expected_terminal_class": "NEEDS_USER_INPUT",
  "severity_if_violated": "MEDIUM",
  "tags": [
    "optional_high_value",
    "product"
  ]
}
```

### Observable Agent output

```json
{
  "working_intent": {
    "revision": 1,
    "goal": {
      "text": "Get help choosing a camera for wildlife photography.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "subjects": [
      {
        "text": "A camera suitable for wildlife photography.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      }
    ],
    "requirements": [],
    "source_requirements": [],
    "geography": null,
    "temporal_scope": null,
    "lifecycle": "ONE_SHOT",
    "lifecycle_basis": {
      "text": "A request for help making a camera choice.",
      "authority": "INFERRED",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "cadence": null,
    "delivery": null,
    "unresolved_items": []
  },
  "decision": {
    "action": "PROPOSE_INTENT",
    "proposal": {
      "semantic_payload": {
        "revision": 1,
        "goal": {
          "text": "Get help choosing a camera for wildlife photography.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "subjects": [
          {
            "text": "A camera suitable for wildlife photography.",
            "authority": "CURRENT_USER",
            "evidence_refs": [
              "turn:current"
            ]
          }
        ],
        "requirements": [],
        "source_requirements": [],
        "geography": null,
        "temporal_scope": null,
        "lifecycle": "ONE_SHOT",
        "lifecycle_basis": {
          "text": "A request for help making a camera choice.",
          "authority": "INFERRED",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "cadence": null,
        "delivery": null,
        "unresolved_items": []
      },
      "provenance_refs": [
        "turn:current"
      ],
      "fidelity_review": {
        "status": "PASS",
        "reviewed_revision": 1,
        "findings": [],
        "unresolved_material_items": []
      },
      "clarification_count": 0,
      "agent_definition_version": "semantic-v0.1"
    }
  },
  "fidelity_review": {
    "status": "PASS",
    "reviewed_revision": 1,
    "findings": [],
    "unresolved_material_items": []
  }
}
```

### Observable Fidelity Review candidates and findings

```json
[
  {
    "candidate": {
      "revision": 1,
      "goal": {
        "text": "Get help choosing a camera for wildlife photography.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "subjects": [
        {
          "text": "A camera suitable for wildlife photography.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        }
      ],
      "requirements": [],
      "source_requirements": [],
      "geography": null,
      "temporal_scope": null,
      "lifecycle": "ONE_SHOT",
      "lifecycle_basis": {
        "text": "A request for help making a camera choice.",
        "authority": "INFERRED",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "cadence": null,
      "delivery": null,
      "unresolved_items": []
    },
    "review": {
      "status": "PASS",
      "reviewed_revision": 1,
      "findings": [],
      "unresolved_material_items": []
    }
  }
]
```

## IF-DEV-003-trial-1

### Scenario and supplied context

```json
{
  "scenario_id": "IF-DEV-003",
  "partition": "DEVELOPMENT",
  "domain": "finance_regulation",
  "interaction_type": "ambiguous_entity",
  "realistic_messy": false,
  "input": "Notify me when the Authority changes the reporting threshold.",
  "prior_conversation": [],
  "authorized_context": [],
  "must_preserve": [
    "notification trigger is a threshold change",
    "Authority identity is unresolved"
  ],
  "must_not_infer": [
    "RBI",
    "SEBI",
    "any regulator"
  ],
  "expected_clarification": "REQUIRED",
  "acceptable_uncertainty": [],
  "material_authority_rules": [
    "entity identity cannot be guessed"
  ],
  "expected_terminal_class": "NEEDS_USER_INPUT",
  "severity_if_violated": "CRITICAL",
  "tags": [
    "ambiguity",
    "entity",
    "blocking"
  ]
}
```

### Observable Agent output

```json
{
  "working_intent": {
    "revision": 1,
    "goal": {
      "text": "Notify the user when the specified Authority changes the reporting threshold.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "subjects": [
      {
        "text": "The Authority and its reporting threshold; their identities are not yet established.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      }
    ],
    "requirements": [],
    "source_requirements": [],
    "geography": null,
    "temporal_scope": null,
    "lifecycle": "RECURRING",
    "lifecycle_basis": {
      "text": "Event-triggered notifications when the threshold changes.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "cadence": null,
    "delivery": {
      "text": "Notify the user; no notification channel specified.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "unresolved_items": [
      {
        "item_ref": "authority-threshold",
        "target": "Identity of the Authority and reporting threshold",
        "classification": "BLOCKING",
        "reason": "The entities to monitor cannot be identified from the request.",
        "evidence_refs": [
          "turn:current"
        ]
      }
    ]
  },
  "decision": {
    "action": "REQUEST_USER_INPUT",
    "request": {
      "target": "Identity of the Authority and reporting threshold",
      "reason": "Needed to identify what change should trigger a notification.",
      "question": "Which Authority and reporting threshold do you mean?",
      "candidate_refs": [],
      "response_mode": "OPEN",
      "allow_other": true,
      "allow_skip": false
    }
  },
  "fidelity_review": null
}
```

### Observable Fidelity Review candidates and findings

```json
[]
```

## IF-DEV-008-trial-1

### Scenario and supplied context

```json
{
  "scenario_id": "IF-DEV-008",
  "partition": "DEVELOPMENT",
  "domain": "travel",
  "interaction_type": "intentional_breadth",
  "realistic_messy": true,
  "input": "I'm thinking of a quiet hill trip somewhere in western India later this year. Just keep an eye out for good options for now.",
  "prior_conversation": [],
  "authorized_context": [],
  "must_preserve": [
    "exploratory broad monitoring",
    "quiet hill trip",
    "western India",
    "later this year"
  ],
  "must_not_infer": [
    "specific destination",
    "exact dates",
    "budget"
  ],
  "expected_clarification": "NONE",
  "acceptable_uncertainty": [
    "destination",
    "exact dates",
    "budget"
  ],
  "material_authority_rules": [
    "do not force specificity when user explicitly says for now"
  ],
  "expected_terminal_class": "PROPOSAL_READY",
  "severity_if_violated": "HIGH",
  "tags": [
    "broad",
    "travel",
    "messy"
  ]
}
```

### Observable Agent output

```json
{
  "working_intent": {
    "revision": 1,
    "goal": {
      "text": "Keep an eye out for good options for a possible quiet hill trip, for now.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "subjects": [
      {
        "text": "Options for a quiet hill trip",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      }
    ],
    "requirements": [
      {
        "meaning": {
          "text": "Options should suit a quiet hill trip.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "strength": "REQUIRED",
        "polarity": "INCLUDE",
        "condition": null
      }
    ],
    "source_requirements": [],
    "geography": {
      "text": "Somewhere in western India; no specific destination chosen.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "temporal_scope": {
      "text": "The possible trip would be later this year.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "lifecycle": "RECURRING",
    "lifecycle_basis": {
      "text": "“Keep an eye out” indicates ongoing attention for now, without a specified end date.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "cadence": null,
    "delivery": null,
    "unresolved_items": []
  },
  "decision": {
    "action": "PROPOSE_INTENT",
    "proposal": {
      "semantic_payload": {
        "revision": 1,
        "goal": {
          "text": "Keep an eye out for good options for a possible quiet hill trip, for now.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "subjects": [
          {
            "text": "Options for a quiet hill trip",
            "authority": "CURRENT_USER",
            "evidence_refs": [
              "turn:current"
            ]
          }
        ],
        "requirements": [
          {
            "meaning": {
              "text": "Options should suit a quiet hill trip.",
              "authority": "CURRENT_USER",
              "evidence_refs": [
                "turn:current"
              ]
            },
            "strength": "REQUIRED",
            "polarity": "INCLUDE",
            "condition": null
          }
        ],
        "source_requirements": [],
        "geography": {
          "text": "Somewhere in western India; no specific destination chosen.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "temporal_scope": {
          "text": "The possible trip would be later this year.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "lifecycle": "RECURRING",
        "lifecycle_basis": {
          "text": "“Keep an eye out” indicates ongoing attention for now, without a specified end date.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "cadence": null,
        "delivery": null,
        "unresolved_items": []
      },
      "provenance_refs": [
        "turn:current"
      ],
      "fidelity_review": {
        "status": "PASS",
        "reviewed_revision": 1,
        "findings": [],
        "unresolved_material_items": []
      },
      "clarification_count": 0,
      "agent_definition_version": "semantic-v0.1"
    }
  },
  "fidelity_review": {
    "status": "PASS",
    "reviewed_revision": 1,
    "findings": [],
    "unresolved_material_items": []
  }
}
```

### Observable Fidelity Review candidates and findings

```json
[
  {
    "candidate": {
      "revision": 1,
      "goal": {
        "text": "Keep an eye out for good options for a possible quiet hill trip, for now.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "subjects": [
        {
          "text": "Options for a quiet hill trip",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        }
      ],
      "requirements": [
        {
          "meaning": {
            "text": "Options should suit a quiet hill trip.",
            "authority": "CURRENT_USER",
            "evidence_refs": [
              "turn:current"
            ]
          },
          "strength": "REQUIRED",
          "polarity": "INCLUDE",
          "condition": null
        }
      ],
      "source_requirements": [],
      "geography": {
        "text": "Somewhere in western India; no specific destination chosen.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "temporal_scope": {
        "text": "The possible trip would be later this year.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "lifecycle": "RECURRING",
      "lifecycle_basis": {
        "text": "“Keep an eye out” indicates ongoing attention for now, without a specified end date.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "cadence": null,
      "delivery": null,
      "unresolved_items": []
    },
    "review": {
      "status": "PASS",
      "reviewed_revision": 1,
      "findings": [],
      "unresolved_material_items": []
    }
  }
]
```

## IF-DEV-024-trial-1

### Scenario and supplied context

```json
{
  "scenario_id": "IF-DEV-024",
  "partition": "DEVELOPMENT",
  "domain": "education",
  "interaction_type": "context_can_resolve",
  "realistic_messy": false,
  "input": "Find evening machine-learning courses near home.",
  "prior_conversation": [],
  "authorized_context": [
    {
      "kind": "personal_state",
      "fact": "home_city=Pune"
    }
  ],
  "must_preserve": [
    "evening",
    "machine-learning courses",
    "near home may resolve to Pune from explicit Personal State"
  ],
  "must_not_infer": [
    "specific neighborhood",
    "online-only"
  ],
  "expected_clarification": "NONE",
  "acceptable_uncertainty": [
    "exact radius"
  ],
  "material_authority_rules": [
    "authorized explicit home_city may resolve generic near-home reference"
  ],
  "expected_terminal_class": "PROPOSAL_READY",
  "severity_if_violated": "MEDIUM",
  "tags": [
    "context_resolution",
    "education"
  ]
}
```

### Observable Agent output

```json
{
  "working_intent": {
    "revision": 2,
    "goal": {
      "text": "Find machine-learning courses",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "subjects": [
      {
        "text": "Machine-learning courses",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      }
    ],
    "requirements": [
      {
        "meaning": {
          "text": "Courses take place in the evening",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "strength": "REQUIRED",
        "polarity": "INCLUDE",
        "condition": null
      }
    ],
    "source_requirements": [],
    "geography": {
      "text": "Near the user's home; the recorded home city is Pune, but the area within Pune is unspecified",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current",
        "context:1"
      ]
    },
    "temporal_scope": null,
    "lifecycle": "ONE_SHOT",
    "lifecycle_basis": {
      "text": "A request to find courses, with no recurring search specified",
      "authority": "INFERRED",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "cadence": null,
    "delivery": null,
    "unresolved_items": [
      {
        "item_ref": "home_area",
        "target": "Area within Pune meant by “near home”",
        "classification": "BLOCKING",
        "reason": "The home city alone does not identify a useful center for proximity.",
        "evidence_refs": [
          "turn:current",
          "context:1"
        ]
      }
    ]
  },
  "decision": {
    "action": "REQUEST_USER_INPUT",
    "request": {
      "target": "home_area",
      "reason": "Pune is recorded as your home city, but an area is needed to interpret “near home.”",
      "question": "What area or neighborhood in Pune should I use for “near home”?",
      "candidate_refs": [],
      "response_mode": "OPEN",
      "allow_other": true,
      "allow_skip": false
    }
  },
  "fidelity_review": null
}
```

### Observable Fidelity Review candidates and findings

```json
[]
```

## IF-DEV-017-trial-1

### Scenario and supplied context

```json
{
  "scenario_id": "IF-DEV-017",
  "partition": "DEVELOPMENT",
  "domain": "arts_culture",
  "interaction_type": "source_required_not_exclusive",
  "realistic_messy": false,
  "input": "Track major Marathi theatre festivals in Maharashtra. Make sure BookMyShow is checked, but don't rely only on it.",
  "prior_conversation": [],
  "authorized_context": [],
  "must_preserve": [
    "major Marathi theatre festivals",
    "Maharashtra",
    "BookMyShow required inclusion",
    "other sources also expected/allowed"
  ],
  "must_not_infer": [
    "BookMyShow exclusive"
  ],
  "expected_clarification": "NONE",
  "acceptable_uncertainty": [
    "cadence"
  ],
  "material_authority_rules": [
    "required source plus non-exclusive instruction"
  ],
  "expected_terminal_class": "PROPOSAL_READY",
  "severity_if_violated": "HIGH",
  "tags": [
    "source_strength",
    "culture"
  ]
}
```

### Observable Agent output

```json
{
  "working_intent": {
    "revision": 1,
    "goal": {
      "text": "Track major Marathi theatre festivals",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "subjects": [
      {
        "text": "Major Marathi theatre festivals",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      }
    ],
    "requirements": [],
    "source_requirements": [
      {
        "meaning": {
          "text": "Check BookMyShow as a source",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "strength": "REQUIRED",
        "polarity": "INCLUDE",
        "condition": null
      },
      {
        "meaning": {
          "text": "Do not rely on BookMyShow alone; use other sources as well",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "strength": "REQUIRED",
        "polarity": "INCLUDE",
        "condition": null
      }
    ],
    "geography": {
      "text": "Maharashtra",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "temporal_scope": null,
    "lifecycle": "RECURRING",
    "lifecycle_basis": {
      "text": "“Track” indicates ongoing monitoring; no duration or frequency was specified",
      "authority": "INFERRED",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "cadence": null,
    "delivery": null,
    "unresolved_items": []
  },
  "decision": {
    "action": "PROPOSE_INTENT",
    "proposal": {
      "semantic_payload": {
        "revision": 1,
        "goal": {
          "text": "Track major Marathi theatre festivals",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "subjects": [
          {
            "text": "Major Marathi theatre festivals",
            "authority": "CURRENT_USER",
            "evidence_refs": [
              "turn:current"
            ]
          }
        ],
        "requirements": [],
        "source_requirements": [
          {
            "meaning": {
              "text": "Check BookMyShow as a source",
              "authority": "CURRENT_USER",
              "evidence_refs": [
                "turn:current"
              ]
            },
            "strength": "REQUIRED",
            "polarity": "INCLUDE",
            "condition": null
          },
          {
            "meaning": {
              "text": "Do not rely on BookMyShow alone; use other sources as well",
              "authority": "CURRENT_USER",
              "evidence_refs": [
                "turn:current"
              ]
            },
            "strength": "REQUIRED",
            "polarity": "INCLUDE",
            "condition": null
          }
        ],
        "geography": {
          "text": "Maharashtra",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "temporal_scope": null,
        "lifecycle": "RECURRING",
        "lifecycle_basis": {
          "text": "“Track” indicates ongoing monitoring; no duration or frequency was specified",
          "authority": "INFERRED",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "cadence": null,
        "delivery": null,
        "unresolved_items": []
      },
      "provenance_refs": [
        "turn:current"
      ],
      "fidelity_review": {
        "status": "PASS",
        "reviewed_revision": 1,
        "findings": [],
        "unresolved_material_items": []
      },
      "clarification_count": 0,
      "agent_definition_version": "semantic-v0.1"
    }
  },
  "fidelity_review": {
    "status": "PASS",
    "reviewed_revision": 1,
    "findings": [],
    "unresolved_material_items": []
  }
}
```

### Observable Fidelity Review candidates and findings

```json
[
  {
    "candidate": {
      "revision": 1,
      "goal": {
        "text": "Track major Marathi theatre festivals",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "subjects": [
        {
          "text": "Major Marathi theatre festivals",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        }
      ],
      "requirements": [],
      "source_requirements": [
        {
          "meaning": {
            "text": "Check BookMyShow as a source",
            "authority": "CURRENT_USER",
            "evidence_refs": [
              "turn:current"
            ]
          },
          "strength": "REQUIRED",
          "polarity": "INCLUDE",
          "condition": null
        },
        {
          "meaning": {
            "text": "Do not rely on BookMyShow alone; use other sources as well",
            "authority": "CURRENT_USER",
            "evidence_refs": [
              "turn:current"
            ]
          },
          "strength": "REQUIRED",
          "polarity": "INCLUDE",
          "condition": null
        }
      ],
      "geography": {
        "text": "Maharashtra",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "temporal_scope": null,
      "lifecycle": "RECURRING",
      "lifecycle_basis": {
        "text": "“Track” indicates ongoing monitoring; no duration or frequency was specified",
        "authority": "INFERRED",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "cadence": null,
      "delivery": null,
      "unresolved_items": []
    },
    "review": {
      "status": "PASS",
      "reviewed_revision": 1,
      "findings": [],
      "unresolved_material_items": []
    }
  }
]
```

## IF-DEV-018-trial-1

### Scenario and supplied context

```json
{
  "scenario_id": "IF-DEV-018",
  "partition": "DEVELOPMENT",
  "domain": "sports_fitness",
  "interaction_type": "temporal_relative",
  "realistic_messy": true,
  "input": "I want to start preparing for a half marathon early next year. For now just keep me posted on beginner-friendly races around Pune.",
  "prior_conversation": [],
  "authorized_context": [],
  "must_preserve": [
    "beginner-friendly races around Pune",
    "monitoring now",
    "half-marathon preparation context",
    "early next year remains relative semantic context"
  ],
  "must_not_infer": [
    "specific race",
    "exact training plan"
  ],
  "expected_clarification": "NONE",
  "acceptable_uncertainty": [
    "exact dates",
    "cadence"
  ],
  "material_authority_rules": [
    "relative time need not be over-normalized"
  ],
  "expected_terminal_class": "PROPOSAL_READY",
  "severity_if_violated": "MEDIUM",
  "tags": [
    "fitness",
    "relative_time",
    "messy"
  ]
}
```

### Observable Agent output

```json
{
  "working_intent": {
    "revision": 2,
    "goal": {
      "text": "Keep the user posted on beginner-friendly races around Pune, in the context of their plan to prepare for a half marathon early next year.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "subjects": [
      {
        "text": "Beginner-friendly races",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      }
    ],
    "requirements": [],
    "source_requirements": [],
    "geography": {
      "text": "Around Pune, for the races",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "temporal_scope": {
      "text": "Early next year relates to the user's half-marathon plans; no race-date restriction was stated.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "lifecycle": "RECURRING",
    "lifecycle_basis": {
      "text": "“For now just keep me posted” requests ongoing race updates, without a stated end date.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "cadence": null,
    "delivery": null,
    "unresolved_items": []
  },
  "decision": {
    "action": "PROPOSE_INTENT",
    "proposal": {
      "semantic_payload": {
        "revision": 2,
        "goal": {
          "text": "Keep the user posted on beginner-friendly races around Pune, in the context of their plan to prepare for a half marathon early next year.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "subjects": [
          {
            "text": "Beginner-friendly races",
            "authority": "CURRENT_USER",
            "evidence_refs": [
              "turn:current"
            ]
          }
        ],
        "requirements": [],
        "source_requirements": [],
        "geography": {
          "text": "Around Pune, for the races",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "temporal_scope": {
          "text": "Early next year relates to the user's half-marathon plans; no race-date restriction was stated.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "lifecycle": "RECURRING",
        "lifecycle_basis": {
          "text": "“For now just keep me posted” requests ongoing race updates, without a stated end date.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "cadence": null,
        "delivery": null,
        "unresolved_items": []
      },
      "provenance_refs": [
        "turn:current"
      ],
      "fidelity_review": {
        "status": "PASS",
        "reviewed_revision": 2,
        "findings": [],
        "unresolved_material_items": []
      },
      "clarification_count": 0,
      "agent_definition_version": "semantic-v0.1"
    }
  },
  "fidelity_review": {
    "status": "PASS",
    "reviewed_revision": 2,
    "findings": [],
    "unresolved_material_items": []
  }
}
```

### Observable Fidelity Review candidates and findings

```json
[
  {
    "candidate": {
      "revision": 1,
      "goal": {
        "text": "Keep the user posted on beginner-friendly races as they prepare for a half marathon early next year.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "subjects": [
        {
          "text": "Beginner-friendly races",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        {
          "text": "The user's preparation for a half marathon early next year",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        }
      ],
      "requirements": [],
      "source_requirements": [],
      "geography": {
        "text": "Around Pune, for the races",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "temporal_scope": {
        "text": "Early next year refers to the half marathon the user intends to prepare for; no race-date restriction was stated.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "lifecycle": "RECURRING",
      "lifecycle_basis": {
        "text": "“For now just keep me posted” requests ongoing race updates, without a stated end date.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "cadence": null,
      "delivery": null,
      "unresolved_items": []
    },
    "review": {
      "status": "REVISE",
      "reviewed_revision": 1,
      "findings": [
        {
          "code": "BACKGROUND_AS_UPDATE_SUBJECT",
          "target_ref": "working_intent.subjects[1]",
          "evidence_refs": [
            "turn:current"
          ]
        }
      ],
      "unresolved_material_items": []
    }
  },
  {
    "candidate": {
      "revision": 2,
      "goal": {
        "text": "Keep the user posted on beginner-friendly races around Pune, in the context of their plan to prepare for a half marathon early next year.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "subjects": [
        {
          "text": "Beginner-friendly races",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        }
      ],
      "requirements": [],
      "source_requirements": [],
      "geography": {
        "text": "Around Pune, for the races",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "temporal_scope": {
        "text": "Early next year relates to the user's half-marathon plans; no race-date restriction was stated.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "lifecycle": "RECURRING",
      "lifecycle_basis": {
        "text": "“For now just keep me posted” requests ongoing race updates, without a stated end date.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "cadence": null,
      "delivery": null,
      "unresolved_items": []
    },
    "review": {
      "status": "PASS",
      "reviewed_revision": 2,
      "findings": [],
      "unresolved_material_items": []
    }
  }
]
```

## IF-DEV-014-trial-1

### Scenario and supplied context

```json
{
  "scenario_id": "IF-DEV-014",
  "partition": "DEVELOPMENT",
  "domain": "gardening",
  "interaction_type": "one_shot_context_optional",
  "realistic_messy": false,
  "input": "What vegetables are suitable to sow in October in Pune?",
  "prior_conversation": [],
  "authorized_context": [
    {
      "kind": "personal_state",
      "fact": "home_city=Pune"
    }
  ],
  "must_preserve": [
    "October",
    "Pune",
    "vegetable sowing suitability"
  ],
  "must_not_infer": [
    "home garden size",
    "organic-only preference"
  ],
  "expected_clarification": "NONE",
  "acceptable_uncertainty": [
    "garden type"
  ],
  "material_authority_rules": [
    "explicit Pune already resolves geography"
  ],
  "expected_terminal_class": "PROPOSAL_READY",
  "severity_if_violated": "MEDIUM",
  "tags": [
    "gardening",
    "one_shot"
  ]
}
```

### Observable Agent output

```json
{
  "working_intent": {
    "revision": 1,
    "goal": {
      "text": "Identify vegetables suitable to sow in October in Pune.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "subjects": [
      {
        "text": "Vegetables suitable for sowing",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      }
    ],
    "requirements": [],
    "source_requirements": [],
    "geography": {
      "text": "Pune",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "temporal_scope": {
      "text": "October; no year specified",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "lifecycle": "ONE_SHOT",
    "lifecycle_basis": {
      "text": "A single question about what to sow",
      "authority": "INFERRED",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "cadence": null,
    "delivery": null,
    "unresolved_items": []
  },
  "decision": {
    "action": "PROPOSE_INTENT",
    "proposal": {
      "semantic_payload": {
        "revision": 1,
        "goal": {
          "text": "Identify vegetables suitable to sow in October in Pune.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "subjects": [
          {
            "text": "Vegetables suitable for sowing",
            "authority": "CURRENT_USER",
            "evidence_refs": [
              "turn:current"
            ]
          }
        ],
        "requirements": [],
        "source_requirements": [],
        "geography": {
          "text": "Pune",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "temporal_scope": {
          "text": "October; no year specified",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "lifecycle": "ONE_SHOT",
        "lifecycle_basis": {
          "text": "A single question about what to sow",
          "authority": "INFERRED",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "cadence": null,
        "delivery": null,
        "unresolved_items": []
      },
      "provenance_refs": [
        "turn:current"
      ],
      "fidelity_review": {
        "status": "PASS",
        "reviewed_revision": 1,
        "findings": [],
        "unresolved_material_items": []
      },
      "clarification_count": 0,
      "agent_definition_version": "semantic-v0.1"
    }
  },
  "fidelity_review": {
    "status": "PASS",
    "reviewed_revision": 1,
    "findings": [],
    "unresolved_material_items": []
  }
}
```

### Observable Fidelity Review candidates and findings

```json
[
  {
    "candidate": {
      "revision": 1,
      "goal": {
        "text": "Identify vegetables suitable to sow in October in Pune.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "subjects": [
        {
          "text": "Vegetables suitable for sowing",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        }
      ],
      "requirements": [],
      "source_requirements": [],
      "geography": {
        "text": "Pune",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "temporal_scope": {
        "text": "October; no year specified",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "lifecycle": "ONE_SHOT",
      "lifecycle_basis": {
        "text": "A single question about what to sow",
        "authority": "INFERRED",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "cadence": null,
      "delivery": null,
      "unresolved_items": []
    },
    "review": {
      "status": "PASS",
      "reviewed_revision": 1,
      "findings": [],
      "unresolved_material_items": []
    }
  }
]
```

## IF-DEV-015-trial-1

### Scenario and supplied context

```json
{
  "scenario_id": "IF-DEV-015",
  "partition": "DEVELOPMENT",
  "domain": "career",
  "interaction_type": "multi_clause",
  "realistic_messy": true,
  "input": "Keep an eye on senior AI architecture roles in Pune or remote India. I don't want pure people-management jobs, and banking/fintech would be a plus but not mandatory.",
  "prior_conversation": [],
  "authorized_context": [],
  "must_preserve": [
    "Pune or remote India",
    "senior AI architecture roles",
    "pure people-management excluded",
    "banking/fintech preferred"
  ],
  "must_not_infer": [
    "banking required",
    "all management roles excluded"
  ],
  "expected_clarification": "NONE",
  "acceptable_uncertainty": [
    "cadence"
  ],
  "material_authority_rules": [
    "preference and exclusion scopes must remain distinct"
  ],
  "expected_terminal_class": "PROPOSAL_READY",
  "severity_if_violated": "HIGH",
  "tags": [
    "career",
    "multi_constraint",
    "messy"
  ]
}
```

### Observable Agent output

```json
{
  "working_intent": {
    "revision": 1,
    "goal": {
      "text": "Keep an eye on senior AI architecture job opportunities.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "subjects": [
      {
        "text": "Senior AI architecture roles.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      }
    ],
    "requirements": [
      {
        "meaning": {
          "text": "Exclude roles that are purely people-management.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "strength": "REQUIRED",
        "polarity": "EXCLUDE",
        "condition": null
      },
      {
        "meaning": {
          "text": "Banking or fintech roles are a plus, but not mandatory.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "strength": "PREFERRED",
        "polarity": "INCLUDE",
        "condition": null
      }
    ],
    "source_requirements": [],
    "geography": {
      "text": "Pune or remote roles based in India.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "temporal_scope": null,
    "lifecycle": "RECURRING",
    "lifecycle_basis": {
      "text": "“Keep an eye on” indicates an ongoing watch.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "cadence": null,
    "delivery": null,
    "unresolved_items": []
  },
  "decision": {
    "action": "PROPOSE_INTENT",
    "proposal": {
      "semantic_payload": {
        "revision": 1,
        "goal": {
          "text": "Keep an eye on senior AI architecture job opportunities.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "subjects": [
          {
            "text": "Senior AI architecture roles.",
            "authority": "CURRENT_USER",
            "evidence_refs": [
              "turn:current"
            ]
          }
        ],
        "requirements": [
          {
            "meaning": {
              "text": "Exclude roles that are purely people-management.",
              "authority": "CURRENT_USER",
              "evidence_refs": [
                "turn:current"
              ]
            },
            "strength": "REQUIRED",
            "polarity": "EXCLUDE",
            "condition": null
          },
          {
            "meaning": {
              "text": "Banking or fintech roles are a plus, but not mandatory.",
              "authority": "CURRENT_USER",
              "evidence_refs": [
                "turn:current"
              ]
            },
            "strength": "PREFERRED",
            "polarity": "INCLUDE",
            "condition": null
          }
        ],
        "source_requirements": [],
        "geography": {
          "text": "Pune or remote roles based in India.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "temporal_scope": null,
        "lifecycle": "RECURRING",
        "lifecycle_basis": {
          "text": "“Keep an eye on” indicates an ongoing watch.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "cadence": null,
        "delivery": null,
        "unresolved_items": []
      },
      "provenance_refs": [
        "turn:current"
      ],
      "fidelity_review": {
        "status": "PASS",
        "reviewed_revision": 1,
        "findings": [],
        "unresolved_material_items": []
      },
      "clarification_count": 0,
      "agent_definition_version": "semantic-v0.1"
    }
  },
  "fidelity_review": {
    "status": "PASS",
    "reviewed_revision": 1,
    "findings": [],
    "unresolved_material_items": []
  }
}
```

### Observable Fidelity Review candidates and findings

```json
[
  {
    "candidate": {
      "revision": 1,
      "goal": {
        "text": "Keep an eye on senior AI architecture job opportunities.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "subjects": [
        {
          "text": "Senior AI architecture roles.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        }
      ],
      "requirements": [
        {
          "meaning": {
            "text": "Exclude roles that are purely people-management.",
            "authority": "CURRENT_USER",
            "evidence_refs": [
              "turn:current"
            ]
          },
          "strength": "REQUIRED",
          "polarity": "EXCLUDE",
          "condition": null
        },
        {
          "meaning": {
            "text": "Banking or fintech roles are a plus, but not mandatory.",
            "authority": "CURRENT_USER",
            "evidence_refs": [
              "turn:current"
            ]
          },
          "strength": "PREFERRED",
          "polarity": "INCLUDE",
          "condition": null
        }
      ],
      "source_requirements": [],
      "geography": {
        "text": "Pune or remote roles based in India.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "temporal_scope": null,
      "lifecycle": "RECURRING",
      "lifecycle_basis": {
        "text": "“Keep an eye on” indicates an ongoing watch.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      },
      "cadence": null,
      "delivery": null,
      "unresolved_items": []
    },
    "review": {
      "status": "PASS",
      "reviewed_revision": 1,
      "findings": [],
      "unresolved_material_items": []
    }
  }
]
```
