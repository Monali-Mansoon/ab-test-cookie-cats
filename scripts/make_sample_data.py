"""Create a synthetic cookie_cats-style CSV (data/sample/cookie_cats_sample.csv) to test the code
without the real data. The numbers it produces are NOT real results."""
import os

import numpy as np
import pandas as pd

rng = np.random.default_rng(7)
n30, n40 = 44_700, 45_489
rows = []
for version, n, r1, r7 in [("gate_30", n30, 0.448, 0.190), ("gate_40", n40, 0.442, 0.182)]:
    rounds = rng.negative_binomial(0.6, 0.012, n)
    ret7 = rng.random(n) < r7
    ret1 = np.where(ret7, rng.random(n) < 0.75, rng.random(n) < (r1 - 0.75 * r7) / (1 - r7))
    rows.append(pd.DataFrame({"version": version, "sum_gamerounds": rounds,
                              "retention_1": ret1, "retention_7": ret7}))
df = pd.concat(rows).sample(frac=1, random_state=1).reset_index(drop=True)
df.loc[0, "sum_gamerounds"] = 49_854          # one extreme player, like the real data
df.insert(0, "userid", rng.choice(np.arange(100, 10_000_000), len(df), replace=False))
os.makedirs(os.path.join("data", "sample"), exist_ok=True)
out = os.path.join("data", "sample", "cookie_cats_sample.csv")
df.to_csv(out, index=False)
print(f"wrote {out}: {len(df):,} rows (synthetic)")
