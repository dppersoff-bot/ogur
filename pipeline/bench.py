import sys, time, torch, pandas as pd
torch.set_num_threads(int(sys.argv[1]))
from forecast import panneaux, prevoir, modele
dep, reg = pd.read_parquet("data_dep.parquet"), pd.read_parquet("data_reg.parquet")
dates, zones, cible, sos = panneaux(dep, reg, "dep")
modele()
i = len(dates) - 5
t = time.time(); prevoir(dates, cible, sos, i, 3); print("threads", sys.argv[1], "dep cut", round(time.time() - t, 1), "s", flush=True)
