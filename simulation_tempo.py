import requests, numpy as np, pandas as pd

# Donnees reelles saison 2025-2026 (1 sept 2025 -> 31 aout 2026)
tempo = pd.DataFrame(requests.get("https://www.api-couleur-tempo.fr/api/joursTempo?periode=2025-2026", timeout=30).json())
tempo["d"] = pd.to_datetime(tempo["dateJour"]).dt.date
couleur = dict(zip(tempo["d"], tempo["libCouleur"]))

rte = pd.read_csv("rte_conso.csv", sep=";").dropna()
rte["t"] = pd.to_datetime(rte["date_heure"], utc=True).dt.tz_convert("Europe/Paris")
rte = rte.set_index("t")["consommation"].sort_index().resample("1h").mean().interpolate()
rte = rte["2025-09-01":"2026-08-31"]

# Grille Tempo TTC au 1er aout 2026 et Base TRV 6 kVA (EUR/kWh), abonnements exclus
P = {"Bleu": (0.1356, 0.1654), "Blanc": (0.1536, 0.1921), "Rouge": (0.1615, 0.7295)}
BASE = 0.2001

# Un jour Tempo va de 6h a 6h le lendemain ; HC = 22h-6h
idx = rte.index
jour_tempo = (idx - pd.Timedelta(hours=6)).date
col = np.array([couleur.get(d, "Bleu") for d in jour_tempo])
hc = (idx.hour >= 22) | (idx.hour < 6)
prix = np.array([P[c][0] if h else P[c][1] for c, h in zip(col, hc)])
nb = pd.Series(col).groupby(pd.Series(jour_tempo)).first().value_counts()

BATT, PUIS, RDT = 8.16, 2.4, 0.90   # kWh utiles, kW, rendement aller-retour (type Zendure 2400)

def simule(annuel_kwh, decalage_rouge=0.0):
    load = rte.values / rte.values.sum() * annuel_kwh
    # Copilot : une part de la conso HP des jours rouges (lave-linge, chauffe-eau, chauffage pilote) est decalee en HC
    load2 = load.copy()
    if decalage_rouge:
        df = pd.DataFrame({"l": load2, "j": jour_tempo, "hc": hc, "c": col})
        for j, g in df[df.c == "Rouge"].groupby("j"):
            hp_i, hc_i = g.index[~g.hc], g.index[g.hc]
            q = load2[hp_i].sum() * decalage_rouge
            load2[hp_i] *= (1 - decalage_rouge)
            load2[hc_i] += q / len(hc_i)
    out = {}
    out["Base"] = (load * BASE).sum()
    out["Tempo seul"] = (load * prix).sum()
    for nom, L in [("Tempo + batterie (minuteur)", load), ("Tempo + batterie + Copilot", load2)]:
        soc, grid = 0.0, L.copy()
        for i in range(len(L)):
            if hc[i]:
                ch = min(PUIS, BATT - soc)          # charge la nuit en HC
                soc += ch; grid[i] += ch / RDT ** 0.5
            else:
                d = min(PUIS, soc, L[i] / RDT ** 0.5)   # alimente la maison en HP
                soc -= d; grid[i] -= d * RDT ** 0.5
        out[nom] = (grid * prix).sum()
    return out, load

print("Jours Tempo saison 2025-2026:", dict(nb))
for label, kwh in [("Foyer moyen (4 100 kWh/an)", 4100), ("Maison chauffee a l'electricite (12 000 kWh/an)", 12000)]:
    r, load = simule(kwh, decalage_rouge=0.20)
    print(f"\n=== {label} ===")
    for k, v in r.items():
        print(f"  {k:32s} {v:8.0f} EUR/an  ({v/12:6.1f} EUR/mois)  economie vs Base: {r['Base']-v:6.0f} EUR/an")
    m = pd.DataFrame({"base": load * BASE, "tempo": load * prix}, index=idx)
    _, = [None]
    gain = r["Base"] - r["Tempo + batterie + Copilot"]
    print(f"  -> Gain total systeme vs Base: {gain:.0f} EUR/an, soit {gain/12:.1f} EUR/mois")
    print(f"  -> Part apportee par le Copilot (vs simple minuteur): {r['Tempo + batterie (minuteur)']-r['Tempo + batterie + Copilot']:.0f} EUR/an")
    print(f"  -> Retour sur investissement batterie ~1 079 EUR: {1079/gain:.1f} ans" if gain > 0 else "")
