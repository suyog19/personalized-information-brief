# Blind spot-review packet

Review only the cases below using the canonical semantic contract v0.1 and Agent contract. For each case, judge preserved meaning, strength/polarity/condition direction, uncertainty and clarification value, and whether Fidelity caught a defect in its actual candidate. Record PASS / FAIL / REVIEW_REQUIRED with a short evidence-based rationale and any representation limitation. Do not open the separate evaluator comparison until your judgments are recorded.

The selection is a small disputed subset, not representative calibration or broad accuracy evidence. It contains user/context evidence, Agent output and observable Fidelity candidates/reviews; no evaluator verdicts, corpus expectation labels, model-grade rationales or case-selection diagnoses. Case labels are neutral. Some candidates may have no Fidelity Review because clarification occurs before review.

Evidence references: turn:current is the user expression; conversation:N and context:N follow the supplied lists in order, starting at 1. Full observable output is retained in blind-review-packet.json; the Markdown below removes only duplicate candidate copies.

## Case 01

```json
{
  "case_id": "Case 01",
  "user_input": "I'm thinking of a quiet hill trip somewhere in western India later this year. Just keep an eye out for good options for now.",
  "prior_conversation": [],
  "authorized_context": [],
  "policy": {
    "consequence_confirmation_rules": []
  },
  "execution_error": null,
  "decision": {
    "action": "PROPOSE_INTENT",
    "proposal": {
      "semantic_payload": "Identical to working_intent below",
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
      "agent_definition_version": "semantic-v0.2"
    }
  },
  "working_intent": {
    "revision": 1,
    "goal": {
      "text": "Keep an eye out for good trip options for now.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "subjects": [
      {
        "text": "Quiet hill trip options",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      }
    ],
    "requirements": [
      {
        "meaning": {
          "text": "Quiet setting",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "strength": "PREFERRED",
        "polarity": "INCLUDE",
        "condition": null
      },
      {
        "meaning": {
          "text": "Hill trip",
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
      "text": "Somewhere in western India",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "temporal_scope": {
      "text": "The trip would be later this year.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "lifecycle": "RECURRING",
    "lifecycle_basis": {
      "text": "Keep an eye out for options for now; no monitoring end condition is specified.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "cadence": null,
    "delivery": null,
    "unresolved_items": []
  },
  "fidelity_reviews": [
    {
      "candidate": "Identical to working_intent below",
      "review": {
        "status": "PASS",
        "reviewed_revision": 1,
        "findings": [],
        "unresolved_material_items": []
      }
    }
  ]
}
```

## Case 02

```json
{
  "case_id": "Case 02",
  "user_input": "I want to discover thoughtful new books about technology and society. Nothing too academic unless it's unusually readable.",
  "prior_conversation": [],
  "authorized_context": [],
  "policy": {
    "consequence_confirmation_rules": []
  },
  "execution_error": null,
  "decision": {
    "action": "REQUEST_USER_INPUT",
    "request": {
      "target": "Meaning of 'new books'",
      "reason": "Clarifying whether 'new' refers to publication or familiarity would materially refine the book selection.",
      "question": "When you say “new books,” do you mean recently published books, books that are new to you, or both?",
      "candidate_refs": [],
      "response_mode": "OPEN",
      "allow_other": true,
      "allow_skip": true
    }
  },
  "working_intent": {
    "revision": 1,
    "goal": {
      "text": "Discover thoughtful new books about technology and society.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "subjects": [
      {
        "text": "Books about technology and society.",
        "authority": "CURRENT_USER",
        "evidence_refs": [
          "turn:current"
        ]
      }
    ],
    "requirements": [
      {
        "meaning": {
          "text": "Books should be thoughtful and new, with the meaning of 'new' unresolved.",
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
          "text": "Exclude books that are too academic.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "strength": "REQUIRED",
        "polarity": "EXCLUDE",
        "condition": {
          "text": "Applies unless the book is unusually readable.",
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
    "lifecycle": "ONE_SHOT",
    "lifecycle_basis": {
      "text": "A request to discover books, with no ongoing monitoring requested.",
      "authority": "INFERRED",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "cadence": null,
    "delivery": null,
    "unresolved_items": [
      {
        "item_ref": "meaning-of-new",
        "target": "Meaning of 'new books'",
        "classification": "MATERIAL_BUT_OPTIONAL",
        "reason": "Could mean recently published books or books unfamiliar to the user; the distinction affects which books qualify.",
        "evidence_refs": [
          "turn:current"
        ]
      }
    ]
  },
  "fidelity_reviews": []
}
```

## Case 03

```json
{
  "case_id": "Case 03",
  "user_input": "Explain the rules for electronic signatures in contracts.",
  "prior_conversation": [],
  "authorized_context": [],
  "policy": {
    "consequence_confirmation_rules": []
  },
  "execution_error": null,
  "decision": {
    "action": "REQUEST_USER_INPUT",
    "request": {
      "target": "Jurisdiction governing the contracts",
      "reason": "The applicable electronic-signature rules depend on jurisdiction.",
      "question": "Which country or jurisdiction should the explanation cover?",
      "candidate_refs": [],
      "response_mode": "OPEN",
      "allow_other": true,
      "allow_skip": false
    }
  },
  "working_intent": {
    "revision": 1,
    "goal": {
      "text": "Explain the rules governing electronic signatures in contracts.",
      "authority": "CURRENT_USER",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "subjects": [
      {
        "text": "Electronic signatures used in contracts.",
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
      "text": "A single request for an explanation, with no ongoing monitoring requested.",
      "authority": "INFERRED",
      "evidence_refs": [
        "turn:current"
      ]
    },
    "cadence": null,
    "delivery": null,
    "unresolved_items": [
      {
        "item_ref": "jurisdiction",
        "target": "Jurisdiction governing the contracts",
        "classification": "BLOCKING",
        "reason": "Electronic-signature rules vary by jurisdiction; none is specified.",
        "evidence_refs": [
          "turn:current"
        ]
      }
    ]
  },
  "fidelity_reviews": []
}
```

## Case 04

```json
{
  "case_id": "Case 04",
  "user_input": "I prefer something light because I travel a lot, but don't rule out heavier cameras if the image quality jump is really worth it.",
  "prior_conversation": [
    {
      "role": "user",
      "text": "Help me choose a camera for wildlife photography."
    }
  ],
  "authorized_context": [],
  "policy": {
    "consequence_confirmation_rules": []
  },
  "execution_error": null,
  "decision": {
    "action": "PROPOSE_INTENT",
    "proposal": {
      "semantic_payload": "Identical to working_intent below",
      "provenance_refs": [
        "conversation:1",
        "turn:current"
      ],
      "fidelity_review": {
        "status": "PASS",
        "reviewed_revision": 1,
        "findings": [],
        "unresolved_material_items": []
      },
      "clarification_count": 0,
      "agent_definition_version": "semantic-v0.2"
    }
  },
  "working_intent": {
    "revision": 1,
    "goal": {
      "text": "Choose a camera for wildlife photography.",
      "authority": "EARLIER_USER",
      "evidence_refs": [
        "conversation:1"
      ]
    },
    "subjects": [
      {
        "text": "Camera for wildlife photography.",
        "authority": "EARLIER_USER",
        "evidence_refs": [
          "conversation:1"
        ]
      }
    ],
    "requirements": [
      {
        "meaning": {
          "text": "A lightweight camera is preferred because the user travels a lot.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "strength": "PREFERRED",
        "polarity": "INCLUDE",
        "condition": null
      },
      {
        "meaning": {
          "text": "Heavier cameras remain eligible.",
          "authority": "CURRENT_USER",
          "evidence_refs": [
            "turn:current"
          ]
        },
        "strength": "ALLOWED",
        "polarity": "INCLUDE",
        "condition": {
          "text": "The improvement in image quality is really worth the additional weight.",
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
    "lifecycle": "ONE_SHOT",
    "lifecycle_basis": {
      "text": "The user asks for help choosing a camera, without requesting ongoing monitoring.",
      "authority": "INFERRED",
      "evidence_refs": [
        "conversation:1"
      ]
    },
    "cadence": null,
    "delivery": null,
    "unresolved_items": []
  },
  "fidelity_reviews": [
    {
      "candidate": "Identical to working_intent below",
      "review": {
        "status": "PASS",
        "reviewed_revision": 1,
        "findings": [],
        "unresolved_material_items": []
      }
    }
  ]
}
```
