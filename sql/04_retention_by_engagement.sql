-- 04. Day-7 retention by how many rounds players played (descriptive only)
-- Note: rounds played happen AFTER the gate, so they are affected by the test.
-- Use this table to understand players, not as proof of what the gate caused.
select
    case
        when sum_gamerounds = 0    then '1. 0 rounds'
        when sum_gamerounds <= 10  then '2. 1-10'
        when sum_gamerounds <= 30  then '3. 11-30 (before gate 30)'
        when sum_gamerounds <= 40  then '4. 31-40 (between gates)'
        when sum_gamerounds <= 100 then '5. 41-100'
        else                            '6. 100+'
    end                                                    as rounds_bucket,
    version,
    count(*)                                               as players,
    round(avg(retention_7::int)::numeric, 4)               as retention_7_rate
from cookie_cats
group by 1, 2
order by 1, 2;
