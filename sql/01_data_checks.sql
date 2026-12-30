-- 01. Data checks: run each query on its own in pgAdmin (select it, then press F5)

-- a) Row count and unique players (both should be equal: one row per player)
select count(*) as rows, count(distinct userid) as unique_players
from cookie_cats;

-- b) Missing values per column (all should be 0)
select
    count(*) filter (where userid is null)          as null_userid,
    count(*) filter (where version is null)         as null_version,
    count(*) filter (where sum_gamerounds is null)  as null_rounds,
    count(*) filter (where retention_1 is null)     as null_ret1,
    count(*) filter (where retention_7 is null)     as null_ret7
from cookie_cats;

-- c) Only two groups should exist
select version, count(*) as players
from cookie_cats
group by version
order by version;

-- d) Game rounds distribution: look for extreme values
select
    min(sum_gamerounds)                                          as min_rounds,
    percentile_cont(0.50) within group (order by sum_gamerounds) as median_rounds,
    percentile_cont(0.99) within group (order by sum_gamerounds) as p99_rounds,
    max(sum_gamerounds)                                          as max_rounds,
    count(*) filter (where sum_gamerounds = 0)                   as players_with_0_rounds
from cookie_cats;

-- e) The most extreme players
select userid, version, sum_gamerounds
from cookie_cats
order by sum_gamerounds desc
limit 5;
