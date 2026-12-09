# STEM Reasoning Dataset

A curated, programmatically verified 300-example JSONL dataset of quantitative scientific and engineering problem-solving traces across **Physics**, **Applied Mathematics**, **Chemistry & Materials Science**, and **Computational Science**.

## Overview

Each record pairs a self-contained scientific problem (`instruction` and `input`) with explicit modeling assumptions (`given_and_assumptions`), a numbered derivation (`step_by_step`), a concise unit-annotated result (`final_answer`), and an independent verification (`sanity_check`).

- **Total records (`data/train.jsonl`)**: 300 unique problems (300 unique IDs, 300 unique instructions)
- **Sample subset (`data/sample.jsonl`)**: First 10 records from `data/train.jsonl`
- **Domains**: 4 domains × 75 records each
- **Difficulties**: 3 difficulty tiers × 100 records each (25 per domain × difficulty cell)
- **License**: MIT (`LICENSE`)

## Precision & Scientific Standards

- **Explicit Units & Constants**: Physical quantities carry SI or standard domain units throughout intermediate substitutions and final answers. Standard CODATA/IUPAC constants (`g = 9.81 m/s^2`, `R = 8.31446 J/(mol·K)`, `F = 96,485.3 C/mol`, `h = 6.62607e-34 J·s`, `c = 2.99792e8 m/s`, etc.) are explicitly declared when used.
- **Clear Modeling Assumptions**: Idealizations (e.g., inviscid steady flow, small-angle linearization, unit activity coefficients, IEEE-754 rounding conventions, zero damping) are stated upfront in `given_and_assumptions`.
- **Programmatically Verified Numerics**: All intermediate and final values were computed directly in Python (`math`, `fractions`, `struct`), and independently cross-checked in `sanity_check` via dimensional analysis, conservation laws, limiting cases, back-substitution, or high-resolution numerical checks.

## Schema (9-Field JSONL)

Every line in `data/train.jsonl` and `data/sample.jsonl` is a UTF-8 JSON object containing exactly 9 non-empty string fields:

| Field | Type | Description |
| :--- | :--- | :--- |
| `id` | `string` | Unique identifier formatted as `stem-<domain_tag>-<diff_tag>-<nnn>` (e.g., `stem-phys-f-001`). |
| `domain` | `string` | One of `physics`, `applied_math`, `chemistry_materials`, `computational_science`. |
| `difficulty` | `string` | One of `foundational`, `intermediate`, `challenging`. |
| `instruction` | `string` | Self-contained problem statement specifying the target quantities and units. |
| `input` | `string` | Structured summary of given parameters, constants, equations, or boundary conditions. |
| `given_and_assumptions` | `string` | Physical/mathematical constants used and explicit modeling assumptions or regime constraints. |
| `step_by_step` | `string` | Numbered derivation showing governing laws, unit conversions, substitutions, and intermediate values. |
| `final_answer` | `string` | Concise final result(s) with explicit units or exact closed-form expressions. |
| `sanity_check` | `string` | Independent check (dimensional consistency, conservation law, limiting behavior, or residual verification). |

## Dataset Statistics

Verified via `python scripts/validate_dataset.py` on `data/train.jsonl`:

### Domain × Difficulty Distribution

| Domain | `foundational` | `intermediate` | `challenging` | Total |
| :--- | ---: | ---: | ---: | ---: |
| `physics` | 25 | 25 | 25 | **75** |
| `applied_math` | 25 | 25 | 25 | **75** |
| `chemistry_materials` | 25 | 25 | 25 | **75** |
| `computational_science` | 25 | 25 | 25 | **75** |
| **Total** | **100** | **100** | **100** | **300** |

### Character Length Statistics

| Field | Min | Avg | Max |
| :--- | ---: | ---: | ---: |
| `id` | 15 | 15.0 | 15 |
| `domain` | 7 | 14.8 | 21 |
| `difficulty` | 11 | 11.7 | 12 |
| `instruction` | 103 | 239.7 | 439 |
| `input` | 20 | 66.0 | 131 |
| `given_and_assumptions` | 30 | 87.8 | 171 |
| `step_by_step` | 138 | 355.4 | 677 |
| `final_answer` | 8 | 52.5 | 138 |
| `sanity_check` | 73 | 143.2 | 294 |
| `raw_json_line` | 819 | 1152.1 | 1621 |

## Repository Structure

```text
stem-reasoning-dataset/
├── data/
│   ├── train.jsonl          # Full 300-record dataset
│   └── sample.jsonl         # First 10 records for quick inspection
├── scripts/
│   └── validate_dataset.py  # Schema, uniqueness, length, and anomaly validator
├── LICENSE                  # MIT License
└── README.md                # Dataset card
```

## Quickstart: Loading in Python

```python
import json
from pathlib import Path

records = [
    json.loads(line)
    for line in Path("data/train.jsonl").read_text(encoding="utf-8").splitlines()
    if line.strip()
]

print(f"Loaded {len(records)} records")
print(records[0]["id"], records[0]["domain"], records[0]["difficulty"])
print(records[0]["final_answer"])
```

## Validation

Run the validator script from the repository root (or pass a custom JSONL path):

```bash
python scripts/validate_dataset.py
python scripts/validate_dataset.py data/sample.jsonl
```

The validator checks JSON syntax per line, verifies all 9 required keys are present and non-empty strings, rejects duplicate `id` or `instruction` entries, reports domain/difficulty distributions and field length statistics, and flags potential short-field or placeholder anomalies.

## Limitations & Verification Notes

- **Scope**: Problems focus on deterministic analytical, closed-form, and single-step/few-step numerical derivations rather than multi-page open-ended proofs or stochastic simulation runs.
- **Model Idealizations**: Solutions reflect standard idealized textbook/engineering regimes stated in `given_and_assumptions` (e.g., ideal gases, constant material properties, lumped elements, or unpivoted small matrices) and should not be applied outside those validity limits without modification.
- **Rounding**: Intermediate values are typically shown to 3–6 significant figures while final answers are computed from full double-precision intermediates, which can cause 1-ULP differences if re-evaluated strictly from rounded intermediate text.
