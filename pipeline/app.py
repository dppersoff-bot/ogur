import os, json, time, numpy as np, pandas as pd, streamlit as st, plotly.graph_objects as go
import streamlit.components.v1 as components
from html import escape
import db
from regions import REGIONS, REGION_DE

st.set_page_config(page_title="OGUR", page_icon="〰", layout="wide", initial_sidebar_state="collapsed")
ICI = os.path.dirname(__file__)
K = json.load(open(os.path.join(ICI, "chiffres_cles.json"), encoding="utf-8"))

NAVY, BLEU, CREME, CARTE, LIGNE, GRIS = "#14213D", "#1F3A68", "#FBF8F1", "#FFFDF8", "#E7DFCF", "#8C8578"
BRIQUE, OCRE, SAUGE, CIEL, SABLE = "#B4442E", "#C98A2B", "#6B8F71", "#A9BCD6", "#ECE4D4"
GEOJSON = "https://raw.githubusercontent.com/gregoiredavid/france-geojson/master/departements-version-simplifiee.geojson"
NIVEAUX = {"alerte": "Alerte", "pre_alerte": "Pré-alerte"}
COUL_NIVEAU = {"Alerte": BRIQUE, "Pré-alerte": OCRE, "Sous le seuil": SAUGE}
VERDICTS = {"confirmee": "Vague arrivée", "fausse_alerte": "Pas de vague", "deja_en_vague": "Déjà en vague", "en_attente": "En attente"}
CLES = {"echeance": "Échéance", "modalites": "Modalités", "details": "Détails", "responsable": "Responsable", "cible": "Cible"}
POLICES = "@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Source+Serif+4:opsz,wght@8..60,500;8..60,600;8..60,700&display=swap');"

st.markdown(f"""
<style>
{POLICES}
html, body, .stApp, .stMarkdown, p, li, label, input, textarea, button {{ font-family: 'Inter', system-ui, sans-serif; }}
.stApp {{ background: {CREME}; color: {NAVY}; }}
.stApp p, .stApp li, .stApp label {{ color: {NAVY}; }}
h1, h2, h3, h4 {{ font-family: 'Source Serif 4', Georgia, serif !important; color: {NAVY} !important; letter-spacing: -0.01em; }}
header[data-testid="stHeader"] {{ background: transparent; height: 0; }}
[data-testid="stToolbar"], #MainMenu, footer {{ display: none; }}
.block-container {{ max-width: 1200px; padding-top: 1.2rem; padding-bottom: 4rem; }}
.stTabs [role="tablist"] {{ gap: 6px; background: {SABLE}; padding: 5px; border-radius: 999px; width: fit-content; border: none !important; box-shadow: none; margin: 1.2rem 0 0.6rem 0; }}
.stTabs [role="tablist"]::after, .stTabs [role="tablist"]::before {{ display: none !important; }}
.stTabs [data-testid="stTab"] {{ padding: 7px 18px; border-radius: 999px; background: transparent; height: auto; border: none !important; transition: background .2s; }}
.stTabs [data-testid="stTab"]:hover {{ background: rgba(20,33,61,0.07); }}
.stTabs [data-testid="stTab"] p {{ color: {BLEU}; font-weight: 500; font-size: 0.9rem; }}
.stTabs [data-testid="stTab"][aria-selected="true"] {{ background: {NAVY}; box-shadow: 0 2px 8px rgba(20,33,61,0.18); }}
.stTabs [data-testid="stTab"][aria-selected="true"] p {{ color: {CREME}; }}
.stTabs [data-testid="stTab"] > div:last-child:not([data-testid]) {{ display: none; }}
div[data-testid="stMetric"] {{ background: {CARTE}; border: 1px solid {LIGNE}; border-radius: 14px; padding: 14px 18px; }}
div[data-testid="stMetricValue"] {{ font-family: 'Source Serif 4', Georgia, serif; color: {NAVY}; }}
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {{ background: {NAVY}; color: {CREME}; border: none; border-radius: 999px; padding: 0.5rem 1.3rem; font-weight: 500; transition: transform .15s, box-shadow .15s; }}
.stButton > button:hover, .stDownloadButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {{ background: {BLEU}; color: {CREME}; transform: translateY(-1px); box-shadow: 0 6px 16px rgba(20,33,61,0.2); }}
.stButton > button p, .stDownloadButton > button p, [data-testid="stFormSubmitButton"] > button p {{ color: {CREME}; }}
div[data-testid="stExpander"] {{ background: {CARTE}; border: 1px solid {LIGNE}; border-radius: 14px; }}
[data-testid="stPills"] button {{ border-radius: 999px; border: 1px solid {LIGNE}; background: {CARTE}; transition: all .15s; }}
[data-testid="stPills"] button:hover {{ border-color: {NAVY}; transform: translateY(-1px); }}
div[role="dialog"] {{ background: {CREME}; border-radius: 18px; }}
.surtitre {{ text-transform: uppercase; letter-spacing: 0.12em; font-size: 0.72rem; color: {GRIS} !important; font-weight: 600; }}
.grille {{ display: grid; gap: 14px; margin: 0.8rem 0; }}
.g4 {{ grid-template-columns: repeat(4, 1fr); }} .g5 {{ grid-template-columns: repeat(5, 1fr); }}
.carte {{ background: {CARTE}; border: 1px solid {LIGNE}; border-radius: 16px; padding: 16px 20px; transition: transform .2s, box-shadow .2s; }}
.carte:hover {{ transform: translateY(-2px); box-shadow: 0 10px 24px rgba(20,33,61,0.08); }}
.chiffre {{ font-family: 'Source Serif 4', Georgia, serif; font-size: 1.9rem; font-weight: 600; line-height: 1.05; color: {NAVY}; }}
.libelle {{ font-weight: 600; margin-top: 0.35rem; font-size: 0.92rem; }}
.detail {{ font-size: 0.82rem; line-height: 1.45; color: {GRIS} !important; margin-top: 0.25rem; }}
.etape-num {{ font-family: 'Source Serif 4', Georgia, serif; font-size: 1.5rem; color: {CIEL} !important; font-weight: 700; }}
.pastille {{ display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 0.76rem; font-weight: 600; color: white !important; }}
.legende {{ display: flex; gap: 18px; flex-wrap: wrap; font-size: 0.82rem; margin: 0.2rem 0 0.6rem 0; }}
.legende span {{ display: inline-flex; align-items: center; gap: 6px; }}
.legende i {{ width: 12px; height: 12px; border-radius: 3px; display: inline-block; }}
.note {{ font-size: 0.8rem; color: {GRIS} !important; }}
.section {{ font-family: 'Source Serif 4', Georgia, serif; font-size: 1.5rem; font-weight: 600; margin: 1.6rem 0 0.2rem 0; }}
</style>
""", unsafe_allow_html=True)


def html(s):
    st.markdown(s, unsafe_allow_html=True)


def section(titre, sous_titre=""):
    html(f'<div class="section">{titre}</div>' + (f'<div class="note" style="margin-bottom:0.4rem">{sous_titre}</div>' if sous_titre else ""))


def pastille(niveau):
    return f'<span class="pastille" style="background:{COUL_NIVEAU.get(niveau, GRIS)}">{niveau}</span>'


def pastille_verdict(v):
    c = SAUGE if v == "confirmee" else (BRIQUE if v == "fausse_alerte" else GRIS)
    return f'<span class="pastille" style="background:{c}">{VERDICTS.get(v, v)}</span>'


def rendre_actions(actions):
    if isinstance(actions, str):
        return f"<p>{escape(actions)}</p>"
    lignes = []
    for a in actions or []:
        if isinstance(a, dict):
            titre = str(a.get("action") or a.get("titre") or a.get("description") or next(iter(a.values()), ""))
            reste = " · ".join(f"{escape(CLES.get(str(k), str(k).capitalize()))} : {escape(str(v))}" for k, v in a.items() if str(v) != titre and v not in (None, ""))
            lignes.append(f"<li><b>{escape(titre)}</b>" + (f'<div class="detail">{reste}</div>' if reste else "") + "</li>")
        else:
            lignes.append(f"<li>{escape(str(a))}</li>")
    return "<ul>" + "".join(lignes) + "</ul>"


def mise_en_forme(fig, h=380, legende=True):
    fig.update_layout(height=h, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Inter, sans-serif", color=NAVY, size=13), margin=dict(l=8, r=8, t=24, b=8),
                      showlegend=legende, legend=dict(orientation="h", y=-0.18, x=0, bgcolor="rgba(0,0,0,0)"),
                      hoverlabel=dict(bgcolor=CARTE, bordercolor=LIGNE, font_color=NAVY))
    fig.update_xaxes(showgrid=False, linecolor=LIGNE, tickcolor=LIGNE)
    fig.update_yaxes(gridcolor=LIGNE, zeroline=False, linecolor=LIGNE)
    return fig


def geo(fig, ajuster=False):
    if ajuster:
        fig.update_geos(visible=False, bgcolor="rgba(0,0,0,0)", projection_type="mercator", fitbounds="locations")
    else:
        fig.update_geos(visible=False, bgcolor="rgba(0,0,0,0)", projection_type="mercator", lataxis_range=[41.2, 51.3], lonaxis_range=[-5.2, 9.8])
    fig.update_layout(dragmode=False)
    return fig


def niveau_lisible(x):
    return NIVEAUX.get(x, "Sous le seuil")


@st.cache_data(ttl=300, show_spinner=False)
def tableau_complet():
    t0 = time.time()
    t = db.tableau_semaine(500)
    t["niveau"] = t.niveau_alerte_3sem.map(niveau_lisible)
    return t, 1000 * (time.time() - t0)


@st.cache_data(ttl=300, show_spinner=False)
def bilan_saisons():
    return db.sql("""SELECT saison,
                         countIf(verdict_modele = 'bonne_alerte') AS sys_conf, countIf(verdict_modele = 'fausse_alerte') AS sys_faux,
                         countIf(verdict_modele = 'ratee') AS sys_rate, countIf(verdict_naif = 'bonne_alerte') AS nai_conf,
                         countIf(verdict_naif = 'fausse_alerte') AS nai_faux, countIf(verdict_naif = 'ratee') AS nai_rate
                  FROM vague.verdicts WHERE indicateur = {i:String} GROUP BY saison ORDER BY saison""", i=db.HOSP)


@st.cache_data(ttl=300, show_spinner=False)
def bilan_zone(zone):
    r = db.sql("""SELECT saison, countIf(verdict_modele = 'bonne_alerte') AS confirmees, countIf(verdict_modele = 'fausse_alerte') AS fausses,
                         countIf(verdict_modele = 'ratee') AS ratees, countIf(verdict_naif = 'bonne_alerte') AS naif_confirmees,
                         countIf(verdict_naif = 'fausse_alerte') AS naif_fausses, countIf(verdict_naif = 'ratee') AS naif_ratees
                  FROM vague.verdicts WHERE indicateur = {i:String} AND zone = {z:String} GROUP BY saison ORDER BY saison""",
               i=db.HOSP, z=zone)
    return r.astype({c: "int64" for c in r.columns if c != "saison"})


@st.cache_data(ttl=300, show_spinner=False)
def courbe_zone(zone):
    d = db.previsions_corrigees("dep", zone)
    return d[(d.indicateur == db.HOSP) & (d.horizon == 2)].sort_values("date_cible")


@st.cache_data(ttl=300, show_spinner=False)
def fiabilite():
    return db.sql("SELECT saison, horizon, n, sous_q90_corrige_pct, gain_vs_naif_pct FROM vague.fiabilite "
                  "WHERE niveau = 'dep' AND indicateur = {i:String} ORDER BY saison, horizon", i=db.HOSP)


@st.cache_data(ttl=300, show_spinner=False)
def verdicts_saison(s):
    t0 = time.time()
    v = db.lire_verdicts(s)
    v = v[v.indicateur == db.HOSP].copy()
    v["date_prevision"] = pd.to_datetime(v.date_prevision)
    return v, 1000 * (time.time() - t0)


G = K["dep"]["alerte_graduee"]["global_2023_2026"]
PA, AL, N15, N1 = G["pre_alerte_modele_q80_h3"], G["alerte_modele_q60_h3"], G["naif_tendance_k1.5"], G["naif_tendance_k1"]
GAIN_H2 = K["dep"]["gain_vs_naif_pct"][f"{db.HOSP}|h2"]

try:
    TAB, MS_TAB = tableau_complet()
except Exception as e:
    st.error(f"ClickHouse injoignable : {e}")
    st.stop()
try:
    BS = bilan_saisons()
except Exception:
    BS = pd.DataFrame()
DATE_PREV = pd.Timestamp(TAB.date_prevision.iloc[0])
AN = DATE_PREV.year if DATE_PREV.month >= 7 else DATE_PREV.year - 1
if len(BS):
    BS = BS[BS.saison != f"{AN}-{AN + 1}"]
DERNIERE = BS.iloc[-1] if len(BS) else None
TAB["region"] = TAB.zone.map(REGION_DE)
_, choix_col = st.columns([3, 1])
REGION = choix_col.selectbox("Vue", ["Cellule nationale"] + [f"ARS {k}" for k in REGIONS], key="region", label_visibility="collapsed")
NATIONAL = REGION == "Cellule nationale"
ZONES = set(TAB.zone) if NATIONAL else set(REGIONS[REGION[4:]])
TAB_R = TAB[TAB.zone.isin(ZONES)]
VALIDEUR = "Cellule nationale" if NATIONAL else REGION
NB = TAB_R.niveau.value_counts()
BAISSE_RATEES = 100 * (1 - DERNIERE.sys_rate / DERNIERE.nai_rate) if DERNIERE is not None and DERNIERE.nai_rate else 0
RATIO_FAUSSES = N1["pct_fausses"] / AL["pct_fausses"] if AL["pct_fausses"] else 0


@st.dialog("Fiche département", width="large")
def fiche(zone):
    r = TAB[TAB.zone == zone].iloc[0]
    html(f"""<div style="display:flex;align-items:baseline;gap:12px"><span style="font-family:'Source Serif 4',Georgia,serif;font-size:1.9rem;font-weight:600">{zone}</span>{pastille(r.niveau)}</div>
    <div class="grille g4">
      <div class="carte"><div class="surtitre">Borne haute · 2 sem.</div><div class="chiffre">{r.jauge_haute_pct:.0f} %</div><div class="detail">du pic passé</div></div>
      <div class="carte"><div class="surtitre">Prévision centrale</div><div class="chiffre">{r.q50:.0f}</div><div class="detail">aujourd'hui : {r.dernier:.0f}</div></div>
      <div class="carte"><div class="surtitre">Seuil d'alerte</div><div class="chiffre">{r.pic_saison_precedente / 2:.0f}</div><div class="detail">50 % du pic</div></div>
      <div class="carte"><div class="surtitre">Tendance</div><div class="chiffre">{'↗' if r.q50 > r.dernier else '↘'} {100 * (r.q50 / r.dernier - 1) if r.dernier else 0:+.0f} %</div><div class="detail">dans 2 semaines</div></div>
    </div>""")
    d = courbe_zone(zone).copy()
    d["date_cible"] = pd.to_datetime(d.date_cible)
    if len(d):
        d = d[d.date_cible >= d.date_cible.max() - pd.Timedelta(days=400)]
    d = d.sort_values("date_cible")
    d["segment"] = (d.date_cible.diff() > pd.Timedelta(days=14)).cumsum()
    fig = go.Figure()
    for k, (_, g) in enumerate(d.groupby("segment")):
        fig.add_scatter(x=g.date_cible, y=g.q90_corrige, mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip")
        fig.add_scatter(x=g.date_cible, y=g.q50, fill="tonexty", fillcolor="rgba(169,188,214,0.35)", mode="lines+markers" if len(g) < 3 else "lines",
                        line=dict(color=BLEU, dash="dot", width=2), name="Prévision et fourchette haute", showlegend=k == 0, legendgroup="p")
        fig.add_scatter(x=g.date_cible, y=g.reel, name="Observé", mode="lines", line=dict(color=NAVY, width=2.5), showlegend=k == 0, legendgroup="o")
        fig.add_scatter(x=g.date_cible, y=g.seuil_alerte, name="Seuil", mode="lines", line=dict(color=BRIQUE, width=1.2, dash="dash"), showlegend=k == 0, legendgroup="s")
    fig.update_layout(hovermode="x unified")
    st.plotly_chart(mise_en_forme(fig, 320), width="stretch", config={"displayModeBar": False})
    try:
        bz = bilan_zone(zone)
        tot = bz.sum(numeric_only=True)
        c1, c2 = st.columns(2)
        c1.metric("Alertes confirmées ici depuis 2023", int(tot.confirmees), delta=f"{int(tot.confirmees - tot.naif_confirmees):+d} vs naïf")
        c2.metric("Erreurs ici (fausses + ratées)", int(tot.fausses + tot.ratees),
                  delta=f"{int(tot.fausses + tot.ratees - tot.naif_fausses - tot.naif_ratees):+d} vs naïf", delta_color="inverse")
    except Exception:
        pass


def ouvrir(cle):
    st.session_state["fiche_a_ouvrir"] = st.session_state[cle]
    st.session_state[cle] = None


compteurs = "".join(f"""<div class="kpi"><div class="kpi-n" style="color:{c}" data-n="{n}">0</div><div class="kpi-l">{l}</div></div>"""
                    for n, l, c in [(NB.get("Alerte", 0), "en alerte", BRIQUE), (NB.get("Pré-alerte", 0), "en pré-alerte", OCRE), (NB.get("Sous le seuil", 0), "sous le seuil", SAUGE)])
gains = "".join(f"""<div class="gain"><div class="gain-n" data-n="{n}" data-pre="{pre}" data-suf="{suf}">{pre}0{suf}</div><div class="gain-l">{l}</div><div class="gain-c">{c}</div></div>"""
                for n, pre, suf, l, c in [(PA["avance_med"], "", " j", "d'avance sur la vague", f"{PA['pct14']} % vues 2 semaines avant"),
                                          (round(RATIO_FAUSSES), "÷", "", "fausses alertes", f"{AL['pct_fausses']:.0f} % contre {N1['pct_fausses']:.0f} % (naïf)"),
                                          (round(BAISSE_RATEES), "−", " %", "de vagues ratées", f"{int(DERNIERE.sys_rate) if DERNIERE is not None else 0} contre {int(DERNIERE.nai_rate) if DERNIERE is not None else 0} en 2025-26"),
                                          (round(GAIN_H2), "−", " %", "d'erreur de prévision", "à 2 semaines, vs naïf")])
components.html(f"""
<style>
{POLICES}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ font-family: Inter, system-ui, sans-serif; color: {NAVY}; background: transparent; }}
.hero {{ position: relative; overflow: hidden; background: {NAVY}; border-radius: 24px; padding: 34px 40px 30px 40px; color: {CREME}; }}
.vagues {{ position: absolute; left: 0; bottom: 0; height: 120px; opacity: .22; }}
.vagues path {{ animation: glisse 9s linear infinite; }}
.vagues path:nth-child(2) {{ animation-duration: 14s; opacity: .6; }}
@keyframes glisse {{ from {{ transform: translateX(0); }} to {{ transform: translateX(-50%); }} }}
.haut {{ position: relative; display: flex; justify-content: space-between; align-items: flex-start; gap: 30px; }}
.marque {{ display: flex; align-items: center; gap: 14px; }}
.logo {{ width: 52px; height: 52px; border-radius: 14px; background: {CREME}; display: grid; place-items: center; }}
.nom {{ font-family: 'Source Serif 4', Georgia, serif; font-size: 3.4rem; font-weight: 700; letter-spacing: 0.06em; line-height: 1; }}
.accroche {{ font-family: 'Source Serif 4', Georgia, serif; font-size: 1.45rem; margin-top: 16px; max-width: 560px; line-height: 1.3; color: #E9E2D3; }}
.direct {{ display: inline-flex; align-items: center; gap: 8px; margin-top: 16px; font-size: .78rem; letter-spacing: .08em; text-transform: uppercase; color: {CIEL}; }}
.point {{ width: 8px; height: 8px; border-radius: 50%; background: #E07A5F; animation: pouls 1.8s infinite; }}
@keyframes pouls {{ 0% {{ box-shadow: 0 0 0 0 rgba(224,122,95,.7); }} 70% {{ box-shadow: 0 0 0 10px rgba(224,122,95,0); }} 100% {{ box-shadow: 0 0 0 0 rgba(224,122,95,0); }} }}
.kpis {{ display: flex; gap: 12px; }}
.kpi {{ background: {CREME}; border-radius: 16px; padding: 14px 18px; min-width: 112px; }}
.kpi-n {{ font-family: 'Source Serif 4', Georgia, serif; font-size: 2.4rem; font-weight: 700; line-height: 1; }}
.kpi-l {{ font-size: .8rem; color: {GRIS}; margin-top: 4px; }}
.gains {{ position: relative; display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-top: 28px; }}
.gain {{ background: rgba(251,248,241,.07); border: 1px solid rgba(251,248,241,.14); border-radius: 16px; padding: 14px 16px; backdrop-filter: blur(4px); transition: background .2s, transform .2s; }}
.gain:hover {{ background: rgba(251,248,241,.13); transform: translateY(-2px); }}
.gain-n {{ font-family: 'Source Serif 4', Georgia, serif; font-size: 2rem; font-weight: 700; color: {CREME}; }}
.gain-l {{ font-size: .88rem; font-weight: 600; margin-top: 2px; }}
.gain-c {{ font-size: .76rem; color: {CIEL}; margin-top: 6px; }}
@media (max-width: 720px) {{ .haut {{ flex-direction: column; }} .gains {{ grid-template-columns: repeat(2, 1fr); }} }}
</style>
<div class="hero">
  <svg class="vagues" viewBox="0 0 2400 120" preserveAspectRatio="none" width="200%">
    <path d="M0 60 Q150 0 300 60 T600 60 T900 60 T1200 60 T1500 60 T1800 60 T2100 60 T2400 60 V120 H0 Z" fill="{CIEL}"/>
    <path d="M0 80 Q150 30 300 80 T600 80 T900 80 T1200 80 T1500 80 T1800 80 T2100 80 T2400 80 V120 H0 Z" fill="{CREME}"/>
  </svg>
  <div class="haut">
    <div>
      <div class="marque">
        <div class="logo"><svg width="30" height="30" viewBox="0 0 30 30"><path d="M2 19 Q8 7 15 15 T28 11" stroke="{NAVY}" stroke-width="3.2" fill="none" stroke-linecap="round"/><circle cx="28" cy="11" r="2.4" fill="{BRIQUE}"/></svg></div>
        <div class="nom">OGUR</div>
      </div>
      <div class="accroche">Voir la vague trois semaines avant qu'elle n'arrive aux urgences.</div>
      <div class="direct"><span class="point"></span>En direct · {'France entière' if NATIONAL else REGION} · {len(TAB_R)} départements · données du {pd.Timestamp(K['dep']['actuel']['date_donnees']).strftime('%d/%m/%Y')}</div>
    </div>
    <div class="kpis">{compteurs}</div>
  </div>
  <div class="gains">{gains}</div>
</div>
<script>
document.querySelectorAll('[data-n]').forEach((el, i) => {{
  const n = parseFloat(el.dataset.n), pre = el.dataset.pre || '', suf = el.dataset.suf || '';
  let t0 = null; const d = 1400 + i * 120;
  function f(t) {{ t0 = t0 || t; const k = Math.min(1, (t - t0) / d), e = 1 - Math.pow(1 - k, 3);
    el.textContent = pre + Math.round(n * e) + suf; if (k < 1) requestAnimationFrame(f); }}
  requestAnimationFrame(f);
}});
</script>
""", height=392)

o1, o2, o3, o4, o5 = st.tabs(["Carte", "Tous les départements", "Plans d'action", "Rejouer l'hiver", "Méthode"])

with o1:
    c1, c2 = st.columns([1.25, 1])
    with c1:
        carte = go.Figure(go.Choropleth(geojson=GEOJSON, featureidkey="properties.nom", locations=TAB_R.zone, z=TAB_R.jauge_haute_pct,
                                        zmin=0, zmax=120, colorscale=[[0, "#F1EADB"], [0.42, CIEL], [0.7, OCRE], [1, BRIQUE]],
                                        marker_line_color=CREME, marker_line_width=0.6, customdata=TAB_R[["niveau", "jauge_centrale_pct"]],
                                        hovertemplate="<b>%{location}</b><br>%{customdata[0]}<br>Borne haute : %{z:.0f} % du pic<extra></extra>",
                                        colorbar=dict(title=dict(text="% du pic", font=dict(size=11)), thickness=10, len=0.55, x=0.95, outlinewidth=0)))
        st.plotly_chart(mise_en_forme(geo(carte, not NATIONAL), 520, legende=False), width="stretch", config={"displayModeBar": False, "scrollZoom": False})
    with c2:
        section("Où agir d'abord", "Borne haute à 2 semaines, en % du pic de l'an dernier. Cliquez pour ouvrir la fiche.")
        top = TAB_R.sort_values("jauge_haute_pct", ascending=False).head(12)
        st.pills("Départements", [f"{z} · {j:.0f} %" for z, j in zip(top.zone, top.jauge_haute_pct)], key="pick_carte",
                 on_change=ouvrir, args=("pick_carte",), label_visibility="collapsed")
        html(f"""<div class="legende" style="margin-top:1rem"><span><i style="background:{BRIQUE}"></i>Alerte : agir</span>
        <span><i style="background:{OCRE}"></i>Pré-alerte : préparer</span><span><i style="background:{SAUGE}"></i>Sous le seuil</span></div>""")
        html("".join(f"""<div style="display:flex;justify-content:space-between;padding:7px 0;border-bottom:1px solid {LIGNE};font-size:0.88rem">
            <span>{z}</span>{pastille(n)}</div>""" for z, n in zip(top.zone.head(5), top.niveau.head(5))))

with o2:
    f1, f2, f3 = st.columns([1.2, 1.2, 1])
    choix = f1.multiselect("Niveau à 3 semaines", ["Alerte", "Pré-alerte", "Sous le seuil"], default=["Alerte", "Pré-alerte"])
    cherche = f2.text_input("Rechercher", "", placeholder="Nom du département")
    mini = f3.slider("Borne haute minimale (% du pic)", 0, 150, 0, 10)
    t = TAB_R[TAB_R.niveau.isin(choix) & (TAB_R.jauge_haute_pct >= mini)]
    if cherche:
        t = t[t.zone.str.contains(cherche, case=False)]
    vue = pd.DataFrame({"Département": t.zone, "Niveau": t.niveau, "Aujourd'hui": t.dernier, "Dans 2 sem.": t.q50,
                        "Borne haute": t.q90_corrige, "Centrale (% du pic)": t.jauge_centrale_pct, "Borne haute (% du pic)": t.jauge_haute_pct}).reset_index(drop=True)
    conf = {c: st.column_config.NumberColumn(format="%.0f") for c in ["Aujourd'hui", "Dans 2 sem.", "Borne haute"]}
    conf.update({c: st.column_config.ProgressColumn(format="%.0f %%", min_value=0, max_value=150) for c in ["Centrale (% du pic)", "Borne haute (% du pic)"]})
    sel = st.dataframe(vue, width="stretch", hide_index=True, height=min(520, 38 + 35 * max(len(vue), 1)), on_select="rerun",
                       selection_mode="single-row", key="liste", column_config=conf)
    lignes = list(sel.selection.rows) if sel is not None else []
    if lignes:
        z = vue.iloc[lignes[0]]["Département"]
        if st.session_state.get("derniere_ligne") != z:
            st.session_state["derniere_ligne"] = z
            st.session_state["fiche_a_ouvrir"] = z
    else:
        st.session_state["derniere_ligne"] = None
    d1, d2 = st.columns([1, 3])
    d1.download_button("Exporter en CSV", vue.to_csv(index=False, sep=";").encode("utf-8-sig"), file_name=f"ogur_{DATE_PREV.strftime('%Y%m%d')}.csv", mime="text/csv")
    d2.caption(f"{len(vue)} / {len(TAB_R)} départements · cliquez une ligne pour la fiche · `vague.tableau` en {MS_TAB:.0f} ms")

with o3:
    html("".join(["""<div class="grille g5">"""] + [f"""<div class="carte"><div class="etape-num">{i}</div><div class="libelle">{a}</div><div class="detail">{b}</div></div>"""
                  for i, (a, b) in enumerate([("Prévoir", "Timestral-209M"), ("Interroger", "SQL en lecture seule"), ("Se relire", "bilan et refus passés"),
                                              ("Critiquer", "peut bloquer un plan"), ("Rédiger", "en attente de validation")], 1)] + ["</div>"]))
    if not NATIONAL:
        html(f'<div class="note">Vue {REGION} : seuls les plans de vos {len(ZONES)} départements sont affichés et validés ici.</div>')
    if st.button("Analyser la semaine et proposer les plans  →"):
        import orchestrateur
        with st.spinner("Les agents travaillent (environ une minute)..."):
            out = orchestrateur.lancer()
            orchestrateur.lf.flush()
        try:
            out["url"] = orchestrateur.lf.get_trace_url(trace_id=out["trace_id"])
        except Exception:
            out["url"] = ""
        st.session_state["run"] = out
    if "run" in st.session_state:
        o = st.session_state["run"]
        r1, r2, r3 = st.columns(3)
        r1.metric("Plans proposés", len(o["plans"])); r2.metric("Durée", f"{o['duree_s']:.0f} s"); r3.metric("Coût", f"{o['cout_usd']:.3f} $")
        with st.container(border=True):
            st.markdown(o["synthese"])
        with st.expander("Raisonnement complet : plan, retours relus, prévision, SQL"):
            st.markdown("\n".join(f"- {e}" for e in o.get("plan", [])))
            if o.get("retours"):
                st.dataframe(pd.DataFrame(o["retours"]), width="stretch", hide_index=True)
            if o.get("prevision"):
                st.json(o["prevision"], expanded=False)
            for q in o.get("requetes", []):
                st.code(q["sql"], language="sql")
            if o.get("plans"):
                st.dataframe(pd.DataFrame([dict(Département=p["zone"], Niveau=p["niveau"], Fourchette=p.get("fourchette", ""),
                                                **{"Chiffres vérifiés": p.get("chiffres_verifies")}) for p in o["plans"]]), width="stretch", hide_index=True)
        if o.get("url"):
            st.markdown(f"[Trace Langfuse →]({o['url']})")

    try:
        dec = db.lister_decisions()
    except Exception:
        dec = pd.DataFrame()
    if len(dec):
        dec = dec[dec.zone.isin(ZONES)]
    attente = dec[dec.statut == "en_attente"].drop_duplicates("zone") if len(dec) and "statut" in dec else pd.DataFrame()
    section(f"À valider ({len(attente)})")
    for _, r in attente.iterrows():
        p = json.loads(r.plan)
        with st.expander(f"{r.zone}  ·  {r.niveau_reponse}"):
            a, b = st.columns([1.4, 1])
            with a:
                html(rendre_actions(p.get("actions")))
                with st.popover("Pourquoi ce plan ?"):
                    st.write(p["justification"])
            with b:
                st.info(p["message_directeurs"])
                if "chiffres_verifies" in p:
                    st.progress(min(1.0, float(p["chiffres_verifies"])), text=f"Chiffres vérifiés : {100 * p['chiffres_verifies']:.0f} %")
            motif = st.text_input("Commentaire (relu par l'agent au prochain run)", key="m" + str(r.id))
            b1, b2, _ = st.columns([1, 1, 3])
            for ok, lib, col in [(True, "Valider et envoyer", b1), (False, "Refuser", b2)]:
                if col.button(lib, key=("v" if ok else "r") + str(r.id)):
                    from agent import valider
                    db.maj_statut(str(r.id), "valide" if ok else "refuse", VALIDEUR)
                    db.enregistrer_retour(str(r.id), r.zone, r.niveau_reponse, "valide" if ok else "refuse", motif, VALIDEUR, r.langfuse_trace_id)
                    valider(str(r.id), r.langfuse_trace_id, VALIDEUR, ok, motif)
                    st.toast("Validé, envoi simulé." if ok else "Refusé : l'agent relira le motif.", icon="✅" if ok else "↩️")
    section("Compte rendu terrain", "Ce qui s'est vraiment passé après un plan. L'agent relit ces retours avant chaque nouvelle décision.")
    valides = dec[dec.statut == "valide"].drop_duplicates("zone") if len(dec) and "statut" in dec else pd.DataFrame()
    options = [f"{r.zone} · {r.niveau_reponse} · {pd.Timestamp(r.ts).strftime('%d/%m')}" for _, r in valides.iterrows()] or ["Aucun plan validé"]
    with st.form("compte_rendu", clear_on_submit=True, border=True):
        c1, c2, c3 = st.columns([1.6, 1, 1])
        choix_plan = c1.selectbox("Plan concerné", options)
        realise = c2.segmented_control("Actions réalisées", ["Toutes", "En partie", "Aucune"], default="Toutes")
        vague = c3.segmented_control("La vague est arrivée ?", ["Oui", "Pas encore", "Non"], default="Oui")
        texte = st.text_area("Compte rendu", placeholder="Ex. : 12 lits ouverts au CH de Melun, urgences saturées dès mardi, renforts arrivés trop tard...")
        envoye = st.form_submit_button("Envoyer à l'agent  →")
    if envoye:
        if not len(valides):
            st.warning("Validez d'abord un plan.")
        elif not texte.strip():
            st.warning("Écrivez le compte rendu.")
        else:
            r = valides.iloc[options.index(choix_plan)]
            contenu = f"Actions réalisées : {realise} · Vague arrivée : {vague} · {texte.strip()}"
            db.enregistrer_retour(str(r.id), r.zone, r.niveau_reponse, "compte_rendu", contenu, VALIDEUR, r.langfuse_trace_id)
            try:
                from agent import lf
                if r.langfuse_trace_id:
                    lf.create_score(trace_id=r.langfuse_trace_id, name="compte_rendu_terrain",
                                    value={"Toutes": 1.0, "En partie": 0.5, "Aucune": 0.0}.get(realise, 0.5), comment=contenu)
                    lf.flush()
            except Exception:
                pass
            st.toast(f"Compte rendu envoyé pour {r.zone} : l'agent le relira au prochain run.", icon="📨")
    try:
        retours = pd.DataFrame(db.retours_humains(n=8))
        if len(retours):
            with st.expander(f"Ce que l'agent relira au prochain run ({len(retours)})"):
                st.dataframe(retours.rename(columns={"ts": "Date", "zone": "Département", "niveau_reponse": "Niveau", "decision": "Type", "motif": "Contenu"}),
                             width="stretch", hide_index=True)
    except Exception:
        pass

    if len(dec):
        with st.expander("Journal des décisions"):
            st.dataframe(dec[["ts", "zone", "niveau_reponse", "statut", "valide_par"]].rename(
                columns={"ts": "Date", "zone": "Département", "niveau_reponse": "Niveau", "statut": "Statut", "valide_par": "Validé par"}),
                width="stretch", hide_index=True)

with o4:
    v, ms = verdicts_saison("2025-2026")
    v = v.copy()
    semaines = sorted(v.date_prevision.unique())
    v["etat"] = np.select([v.dernier >= v.seuil, v.decision_modele == "alerte", v.decision_modele == "pre_alerte"], [3, 2, 1], 0)
    v["etat_txt"] = v.etat.map({0: "Calme", 1: "Pré-alerte OGUR", 2: "Alerte OGUR", 3: "Vague en cours"})
    v["verdict_txt"] = v.verdict_modele.map({"bonne_alerte": "alerte confirmée 3 sem. après", "fausse_alerte": "fausse alerte", "ratee": "vague ratée",
                                             "calme_correct": "calme, à raison", "en_vague": "déjà en vague", "en_attente": "en attente"}).fillna("")
    echelle = [[0, SABLE], [1 / 6, SABLE], [1 / 6, OCRE], [0.5, OCRE], [0.5, BRIQUE], [5 / 6, BRIQUE], [5 / 6, NAVY], [1, NAVY]]
    cum = v.assign(sc=v.verdict_modele == "bonne_alerte", sf=v.verdict_modele == "fausse_alerte", sr=v.verdict_modele == "ratee",
                   nc=v.verdict_naif == "bonne_alerte", nf=v.verdict_naif == "fausse_alerte", nr=v.verdict_naif == "ratee"
                   ).groupby("date_prevision")[["sc", "sf", "sr", "nc", "nf", "nr"]].sum().cumsum()

    def titre(s):
        c = cum.loc[s]
        return (f"<b>Semaine du {pd.Timestamp(s).strftime('%d/%m/%Y')}</b>   ·   OGUR : {int(c.sc)} confirmées, {int(c.sf)} fausses, {int(c.sr)} ratées"
                f"   ·   Naïf : {int(c.nc)}, {int(c.nf)}, {int(c.nr)}")

    def trace(s):
        w = v[v.date_prevision == s]
        return go.Choropleth(geojson=GEOJSON, featureidkey="properties.nom", locations=w.zone, z=w.etat, zmin=0, zmax=3, colorscale=echelle,
                             showscale=False, marker_line_color=CREME, marker_line_width=0.6, customdata=w[["etat_txt", "verdict_txt"]],
                             hovertemplate="<b>%{location}</b><br>%{customdata[0]}<br>%{customdata[1]}<extra></extra>")

    section("Rejouez l'hiver 2025-26", "Appuyez sur lecture : chaque lundi, OGUR décide ; trois semaines plus tard, la réalité juge. Rien n'est appris sur cette saison.")
    html(f"""<div class="legende"><span><i style="background:{SABLE}"></i>Calme</span><span><i style="background:{OCRE}"></i>Pré-alerte OGUR</span>
    <span><i style="background:{BRIQUE}"></i>Alerte OGUR</span><span><i style="background:{NAVY}"></i>Vague réellement en cours</span></div>""")
    rejeu = go.Figure(data=[trace(semaines[0])], frames=[go.Frame(data=[trace(s)], name=str(i), layout=dict(title_text=titre(s))) for i, s in enumerate(semaines)])
    rejeu.update_layout(title=dict(text=titre(semaines[0]), x=0, font=dict(size=13)),
                        updatemenus=[dict(type="buttons", direction="left", x=0, y=-0.02, xanchor="left", yanchor="top", pad=dict(r=10, t=10),
                                          bgcolor=CARTE, bordercolor=LIGNE, font=dict(color=NAVY),
                                          buttons=[dict(label="▶  Lecture", method="animate", args=[None, dict(frame=dict(duration=700, redraw=True), transition=dict(duration=0), fromcurrent=True)]),
                                                   dict(label="❚❚", method="animate", args=[[None], dict(mode="immediate", frame=dict(duration=0, redraw=False))])])],
                        sliders=[dict(active=0, x=0.16, len=0.84, y=-0.02, yanchor="top", pad=dict(t=10), bgcolor=SABLE, activebgcolor=NAVY, bordercolor=LIGNE,
                                      currentvalue=dict(visible=False), font=dict(color=GRIS, size=10),
                                      steps=[dict(label=pd.Timestamp(s).strftime("%d/%m"), method="animate",
                                                  args=[[str(i)], dict(mode="immediate", frame=dict(duration=0, redraw=True), transition=dict(duration=0))])
                                             for i, s in enumerate(semaines)])])
    mise_en_forme(geo(rejeu), 620, legende=False).update_layout(margin=dict(l=8, r=8, t=50, b=70))
    st.plotly_chart(rejeu, width="stretch", config={"displayModeBar": False, "scrollZoom": False})
    st.caption(f"{len(v)} verdicts calculés par ClickHouse en {ms:.0f} ms (`vague.verdicts`).")

    if len(BS):
        section("Saison après saison")
        f = go.Figure()
        for col, nom, c in [("conf", "confirmées", NAVY), ("faux", "fausses alertes", OCRE), ("rate", "ratées", BRIQUE)]:
            f.add_bar(x=BS.saison, y=BS[f"sys_{col}"], name=f"OGUR · {nom}", marker_color=c, offsetgroup=col)
            f.add_bar(x=BS.saison, y=BS[f"nai_{col}"], name=f"Naïf · {nom}", marker_color=c, opacity=0.3, offsetgroup=col + "n")
        f.update_layout(barmode="group", bargap=0.25)
        st.plotly_chart(mise_en_forme(f, 330), width="stretch", config={"displayModeBar": False})

    fj = os.path.join(ICI, "rejeu_agent.json")
    J = json.load(open(fj, encoding="utf-8")) if os.path.exists(fj) else []
    dispo = sorted({j["semaine"] for j in J})
    if dispo:
        section("L'agent face à la réalité")
        sem = st.segmented_control("Semaine", dispo, default=dispo[0], format_func=lambda x: pd.Timestamp(x).strftime("%d/%m/%Y"), label_visibility="collapsed")
        plans = [j for j in J if j.get("semaine") == sem and "zone" in j]
        synth = [j for j in J if j.get("semaine") == sem and "synthese" in j]
        if plans:
            html('<div class="carte">' + "".join(f"""<div style="display:flex;justify-content:space-between;align-items:center;padding:9px 0;border-bottom:1px solid {LIGNE}">
                <span><b>{p['zone']}</b> <span class="note">· {p['niveau']}</span></span>{pastille_verdict(p['verdict'])}</div>""" for p in plans) + "</div>")
            ok = sum(p["verdict"] == "confirmee" for p in plans); jug = sum(p["verdict"] in ("confirmee", "fausse_alerte") for p in plans)
            html(f'<div class="note" style="margin-top:0.5rem">{ok} confirmé(s) sur {jug} jugé(s) · verdicts envoyés à Langfuse</div>')
            if synth:
                with st.popover("Lire la synthèse de l'agent"):
                    st.markdown(synth[0]["synthese"])

with o5:
    html(f"""<div class="grille g4">
      <div class="carte"><div class="surtitre">Données</div><div class="libelle">ClickHouse</div><div class="detail">Ingestion automatique, logique de décision 100 % SQL</div></div>
      <div class="carte"><div class="surtitre">Prévision</div><div class="libelle">Timestral-209M</div><div class="detail">21 quantiles, SOS Médecins et vacances</div></div>
      <div class="carte"><div class="surtitre">Décision</div><div class="libelle">Mistral Large 4</div><div class="detail">Agents, validation humaine obligatoire</div></div>
      <div class="carte"><div class="surtitre">Contrôle</div><div class="libelle">Langfuse</div><div class="detail">Traces, validations et verdicts en scores</div></div>
    </div>""")
    try:
        fb = fiabilite()
        p1, p2 = st.columns(2)
        with p1:
            section("Erreur en moins vs naïf")
            f = go.Figure()
            for h, c in zip(sorted(fb.horizon.unique()), [CIEL, BLEU, NAVY, GRIS]):
                s = fb[fb.horizon == h]
                f.add_bar(x=s.saison, y=s.gain_vs_naif_pct, name=f"{h} sem.", marker_color=c)
            f.update_layout(barmode="group", yaxis_ticksuffix=" %")
            st.plotly_chart(mise_en_forme(f, 300), width="stretch", config={"displayModeBar": False})
        with p2:
            section("Semaines sous la borne haute")
            f = go.Figure()
            for h, c in zip(sorted(fb.horizon.unique()), [CIEL, BLEU, NAVY, GRIS]):
                s = fb[fb.horizon == h]
                f.add_scatter(x=s.saison, y=s.sous_q90_corrige_pct, name=f"{h} sem.", line=dict(color=c, width=2), mode="lines+markers")
            f.add_hline(y=90, line_dash="dash", line_color=GRIS)
            f.update_layout(yaxis_ticksuffix=" %")
            st.plotly_chart(mise_en_forme(f, 300), width="stretch", config={"displayModeBar": False})
    except Exception as e:
        st.caption(f"Fiabilité indisponible : {e}")
    with st.expander("Limites connues"):
        st.markdown("- Données consolidées après coup : le backtest ne rejoue pas exactement ce qui était publié chaque lundi.\n"
                    "- Pas de données par hôpital : la répartition dans un département n'est pas prévue.\n"
                    "- 2023-24 calibrée sur une seule saison : plus prudente.\n"
                    "- Une version q90 (44 % de fausses alertes) a été abandonnée.")

if st.session_state.get("fiche_a_ouvrir"):
    fiche(st.session_state.pop("fiche_a_ouvrir").split(" · ")[0])
