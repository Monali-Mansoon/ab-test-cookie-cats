# Decision memo: Cookie Cats gate placement

**Decision:** Keep the first gate at level 30.

**Why:** Moving the gate to level 40 lowered day-7 retention from 19.02% to 18.20% (-0.82 pp, 95% CI -1.33 to -0.31 pp, p = 0.0016). Day-1 retention moved from 44.82% to 44.23% (p = 0.0744).

**How sure we are:** 99.9% of 10,000 bootstrap resamples show gate_40 worse; the Bayesian probability that gate_30 retains better is 99.9%. The test could detect changes of 0.73 pp or more (80% power).

**Guardrail:** Game rounds per player did not significantly change (17 vs 16 median rounds, Mann-Whitney p = 0.0502).

**Caveats:** The split was 49.56% / 50.44% instead of 50/50 (sample ratio check p = 0.0086); investigate the sample ratio mismatch and assignment/tracking process before final rollout.

**Business impact:** At 1 million installs a month, a 0.82 pp drop in day-7 retention means about 8,200 fewer players still active after a week.

**Next step:** Keep the gate at level 30, investigate the sample ratio mismatch, and test an alternative gate placement such as level 25.
