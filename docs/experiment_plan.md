# Experiment plan 

| Item | Decision |
| --- | --- |
| Change tested | First gate moved from level 30 (control, `gate_30`) to level 40 (treatment, `gate_40`) |
| Unit of randomisation | Player (`userid`), assigned at install |
| Designed split | 50% / 50% |
| Hypothesis | Moving the gate later changes the share of players who come back |
| Primary metric | Day-7 retention: share of players who played again 7 days after install |
| Secondary metric | Day-1 retention |
| Guardrail metric | Game rounds played in the first 14 days (must not drop) |
| Test | Two-sided two-proportion z-test, alpha = 0.05; Holm correction across the two retention metrics |
| Extra checks | Sample ratio mismatch (chi-square), bootstrap CI, Bayesian probability, power / minimum detectable effect |
| Decision rule | Ship gate_40 only if day-7 retention is significantly higher and the guardrail does not drop; otherwise keep gate_30 |
| Known limits | The experiment has several limitations. First, no pre-experiment player behaviour data is available, so we cannot use historical engagement to adjust for differences between players. Second, the analysis covers only one game (Cookie Cats) and one experiment period, so the findings may not generalise to other games or periods. Third, revenue and payment data are unavailable, limiting the assessment of business impact. Finally, the observed sample allocation differs significantly from the expected 50:50 split (SRM chi-square = 6.902, p ≈ 0.0086), which should be investigated before making a final rollout decision. |
