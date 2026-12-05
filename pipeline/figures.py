"""Figures du dossier LaTeX (PNG 200 dpi dans rapport/) + chiffres.json.
Toutes les valeurs viennent des backtests (forecasts_*.parquet, chiffres_cles.json, check_alerte3/4)."""
import os, json, requests, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import db

OUT = "rapport"; os.makedirs(OUT, exist_ok=True)
BLEU, ORANGE, VERT, VIOLET, GRIS, ENCRE, ROUGE = "#257de0", "#f47230", "#008a17", "#6a4ce2", "#8a8a8a", "#191919", "#ec4647"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#bbbbbb",
                     "axes.grid": True, "grid.color": "#eeeeee", "grid.linewidth": 0.8, "axes.axisbelow": True,
                     "legend.frameon": False, "figure.dpi": 200, "savefig.bbox": "tight", "lines.linewidth": 2})
K = json.load(open("chiffres_cles.json", encoding="utf-8"))
C = {}

# ---------- F1 : echelle nationale (nombre estime d'hospitalisations grippe / semaine) ----------
u = "https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets/grippe-passages-aux-urgences-et-actes-sos-medecins-france/exports/json"
n = pd.DataFrame(requests.get(u, timeout=120).json())
n = n[n.sursaud_cl_age_gene.astype(str).str.contains("Tous")].copy()
n["date"] = pd.to_datetime(n.date_complet); n = n.sort_values("date").set_index("date")
part = n["taux_hospit_grippe_sau"].astype(float) / 1e5
s25 = part["2025-11-01":"2026-03-31"]; ep = s25[s25 >= s25.max() * 0.2]
T = 28222 / ep.sum()                      # hospitalisations apres urgences / semaine (calage bilan SPF 2025-26)
nb = part * T
fig, ax = plt.subplots(figsize=(7.2, 3.3))
cols = {"2022-2023": "#b9b9b9", "2023-2024": "#9a9a9a", "2024-2025": "#6f6f6f", "2025-2026": BLEU, "2026-2027": ORANGE}
for s, c in cols.items():
    a = int(s[:4]); x = nb[f"{a}-09-01":f"{a+1}-04-15"]
    sem = (x.index - pd.Timestamp(f"{a}-09-01")).days / 7
    ax.plot(sem, x.values, color=c, lw=2.4 if s >= "2025" else 1.4, label=s + (" (en cours)" if s == "2026-2027" else ""))
tick = [pd.Timestamp(f"2025-{m}-01") for m in ["09", "10", "11", "12"]] + [pd.Timestamp(f"2026-{m}-01") for m in ["01", "02", "03", "04"]]
ax.set_xticks([(t - pd.Timestamp("2025-09-01")).days / 7 for t in tick], ["sept", "oct", "nov", "déc", "janv", "févr", "mars", "avr"])
ax.set_ylabel("hospitalisations grippe / semaine")
ax.legend(ncol=3, fontsize=8, loc="upper left")
fig.savefig(f"{OUT}/f1_echelle.png"); plt.close(fig)
C["pic_2025"] = dict(date=str(s25.idxmax().date()), nb=int(round(s25.max() * T)), part_pct=round(100 * s25.max(), 2))
C["hosp_apres_urg_semaine"] = int(round(T))
cur = nb["2026-09-01":]; prev = nb["2025-09-01":"2025-12-01"]
C["actuel_nat"] = dict(date=str(cur.index.max().date()), nb=int(round(cur.iloc[-1])),
                       an_dernier_meme_semaine=int(round(nb[cur.index.max() - pd.Timedelta(weeks=52)])) if (cur.index.max() - pd.Timedelta(weeks=52)) in nb.index else None)

# ---------- F2 : backtest 2025-26 de 4 departements ----------
d = db._corrigees_local("dep")
H = "taux_hospit_grippe_sau"
obs = pd.read_parquet("data_dep.parquet"); obs = obs[obs.age.str.contains("Tous")]
zones = ["Val-d'Oise", "Nord", "Rhône", "Bouches-du-Rhône"]
fig, axs = plt.subplots(2, 2, figsize=(7.4, 5.4), sharex=True)
C["exemples"] = {}
for ax, z in zip(axs.flat, zones):
    x = d[(d.zone == z) & (d.indicateur == H) & (d.saison == "2025-2026")]
    h2 = x[x.horizon == 2].sort_values("date_cible"); h3 = x[x.horizon == 3].sort_values("date_prevision")
    o = obs[(obs.zone == z) & (obs.date >= "2025-10-01") & (obs.date <= "2026-04-15")].sort_values("date")
    seuil = h2.seuil_alerte.iloc[0]
    ax.fill_between(h2.date_cible, h2.q10, h2.q90_corrige, color=BLEU, alpha=0.15, lw=0, label="fourchette prévue (2 sem.)")
    ax.plot(h2.date_cible, h2.q50, color=BLEU, lw=1.6, label="prévision centrale (2 sem.)")
    ax.plot(o.date, o[H], color=ENCRE, lw=1.8, label="observé")
    ax.axhline(seuil, color=GRIS, ls="--", lw=1, label="seuil (50 % du pic N-1)")
    franchi = o[o[H] >= seuil].date.min()
    pa = h3[(h3.q80 >= seuil) & (h3.dernier < seuil)].date_prevision.min()
    al = h3[(h3.q60 >= seuil) & (h3.dernier < seuil)].date_prevision.min()
    for t, c, lab in [(pa, ORANGE, "pré-alerte"), (al, ROUGE, "alerte"), (franchi, ENCRE, "seuil franchi")]:
        if pd.notna(t): ax.axvline(t, color=c, lw=1.2, ls=":" if lab == "seuil franchi" else "-")
    ld = lambda t: int((franchi - t).days) if pd.notna(t) and pd.notna(franchi) else None
    C["exemples"][z] = dict(seuil_franchi=str(franchi.date()) if pd.notna(franchi) else None, avance_pre_alerte_j=ld(pa), avance_alerte_j=ld(al))
    ax.set_title(f"{z}  -  pré-alerte {ld(pa)} j avant, alerte {ld(al)} j avant", fontsize=8.5, loc="left")
    ax.tick_params(labelsize=7.5)
MOIS = ["janv", "févr", "mars", "avr", "mai", "juin", "juil", "août", "sept", "oct", "nov", "déc"]
for ax in axs[1]: ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, p: MOIS[matplotlib.dates.num2date(v).month - 1]))
for ax in axs[:, 0]: ax.set_ylabel("pour 100 000 hospit.", fontsize=8)
h, l = axs[0, 0].get_legend_handles_labels()
from matplotlib.lines import Line2D
h += [Line2D([], [], color=ORANGE, lw=1.2), Line2D([], [], color=ROUGE, lw=1.2), Line2D([], [], color=ENCRE, lw=1.2, ls=":")]
l += ["1re pré-alerte", "1re alerte", "seuil réellement franchi"]
fig.legend(h, l, ncol=4, fontsize=7.5, loc="lower center", bbox_to_anchor=(0.5, -0.06))
fig.tight_layout(); fig.savefig(f"{OUT}/f2_backtest_departements.png"); plt.close(fig)

# ---------- F3 : compromis anticipation / fausses alertes (departements, 2023-2026) ----------
# sorties de check_alerte3.py dep (horizon 3 pour le modele)
mod = {"q50": (26, 2.2), "q60": (36, 5.0), "q70": (53, 11.0), "q80": (72, 20.1)}
nai = {"x1": (45, 29.5), "x1,5": (72, 36.3), "x2": (86, 43.2), "x3": (95, 49.7)}
fig, ax = plt.subplots(figsize=(6.2, 3.6))
for dct, c, lab in [(mod, BLEU, "Timestral + calibration (quantile choisi)"), (nai, ORANGE, "règle naïve : prolonger la tendance")]:
    xs = [v[1] for v in dct.values()]; ys = [v[0] for v in dct.values()]
    ax.plot(xs, ys, "-o", color=c, ms=7, label=lab, mec="white", mew=1.5)
    for k, (y, x) in dct.items(): ax.annotate(k, (x, y), textcoords="offset points", xytext=(6, -10), fontsize=7.5, color="#555555")
ax.annotate("", xy=(20.1, 72), xytext=(36.3, 72), arrowprops=dict(arrowstyle="->", color=ENCRE, lw=1.2))
ax.text(28.2, 74.5, "même anticipation,\n−45 % de fausses alertes", ha="center", fontsize=8)
ax.set_xlabel("fausses alertes (% des semaines d'alerte)"); ax.set_ylabel("vagues vues ≥ 14 jours avant (%)")
ax.set_xlim(0, 55); ax.set_ylim(15, 100); ax.legend(loc="lower right", fontsize=8)
fig.savefig(f"{OUT}/f3_compromis_alerte.png"); plt.close(fig)

# ---------- F4 : par saison, pre-alerte vs regle naive comparable (check_alerte4.py dep) ----------
sa = ["2023-24", "2024-25", "2025-26"]
m14, n14 = [53, 72, 89], [80, 65, 72]; mfa, nfa = [32.7, 3.8, 21.7], [50.8, 24.7, 30.9]
fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.9))
w = 0.36; xx = np.arange(3)
for ax, (a, b, t) in zip(axs, [(m14, n14, "vagues vues ≥ 14 j avant (%)  ↑"), (mfa, nfa, "fausses alertes (%)  ↓")]):
    ax.bar(xx - w / 2 - 0.01, a, w, color=BLEU, label="Timestral (pré-alerte)")
    ax.bar(xx + w / 2 + 0.01, b, w, color=ORANGE, label="tendance naïve")
    for i in range(3):
        ax.text(xx[i] - w / 2, a[i] + 1, f"{a[i]:g}", ha="center", fontsize=7.5); ax.text(xx[i] + w / 2, b[i] + 1, f"{b[i]:g}", ha="center", fontsize=7.5)
    ax.set_xticks(xx, sa); ax.set_title(t, fontsize=9, loc="left"); ax.grid(axis="x", visible=False)
axs[0].legend(fontsize=7.5, loc="upper left", bbox_to_anchor=(0, -0.12), ncol=2)
fig.tight_layout(); fig.savefig(f"{OUT}/f4_par_saison.png"); plt.close(fig)

# ---------- F5 : precision vs prevision naive ----------
fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.9))
for ax_i, (niv, c, lab) in enumerate([("dep", BLEU, "94 départements"), ("reg", VIOLET, "12 régions")]):
    g = [K[niv]["gain_vs_naif_pct"][f"{H}|h{h}"] for h in (1, 2, 3)]
    axs[0].plot([1, 2, 3], g, "-o", color=c, label=lab, mec="white", mew=1.5, ms=7)
    dy = 7 if niv == "reg" else -14
    for h, v in zip([1, 2, 3], g): axs[0].annotate(f"{v:.0f} %", (h, v), textcoords="offset points", xytext=(0, dy), ha="center", fontsize=7.5)
    gs = [K[niv]["gain_h2_par_saison_pct"][f"{H}|{s}"] for s in ["2022-2023", "2023-2024", "2024-2025", "2025-2026"]]
    axs[1].plot(range(4), gs, "-o", color=c, label=lab, mec="white", mew=1.5, ms=7)
    for i, v in enumerate(gs): axs[1].annotate(f"{v:.0f}", (i, v), textcoords="offset points", xytext=(0, dy), ha="center", fontsize=7.5)
axs[0].set_xticks([1, 2, 3], ["1 sem.", "2 sem.", "3 sem."]); axs[0].set_ylim(0, 50)
axs[0].set_title("erreur en moins vs « comme cette semaine » (%)", fontsize=9, loc="left")
axs[1].set_xticks(range(4), ["2022-23", "2023-24", "2024-25", "2025-26"]); axs[1].set_ylim(0, 70)
axs[1].set_title("même mesure à 2 semaines, par saison (%)", fontsize=9, loc="left")
axs[0].legend(fontsize=8, loc="lower right")
fig.tight_layout(); fig.savefig(f"{OUT}/f5_precision.png"); plt.close(fig)

# ---------- F6 : fiabilite de la borne haute ----------
fig, ax = plt.subplots(figsize=(6.2, 2.8))
lab = ["départements\ntoutes semaines", "départements\nphases de montée", "régions\ntoutes semaines", "régions\nphases de montée"]
br = [K[n_][f"reel_sous_borne_haute_brute_pct|{p}"] for n_ in ("dep", "reg") for p in ("toutes_semaines", "phases_de_montee")]
co = [K[n_][f"reel_sous_borne_haute_corrigee_pct|{p}"] for n_ in ("dep", "reg") for p in ("toutes_semaines", "phases_de_montee")]
xx = np.arange(4)
ax.bar(xx - 0.19, br, 0.36, color="#b9b9b9", label="borne haute brute du modèle")
ax.bar(xx + 0.19, co, 0.36, color=BLEU, label="borne corrigée (apprise sur nos erreurs passées)")
for i in range(4):
    ax.text(xx[i] - 0.19, br[i] + 1, f"{br[i]:.0f}", ha="center", fontsize=7.5); ax.text(xx[i] + 0.19, co[i] + 1, f"{co[i]:.0f}", ha="center", fontsize=7.5)
ax.axhline(90, color=GRIS, ls="--", lw=1); ax.text(3.55, 91, "cible 90 %", fontsize=7.5, color="#555555", ha="right")
ax.set_xticks(xx, lab, fontsize=8); ax.set_ylim(50, 105); ax.set_ylabel("% de semaines où le réel\nreste sous la borne", fontsize=8.5)
ax.legend(fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, -0.25), ncol=2); ax.grid(axis="x", visible=False)
fig.savefig(f"{OUT}/f6_calibration.png"); plt.close(fig)

# ---------- F7 : situation actuelle ----------
t = db.tableau_semaine(94)
t = t[t.niveau_alerte_3sem != "aucune"].head(25).iloc[::-1]
fig, ax = plt.subplots(figsize=(6.6, 6.2))
yy = np.arange(len(t))
cmap = {"alerte": ROUGE, "pre_alerte": ORANGE}
ax.barh(yy, t.jauge_haute_pct, color=[cmap[v] for v in t.niveau_alerte_3sem], alpha=0.35, height=0.7, label="jauge haute (scénario prudent)")
ax.barh(yy, t.jauge_centrale_pct, color=[cmap[v] for v in t.niveau_alerte_3sem], height=0.36, label="jauge centrale")
ax.axvline(100, color=ENCRE, lw=1, ls="--"); ax.text(101, len(t) - 0.6, "pic de l'hiver dernier", fontsize=7.5)
ax.set_yticks(yy, t.zone, fontsize=7.5); ax.set_xlabel("hospitalisations grippe prévues dans 2 semaines, en % du pic 2025-26")
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=ROUGE, label="alerte (3 sem.)"), Patch(color=ORANGE, label="pré-alerte (3 sem.)"),
                   Patch(color=GRIS, alpha=0.35, label="barre claire : jauge haute"), Patch(color=GRIS, label="barre foncée : jauge centrale")],
          fontsize=7.5, loc="upper center", bbox_to_anchor=(0.45, -0.08), ncol=2); ax.grid(axis="y", visible=False)
fig.savefig(f"{OUT}/f7_situation_actuelle.png"); plt.close(fig)
C["actuel_dep"] = K["dep"]["alerte_graduee"]["actuel_h3"]
C["top5"] = db.tableau_semaine(5)[["zone", "jauge_centrale_pct", "jauge_haute_pct", "niveau_alerte_3sem"]].to_dict("records")
json.dump(C, open(f"{OUT}/chiffres.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print(json.dumps(C, ensure_ascii=False, indent=1, default=str))
