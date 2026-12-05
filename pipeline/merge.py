import glob, sys, pandas as pd
for n in sys.argv[1:] or ["dep"]:
    parts = sorted(glob.glob(f"forecasts_{n}_p*.parquet"))
    d = pd.concat([pd.read_parquet(p) for p in parts]).drop_duplicates(["zone", "indicateur", "date_prevision", "horizon"])
    d.to_parquet(f"forecasts_{n}.parquet", index=False)
    print(n, parts, d.shape, sorted(d.saison.unique()))
