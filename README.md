# A/B Test Analysis: Does a Later Gate Keep Mobile Players?

**Moving the first gate from level 30 to level 40 cut day-7 retention by 0.82 pp (19.02% → 18.20%, p = 0.0016), so the gate stays at level 30.**
Analysis of a randomised experiment on 90,189 players of the mobile puzzle game Cookie Cats, using SQL checks, a two-proportion z-test, bootstrap, Bayesian analysis and power analysis.

**Stack:** PostgreSQL (data checks and metrics) · Python (pandas, SciPy, statsmodels) · matplotlib · Jupyter

![Retention by group](results/retention_by_group.png)

## The experiment
| | |
| --- | --- |
| Control (`gate_30`) | First gate at level 30: 44,700 players |
| Treatment (`gate_40`) | First gate at level 40: 45,489 players |
| Primary metric | Day-7 retention (played again 7 days after install) |
| Secondary metric | Day-1 retention |
| Guardrail metric | Game rounds played in the first 14 days |
| Test plan | Written before the analysis: [`docs/experiment_plan.md`](docs/experiment_plan.md) |

## Results
| Check | gate_30 | gate_40 | Difference (95% CI) | p-value |
| --- | ---: | ---: | --- | ---: |
| **Day-7 retention (primary)** | 19.02% | 18.20% | **−0.82 pp** (−1.33 to −0.31); −4.3% relative | **0.0016** (Holm 0.0031) |
| Day-1 retention | 44.82% | 44.23% | −0.59 pp (−1.24 to +0.06); −1.3% relative | 0.074 (not significant) |
| Game rounds, mean capped at 99.9th pct (guardrail) | 51.0 | 50.9 | −0.10 (−1.34 to +1.14) | 0.050 (Mann–Whitney) |

| Robustness check | Result |
| --- | --- |
| Bootstrap, 10,000 resamples (day-7) | 95% CI −1.34 to −0.31 pp; gate_40 worse in 99.9% of resamples |
| Bayesian, flat Beta prior (day-7) | 99.9% probability gate_30 retains better; expected loss of shipping gate_40 = 0.82 pp |
| Power (80%, alpha 0.05) | Test could detect a day-7 change of 0.73 pp or more; observed effect (0.82 pp) is above this |
| Sample ratio (designed 50/50) | 49.56% / 50.44%, chi-square 6.90, **p = 0.0086: mismatch flagged** |

![Bootstrap distribution of the difference](results/bootstrap_difference.png)

## Decision
**Keep the gate at level 30.** The later gate lowers day-7 retention, and the result holds across the z-test, bootstrap and Bayesian views. Day-1 retention points the same way but is not significant on its own, and engagement (game rounds) does not change meaningfully.

**Business impact:** at 1 million installs a month, a 0.82 pp drop in day-7 retention means about **8,200 fewer players still active after a week, every month**.

**Caveat:** the groups are not an exact 50/50 split (sample ratio mismatch, p = 0.0086). The gap is under 1 percentage point, but the assignment and tracking process should be checked before the result is treated as final.

Full memo: [`docs/decision_memo.md`](docs/decision_memo.md).

## Other findings
- **63% of players played fewer than 30 rounds** in their first 14 days, so most never reached either gate.
- Day-7 retention rises sharply with engagement: about 2% for players with 1–10 rounds, about 71% for players with 100+ rounds.
- These engagement figures are descriptive only: rounds are played after players meet the gate, so they are affected by the test itself.

![Game rounds by group](results/game_rounds_distribution.png)

## How it works
1. **Load:** `scripts/load_data.py` loads the CSV into PostgreSQL with typed columns and `userid` as primary key (this also proves there are no duplicate players).
2. **SQL checks** (`sql/`): row counts, missing values, group sizes, extreme values, metrics by group, sample ratio chi-square (CTE + window function) and retention by engagement bucket.
3. **Analysis:** `scripts/analysis.py` runs data quality → sample ratio check → metrics (cross-checked against the SQL output) → power analysis → z-tests with Holm correction → bootstrap → Bayesian → guardrail → decision rule, and saves the charts and [`results/summary.json`](results/summary.json).

## Run it yourself
1. Download `cookie_cats.csv` from [Kaggle: Mobile Games A/B Testing](https://www.kaggle.com/datasets/yufengsui/mobile-games-ab-testing) into `data/raw/` (not committed to this repo).
2. Create a PostgreSQL database called `abtest`, then:
```bash
python -m venv .venv && .venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
set PG_PASSWORD=<your postgres password>               # macOS/Linux: export PG_PASSWORD=...
python scripts/load_data.py
python scripts/analysis.py
```
No database? `python scripts/analysis.py --csv data/raw/cookie_cats.csv`. No Kaggle account? `python scripts/make_sample_data.py` creates synthetic test data (not real results).

## Repository layout
```
sql/        data checks, metrics by group, sample ratio check, retention by engagement
scripts/    load_data.py, analysis.py, make_sample_data.py
notebooks/  ab_test.ipynb, data_notes.md (all outputs written up)
docs/       experiment_plan.md, decision_memo.md
results/    charts and summary.json
```

## Limitations
- No pre-experiment data, so variance reduction (CUPED) is not possible.
- One game and one test period; results may not carry over to other games.
- No revenue data, so the impact is stated in players, not money.
- Sample ratio mismatch, as described above.

Data: [Mobile Games A/B Testing (Cookie Cats)](https://www.kaggle.com/datasets/yufengsui/mobile-games-ab-testing) on Kaggle.
