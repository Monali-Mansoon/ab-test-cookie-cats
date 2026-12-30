# Cookie Cats – SQL Data Notes

## 1. Data Quality Checks

### Query A – Total rows and unique players
- Total rows: 90,189
- Unique players: 90,189
- No duplicate player IDs detected.

### Query B – Missing values
- NULL userid: 0
- NULL version: 0
- NULL sum_gamerounds: 0
- NULL retention_1: 0
- NULL retention_7: 0

### Query C – Players by experiment group
- gate_30: 44,700
- gate_40: 45,489

### Query D – Game rounds distribution
- Minimum rounds: 0
- Median rounds: 16
- 99th percentile: 493
- Maximum rounds: 49,854
- Players with zero rounds: 3,994

### Query E – Five most extreme players

| User ID | Version | Game rounds |
|---------|---------|-------------:|
| 6390605 | gate_30 | 49854 |
| 871500 | gate_30 | 2961 |
| 3271615 | gate_40 | 2640 |
| 4832608 | gate_30 | 2438 |
| 5346171 | gate_40 | 2294 |

- Highest player ID: 6390605
- Experiment group: gate_30
- Game rounds: 49,854
- Observation: The maximum is substantially higher than the second-highest value, indicating an extreme observation.
- Treatment: Retain the observation; do not delete it.

## 2. Experiment Metrics

| Metric | gate_30 | gate_40 |
|---|---:|---:|
| Players | 44,700 | 45,489 |
| Day-1 retained | 20,034 | 20,119 |
| Day-1 retention rate | 44.82% | 44.23% |
| Day-7 retained | 8,502 | 8,279 |
| Day-7 retention rate | 19.02% | 18.20% |
| Average rounds | 52.46 | 51.30 |
| Median rounds | 17 | 16 |

## 3. Sample Ratio Mismatch
- Expected allocation: 50:50
- Observed gate_30: 44,700 (49.56%)
- Observed gate_40: 45,489 (50.44%)
- Expected players per group: 45,094.5
- Chi-square statistic: 6.902
- Approximate p-value: 0.0086
- Conclusion: Statistically significant sample ratio mismatch detected at the 5% significance level.

## 4. Retention by Engagement

- Retention increases with the number of game rounds.
- Players with 100+ rounds have approximately 71% day-7 retention in both groups.
- gate_30 has higher retention in most engagement buckets.
- Important limitation: Engagement is a post-treatment variable. This analysis is descriptive and cannot establish a causal treatment effect.

## 5. Python Statistical Analysis

### Data Quality
- Total observations: 90,189
- Unique players: 90,189
- Missing values: 0
- Median game rounds: 16
- 99.9th percentile: 1,074
- Maximum game rounds: 49,854

### Sample Ratio Mismatch
- Control share: 49.56%
- Chi-square: 6.90
- P-value: 0.0086
- Conclusion: Significant SRM detected; investigate allocation and tracking.

### Power Analysis
- Power: 80%
- Significance level: 0.05
- Minimum detectable day-7 retention difference: 0.73 pp
- Required sample per group to detect a 1 pp drop: 23,684

### Two-Proportion Z-Test
- Day-7 retention difference: -0.82 pp
- Day-7 95% CI: [-1.33, -0.31] pp
- Day-7 p-value: 0.0016
- Holm-adjusted p-value: 0.0031
- Day-1 retention difference: -0.59 pp
- Day-1 95% CI: [-1.24, +0.06] pp
- Day-1 p-value: 0.0744
- Holm-adjusted p-value: 0.0744

### Bootstrap Analysis (10,000 resamples)
- Day-7 95% CI: [-1.34, -0.31] pp
- Day-7 resamples where gate_40 is worse: 99.9%
- Day-1 95% CI: [-1.25, +0.07] pp
- Day-1 resamples where gate_40 is worse: 96.3%

### Bayesian Analysis
- Probability gate_30 has higher day-7 retention: 99.9%
- Expected day-7 retention loss if gate_40 is selected: 0.82 pp
- Probability gate_30 has higher day-1 retention: 96.3%

### Guardrail Analysis
- Capped mean rounds: 51.0 vs 50.9
- Difference: -0.10
- 95% bootstrap CI: [-1.34, +1.14]
- Median rounds: 17 vs 16
- Mann-Whitney p-value: 0.0502

### Final Decision
- Recommendation: Keep gate at level 30.
- Reason: gate_40 significantly reduces day-7 retention.
- Caveat: Significant sample ratio mismatch detected; investigate before final rollout.