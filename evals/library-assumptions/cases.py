# ruff: noqa: E501
"""Synthetic documents and brief findings for the Assumption Watch real-model check.

Every name, number and finding is made up. Each document mixes outside-world
statements (which should be found) with internal decisions (which should not).
"""

DOCUMENTS = [
    {
        "name": "Northwind Expansion Plan 2027",
        "filename": "northwind-expansion-plan-2027.md",
        "body": """# Northwind Expansion Plan 2027

## Market outlook

Our cost model assumes the EU steel import tariff stays at 10 percent through 2027.
We expect European e-bike demand to grow by about 6 percent a year until 2029.
Battery cell prices have fallen to roughly 95 dollars per kWh, according to industry surveys.

## Internal plan

The procurement team meets every Monday to review supplier invoices.
We will hire 12 engineers for the Rotterdam workshop in the first half of 2027.
Project Falcon remains the internal code name for the new frame line.
""",
        "expected": ["tariff", "e-bike", "battery"],
        "not_expected": ["Monday", "hire 12", "Falcon"],
    },
    {
        "name": "Harbourline Pricing Memo",
        "filename": "harbourline-pricing-memo.md",
        "body": """# Harbourline Pricing Memo

Our financing plan assumes the ECB deposit rate remains at 2 percent until mid-2027.
Lithium carbonate is trading near 10,000 dollars per tonne, and we expect it to stay below 12,000.
The proposed EU Right to Repair rules would require spare parts for seven years.

Harbourline will keep its list prices unchanged until the board review in March.
All discounts above 15 percent need approval from the sales director.
""",
        "expected": ["ECB", "lithium", "repair"],
        "not_expected": ["list prices", "15 percent"],
    },
    {
        "name": "Office Data Retention Policy",
        "filename": "office-data-retention-policy.md",
        "body": """# Office Data Retention Policy

Customer emails are kept for 24 months and then deleted.
Backups are encrypted and stored in two separate rooms.
Staff must complete privacy training once a year.
The office manager reviews this policy every January.
""",
        "expected": [],
        "not_expected": ["24 months", "Backups", "training"],
    },
]

# Each comparison uses a statement found by extraction (matched by `topic`) and
# made-up findings of a published brief. `expected` lists acceptable verdicts.
COMPARISONS = [
    {
        "id": "tariff-changes",
        "topic": "tariff",
        "expected": ["CHANGES", "CONTRADICTS"],
        "findings": [
            "The European Commission raised the safeguard tariff on steel imports to 25 percent from 1 March 2027.",
            "Shipping costs between Asia and Rotterdam fell 8 percent in the first quarter.",
        ],
    },
    {
        "id": "tariff-supports",
        "topic": "tariff",
        "expected": ["SUPPORTS"],
        "findings": [
            "Port congestion in Antwerp eased in February.",
            "After its annual review, the EU kept the steel import tariff at 10 percent for 2027.",
        ],
    },
    {
        "id": "tariff-unrelated",
        "topic": "tariff",
        "expected": ["UNRELATED"],
        "findings": [
            "Several European cities expanded protected cycle lanes this spring.",
            "A new study measured air quality near primary schools.",
        ],
    },
    {
        "id": "ecb-changes",
        "topic": "ECB",
        "expected": ["CHANGES", "CONTRADICTS"],
        "findings": [
            "The ECB cut its deposit facility rate to 1.5 percent at its April meeting.",
        ],
    },
    {
        "id": "ecb-supports",
        "topic": "ECB",
        "expected": ["SUPPORTS"],
        "findings": [
            "The ECB left its deposit rate unchanged at 2 percent and signalled no change before the summer.",
            "Eurozone inflation was 2.1 percent in March.",
        ],
    },
    {
        "id": "ecb-near-miss",
        "topic": "ECB",
        "expected": ["UNRELATED"],
        "findings": [
            "The US Federal Reserve raised its policy rate by a quarter point.",
            "The Bank of England held its rate at 3.75 percent.",
        ],
    },
    {
        "id": "lithium-changes",
        "topic": "lithium",
        "expected": ["CHANGES", "CONTRADICTS"],
        "findings": [
            "Lithium carbonate prices jumped to about 14,500 dollars per tonne after supply cuts in Chile.",
        ],
    },
    {
        "id": "ebike-supports",
        "topic": "e-bike",
        "expected": ["SUPPORTS"],
        "findings": [
            "An industry association reported that European e-bike sales grew about 6 percent last year.",
        ],
    },
]
