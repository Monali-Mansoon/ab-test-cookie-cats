-- 02. Experiment metrics per group (the numbers the A/B test compares)
select
    version,
    count(*)                                                     as players,
    sum(retention_1::int)                                        as retained_day1,
    round(avg(retention_1::int)::numeric, 4)                     as retention_1_rate,
    sum(retention_7::int)                                        as retained_day7,
    round(avg(retention_7::int)::numeric, 4)                     as retention_7_rate,
    round(avg(sum_gamerounds)::numeric, 2)                       as avg_rounds,
    percentile_cont(0.5) within group (order by sum_gamerounds)  as median_rounds
from cookie_cats
group by version
order by version;
