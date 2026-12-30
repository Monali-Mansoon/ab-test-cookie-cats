-- 03. Sample ratio mismatch (SRM) check
-- The test was designed as a 50/50 split. If the observed split is too far from 50/50,
-- randomisation or logging may be broken. Chi-square statistic with 1 degree of freedom:
-- above 3.84 means p < 0.05, above 10.83 means p < 0.001.
with counts as (
    select version, count(*)::numeric as observed
    from cookie_cats
    group by version
),
expected as (
    select version, observed, sum(observed) over () / 2 as expected
    from counts
)
select
    version,
    observed,
    round(expected, 1)                                      as expected,
    round(100 * observed / sum(observed) over (), 2)        as pct_of_players,
    round(sum((observed - expected)^2 / expected) over (), 3) as chi_square
from expected
order by version;
