import json, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from eval_lib import prepare
R = json.load(open("resultats_multi.json", encoding="utf-8"))
BLEU, ORANGE, ENCRE, GRIS = "#257de0", "#f47230", "#191919", "#8a8a8a"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#bbbbbb",
                     "axes.grid": True, "grid.color": "#eeeeee", "axes.axisbelow": True, "legend.frameon": False,
                     "figure.dpi": 200, "savefig.bbox": "tight"})
E = [("grippe|dep", "Grippe"), ("ira|reg", "Infections\nrespir."), ("bronchiolite|reg", "Bronchio-\nlite"),
     ("covid|reg", "Covid"), ("gastro|reg", "Gastro")]
x = np.arange(len(E)); w = 0.36
fig, axs = plt.subplots(1, 2, figsize=(9.4, 3.4))
for ax, cle, ic, titre in [(axs[0], "pct14", "ic95_pct14", "vagues vues au moins 14 j avant (%), plus haut = mieux"),
                           (axs[1], "pct_fausses", "ic95_pct_fausses", "fausses pré-alertes (%), plus bas = mieux")]:
    for k, (n, c, lab) in enumerate([("pre_alerte", BLEU, "Vague (pré-alerte)"), ("naif_k1.5", ORANGE, "tendance naïve")]):
        v = np.array([R[e][n][cle] for e, _ in E]); lo = np.array([R[e][n][ic][0] for e, _ in E]); hi = np.array([R[e][n][ic][1] for e, _ in E])
        xx = x + (k - 0.5) * (w + 0.02)
        ax.bar(xx, v, w, color=c, label=lab)
        ax.errorbar(xx, v, yerr=[v - lo, hi - v], fmt="none", ecolor=ENCRE, elinewidth=1, capsize=2)
    ax.set_xticks(x, [l for _, l in E], fontsize=8.5); ax.set_title(titre, fontsize=9, loc="left"); ax.set_ylim(0, 105); ax.grid(axis="x", visible=False)
axs[0].legend(fontsize=8, loc="upper center", bbox_to_anchor=(1.1, -0.2), ncol=2)
fig.text(0.5, -0.1, "Barres noires : intervalle de confiance à 95 % (rééchantillonnage des zones). Hivers 2023-24 à 2025-26, hors échantillon. Grippe : 94 départements ; autres : 12 régions.", ha="center", fontsize=7.5, color="#555555")
fig.tight_layout(); fig.savefig("rapport/f8_alertes_epidemies.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(6.4, 2.8))
g = [R[e]["gain_vs_naif_hospit_h2"] for e, _ in E]
ax.bar(x, g, 0.55, color=[BLEU if v >= 20 else "#9cc3ef" for v in g])
for i, v in enumerate(g): ax.text(i, v + 1, f"{v:.0f} %", ha="center", fontsize=8.5)
ax.set_xticks(x, [l for _, l in E], fontsize=8.5); ax.set_ylim(0, 40); ax.grid(axis="x", visible=False)
ax.set_title("erreur en moins vs « comme cette semaine », hospitalisations à 2 semaines", fontsize=9, loc="left")
fig.savefig("rapport/f9_precision_epidemies.png"); plt.close(fig)

d = prepare("forecasts_covid_reg4.parquet")
z = [s for s in d.zone.unique() if "le-de-France" in s][0]
h = d[(d.zone == z) & (d.indicateur == "hospit") & (d.horizon == 2) & (d.saison >= "2023-2024")].sort_values("date_cible")
fig, ax = plt.subplots(figsize=(8.4, 3.0))
ax.fill_between(h.date_cible, h.q10, h.q90c, color=BLEU, alpha=0.15, lw=0, label="fourchette prévue à 2 semaines")
ax.plot(h.date_cible, h.q50, color=BLEU, lw=1.6, label="prévision centrale")
ax.plot(h.date_cible, h.reel, color=ENCRE, lw=1.8, label="observé")
MOIS = ["janv", "févr", "mars", "avr", "mai", "juin", "juil", "août", "sept", "oct", "nov", "déc"]
ax.xaxis.set_major_locator(matplotlib.dates.MonthLocator(bymonth=[1, 7]))
ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, p: f"{MOIS[matplotlib.dates.num2date(v).month - 1]} {matplotlib.dates.num2date(v).year}"))
ax.set_ylabel("pour 100 000 hospit.", fontsize=8); ax.legend(fontsize=8, ncol=3, loc="upper right")
ax.set_title("Covid, Île-de-France : hospitalisations après urgences, été 2023 à été 2026", fontsize=9, loc="left")
fig.savefig("rapport/f10_covid_idf.png"); plt.close(fig)
print("ok")
