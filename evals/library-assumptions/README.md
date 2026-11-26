# Assumption Watch real-model check

**Paid.** `live_check.py` makes real model calls through a running local demo: one
per document for finding statements, and one per comparison. Run it only with the
owner's approval and a cost cap. The provider key stays inside the demo.

It signs in as its own Academic Demo user (`answer-check@example.test`, simulated
email), never the owner's account, and uploads the three made-up documents in
`cases.py`.

1. **Finding statements** runs through the demo API. It is graded against the
   statements each document should and should not yield, and checks whether any
   suggested search words contain the made-up private names.
2. **Comparing** needs published briefs, and real briefs need paid research. So
   `compare_in_demo.py` runs inside the runtime container on made-up brief findings.
   It uses the demo's own funded model stack: the operator-selected provider, the
   local acceptance ledger and its dispatch lock, the Library answer limit and the
   monthly watch limit, all through the unchanged `AssumptionWatch._check`. Verdicts
   are kept in memory, so no check row is stored for a brief that does not exist.
   Admissions and their settled cost are recorded as usual.

Before each call the check stops if the worst case could take recorded spend past
`--max-usd`, and it stops on any uncertain charge. Spend is read from this run's
Library admissions (`asx_`, `asc_`).

```bash
python3.11 evals/library-assumptions/live_check.py --prepare-only          # free: sign in, upload, index
python3.11 evals/library-assumptions/live_check.py --confirm-spend --max-usd 1
```

Results go to `results/`, which is git-ignored.

## 25 November 2026: 3 documents, 8 comparisons, $0.0267 (extractor v0.1, check v0.1)

Recorded spend: $0.0267 of the $1 cap. That is $0.0100 for 3 extractions and $0.0167
for 8 comparisons, about $0.002 each. No charge was left unsettled or uncertain.

| Part | Result |
|---|---|
| Outside-world statements found | 6 of 6 expected (tariff, e-bike demand, battery price; ECB rate, lithium price, Right to Repair), plus a second, correctly separate lithium forecast |
| Internal decisions wrongly found | 0 (meetings, hiring, code name, list prices, discount approval) |
| Policy with no outside-world statements | Correctly "none found" |
| Search words containing private names | 0 of 14 suggestions; the model wrote general topics, so the screen had nothing to flag |
| Comparisons correct | 7 of 8 |

Comparisons:

| Case | Expected | Got |
|---|---|---|
| Tariff raised to 25% | changes / contradicts | changes |
| Tariff kept at 10% | supports | supports |
| Unrelated cycling news | unrelated | unrelated |
| ECB cut to 1.5% | changes / contradicts | changes |
| ECB held at 2% | supports | supports (and notes it does not prove "until mid-2027") |
| Fed and Bank of England only | unrelated | unrelated |
| Lithium jumped to 14,500 | changes / contradicts | changes |
| E-bike sales grew 6% last year vs "demand will grow 6% a year until 2029" | supports | **unrelated**: "reports sales growth last year, but does not address the forecast" |

The one miss is cautious, not wrong in a harmful way: the instructions say to choose
"unrelated" when unsure, and past sales are not the same as a forecast. Whether
evidence that matches a forecast's trend should count as "supports" is a product
choice, so the check instructions are left unchanged.

Limits: one run, made-up and fairly clear-cut texts, English only, no real briefs, no
long documents (the 80-passage cut-off was not exercised). The scripted-model tests
still cover the control paths.
