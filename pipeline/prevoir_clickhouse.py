"""Etape 3 : le job Timestral lit l'historique dans ClickHouse et y reecrit ses quantiles (plus de parquet intermediaire).
Usage : python prevoir_clickhouse.py [dep|reg ...]   (par defaut : dep et reg). Utilise aussi par l'agent prevision (orchestrateur.py).
Chaque ligne ecrite porte la date de calcul (cree_le) et le modele (modele). ReplacingMergeTree : relancer ne cree pas de doublon."""
import sys, time, datetime as dt, numpy as np, pandas as pd, db
from forecast import panneaux, prevoir as timestral, IND

MODELE = "Timestral-209M"
COLS = "zone, reglib, date, age, taux_passages_grippe_sau, taux_hospit_grippe_sau, taux_actes_grippe_sos"


def lire(niveau):
    t = time.time()
    d = db.client().query_df(f"SELECT {COLS} FROM vague.surveillance FINAL WHERE niveau = '{niveau}' AND age LIKE 'Tous%' ORDER BY zone, date")
    d["date"] = pd.to_datetime(d.date)
    print(f"lecture {niveau} : {len(d)} lignes en {time.time() - t:.1f} s", flush=True)
    return d


def prevoir(niveau="dep"):
    c = db.client(); reg = lire("reg"); src = lire("dep") if niveau == "dep" else reg
    dates, zones, cible, sos = panneaux(src, reg, niveau)
    i = len(dates); cut = dates[-1]
    saison = f"{cut.year}-{cut.year + 1}" if cut.month >= 7 else f"{cut.year - 1}-{cut.year}"
    t = time.time(); q, lv = timestral(dates, cible, sos, i, 3)
    print(f"Timestral {niveau} : {len(zones)} zones en {time.time() - t:.1f} s", flush=True)
    maintenant = dt.datetime.now().replace(microsecond=0)
    rows = [dict(niveau=niveau, zone=z, indicateur=ind, saison=saison, date_prevision=cut.date(),
                 date_cible=(cut + pd.Timedelta(weeks=h + 1)).date(), horizon=h + 1, dernier=float(cible[zi, vi, i - 1]), reel=None,
                 cree_le=maintenant, modele=MODELE, **{f"q{int(round(l * 100)):02d}": float(q[zi, vi, h, k]) for k, l in enumerate(lv)})
            for zi, z in enumerate(zones) for vi, ind in enumerate(IND) for h in range(3)]
    out = pd.DataFrame(rows)
    cols = [r[0] for r in c.query("DESCRIBE TABLE vague.previsions").result_rows]
    c.insert_df("vague.previsions", out[[x for x in cols if x in out.columns]])
    print(f"{niveau} : {len(out)} previsions ecrites pour la semaine du {cut.date()}", flush=True)
    return len(out)


if __name__ == "__main__":
    for n in sys.argv[1:] or ["dep", "reg"]:
        prevoir(n)
    print(db.compter_alertes())
