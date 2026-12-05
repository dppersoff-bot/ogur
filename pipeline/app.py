import os, json, time, numpy as np, pandas as pd, streamlit as st, plotly.graph_objects as go
from html import escape
import db
from regions import REGIONS, REGION_DE
from textes import T, FORMAT_DATE, FORMAT_DATE_COURT

st.set_page_config(page_title=T["titre_page"], page_icon="〰", layout="wide", initial_sidebar_state="collapsed")
ICI = os.path.dirname(__file__)
K = json.load(open(os.path.join(ICI, "chiffres_cles.json"), encoding="utf-8"))

NAVY, BLEU, CREME, CARTE, LIGNE, GRIS = "#14213D", "#1F3A68", "#FBF8F1", "#FFFDF8", "#E7DFCF", "#8C8578"
BRIQUE, OCRE, SAUGE, CIEL, SABLE = "#B4442E", "#C98A2B", "#6B8F71", "#A9BCD6", "#ECE4D4"
GEOJSON_URL = "https://raw.githubusercontent.com/gregoiredavid/france-geojson/master/departements-version-simplifiee.geojson"


@st.cache_resource(show_spinner=False)
def charger_geojson():
    """Contours des departements en local (Wi-Fi du lieu peu fiable) ; l'URL ne sert qu'en secours."""
    try:
        with open(os.path.join(os.path.dirname(__file__), "assets", "departements.geojson"), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return GEOJSON_URL


GEOJSON = charger_geojson()
COUL_NIVEAU = {"alerte": BRIQUE, "pre_alerte": OCRE, "sous_seuil": SAUGE}
VERDICTS = T["verdict_plan"]
CLES = T["cles_action"]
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
    return f'<span class="pastille" style="background:{COUL_NIVEAU.get(niveau, GRIS)}">{T["niveau"].get(niveau, niveau)}</span>'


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
            reste = " · ".join(f"{escape(CLES.get(str(k), str(k).capitalize()))}: {escape(str(v))}" for k, v in a.items() if str(v) != titre and v not in (None, ""))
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
    return x if x in ("alerte", "pre_alerte") else "sous_seuil"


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
    st.error(T["erreur_clickhouse"].format(e=e))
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
SAISON_REJEU = DERNIERE.saison if DERNIERE is not None else f"{AN - 1}-{AN}"   # derniere saison complete, jamais en dur
SAISON_COURT = SAISON_REJEU[:5] + SAISON_REJEU[-2:]                              # 2025-2026 -> 2025-26
TAB["region"] = TAB.zone.map(REGION_DE)
_, choix_col = st.columns([3, 1])
REGION = choix_col.selectbox(T["vue_libelle"], [""] + list(REGIONS), key="region", label_visibility="collapsed",
                             format_func=lambda r: T["vue_ars"].format(r=r) if r else T["vue_nationale"])
NATIONAL = REGION == ""
ZONES = set(TAB.zone) if NATIONAL else set(REGIONS[REGION])
NOM_VUE = T["vue_nationale"] if NATIONAL else T["vue_ars"].format(r=REGION)
TAB_R = TAB[TAB.zone.isin(ZONES)]
VALIDEUR = "Cellule nationale" if NATIONAL else f"ARS {REGION}"
NB = TAB_R.niveau.value_counts()
BAISSE_RATEES = 100 * (1 - DERNIERE.sys_rate / DERNIERE.nai_rate) if DERNIERE is not None and DERNIERE.nai_rate else 0
RATIO_FAUSSES = N1["pct_fausses"] / AL["pct_fausses"] if AL["pct_fausses"] else 0


@st.dialog(T["fiche_titre"], width="large")
def fiche(zone):
    r = TAB[TAB.zone == zone].iloc[0]
    html(f"""<div style="display:flex;align-items:baseline;gap:12px"><span style="font-family:'Source Serif 4',Georgia,serif;font-size:1.9rem;font-weight:600">{zone}</span>{pastille(r.niveau)}</div>
    <div class="grille g4">
      <div class="carte"><div class="surtitre">{T["fiche_borne"]}</div><div class="chiffre">{r.jauge_haute_pct:.0f}%</div><div class="detail">{T["fiche_borne_d"]}</div></div>
      <div class="carte"><div class="surtitre">{T["fiche_centrale"]}</div><div class="chiffre">{r.q50:.0f}</div><div class="detail">{T["fiche_centrale_d"].format(v=f"{r.dernier:.0f}")}</div></div>
      <div class="carte"><div class="surtitre">{T["fiche_seuil"]}</div><div class="chiffre">{r.pic_saison_precedente / 2:.0f}</div><div class="detail">{T["fiche_seuil_d"]}</div></div>
      <div class="carte"><div class="surtitre">{T["fiche_tendance"]}</div><div class="chiffre">{'↗' if r.q50 > r.dernier else '↘'} {100 * (r.q50 / r.dernier - 1) if r.dernier else 0:+.0f}%</div><div class="detail">{T["fiche_tendance_d"]}</div></div>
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
                        line=dict(color=BLEU, dash="dot", width=2), name=T["serie_prevision"], showlegend=k == 0, legendgroup="p")
        fig.add_scatter(x=g.date_cible, y=g.reel, name=T["serie_observe"], mode="lines", line=dict(color=NAVY, width=2.5), showlegend=k == 0, legendgroup="o")
        fig.add_scatter(x=g.date_cible, y=g.seuil_alerte, name=T["serie_seuil"], mode="lines", line=dict(color=BRIQUE, width=1.2, dash="dash"), showlegend=k == 0, legendgroup="s")
    fig.update_layout(hovermode="x unified")
    st.plotly_chart(mise_en_forme(fig, 320), width="stretch", config={"displayModeBar": False})
    try:
        bz = bilan_zone(zone)
        tot = bz.sum(numeric_only=True)
        c1, c2 = st.columns(2)
        c1.metric(T["fiche_confirmees"], int(tot.confirmees), delta=T["vs_naif"].format(d=int(tot.confirmees - tot.naif_confirmees)))
        c2.metric(T["fiche_erreurs"], int(tot.fausses + tot.ratees),
                  delta=T["vs_naif"].format(d=int(tot.fausses + tot.ratees - tot.naif_fausses - tot.naif_ratees)), delta_color="inverse")
    except Exception:
        pass


def ouvrir(cle):
    st.session_state["fiche_a_ouvrir"] = st.session_state[cle]
    st.session_state[cle] = None


compteurs = "".join(f"""<div class="kpi"><div class="kpi-n" style="color:{c}" data-n="{n}">0</div><div class="kpi-l">{l}</div></div>"""
                    for n, l, c in [(NB.get("alerte", 0), T["kpi_alerte"], BRIQUE), (NB.get("pre_alerte", 0), T["kpi_pre_alerte"], OCRE), (NB.get("sous_seuil", 0), T["kpi_sous_seuil"], SAUGE)])
gains = "".join(f"""<div class="gain"><div class="gain-n" data-n="{n}" data-pre="{pre}" data-suf="{suf}">{pre}0{suf}</div><div class="gain-l">{l}</div><div class="gain-c">{c}</div></div>"""
                for n, pre, suf, l, c in [(PA["avance_med"], "", T["suffixe_jours"], T["gain_avance"], T["gain_avance_c"].format(p=PA["pct14"])),
                                          (round(RATIO_FAUSSES), "", "×", T["gain_fausses"], T["gain_fausses_c"].format(a=f"{AL['pct_fausses']:.0f}", b=f"{N1['pct_fausses']:.0f}")),
                                          (round(BAISSE_RATEES), "−", "%", T["gain_ratees"], T["gain_ratees_c"].format(
                                              a=int(DERNIERE.sys_rate) if DERNIERE is not None else 0, b=int(DERNIERE.nai_rate) if DERNIERE is not None else 0, s=SAISON_COURT)),
                                          (round(GAIN_H2), "−", "%", T["gain_erreur"], T["gain_erreur_c"])])
st.iframe(f"""<!DOCTYPE html>
<style>
{POLICES}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ overflow: hidden; }}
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
@media (max-width: 1000px) {{ .haut {{ flex-direction: column; gap: 20px; }} .gains {{ grid-template-columns: repeat(2, 1fr); }} }}
@media (max-width: 520px) {{ .hero {{ padding: 24px; }} .kpis {{ flex-wrap: wrap; }} .gains {{ grid-template-columns: 1fr; }} .nom {{ font-size: 2.6rem; }} }}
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
      <div class="accroche">{T["accroche"]}</div>
      <div class="direct"><span class="point"></span>{T['direct']} · {T['france'] if NATIONAL else NOM_VUE} · {T['nb_dep'].format(n=len(TAB_R))} · {T['donnees_du'].format(d=DATE_PREV.strftime(FORMAT_DATE))}</div>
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
""", height="content")

o1, o2, o3, o4, o5 = st.tabs(T["onglets"])

with o1:
    c1, c2 = st.columns([1.25, 1])
    with c1:
        carte = go.Figure(go.Choropleth(geojson=GEOJSON, featureidkey="properties.nom", locations=TAB_R.zone, z=TAB_R.jauge_haute_pct,
                                        zmin=0, zmax=120, colorscale=[[0, "#F1EADB"], [0.42, CIEL], [0.7, OCRE], [1, BRIQUE]],
                                        marker_line_color=CREME, marker_line_width=0.6, customdata=np.c_[TAB_R.niveau.map(T["niveau"]), TAB_R.jauge_centrale_pct],
                                        hovertemplate=T["carte_survol"],
                                        colorbar=dict(title=dict(text=T["carte_echelle"], font=dict(size=11)), thickness=10, len=0.55, x=0.95, outlinewidth=0)))
        st.plotly_chart(mise_en_forme(geo(carte, not NATIONAL), 520, legende=False), width="stretch", config={"displayModeBar": False, "scrollZoom": False})
    with c2:
        section(T["ou_agir"], T["ou_agir_s"])
        top = TAB_R.sort_values("jauge_haute_pct", ascending=False).head(12)
        st.pills(T["departements"], [f"{z} · {j:.0f}%" for z, j in zip(top.zone, top.jauge_haute_pct)], key="pick_carte",
                 on_change=ouvrir, args=("pick_carte",), label_visibility="collapsed")
        html('<div class="legende" style="margin-top:1rem">' + "".join(f'<span><i style="background:{COUL_NIVEAU[k]}"></i>{T["niveau_action"][k]}</span>'
                                                               for k in COUL_NIVEAU) + "</div>")
        html("".join(f"""<div style="display:flex;justify-content:space-between;padding:7px 0;border-bottom:1px solid {LIGNE};font-size:0.88rem">
            <span>{z}</span>{pastille(n)}</div>""" for z, n in zip(top.zone.head(5), top.niveau.head(5))))

with o2:
    f1, f2, f3 = st.columns([1.2, 1.2, 1])
    choix = f1.multiselect(T["filtre_niveau"], list(COUL_NIVEAU), default=["alerte", "pre_alerte"], format_func=T["niveau"].get)
    cherche = f2.text_input(T["filtre_cherche"], "", placeholder=T["filtre_cherche_p"])
    mini = f3.slider(T["filtre_mini"], 0, 150, 0, 10)
    t = TAB_R[TAB_R.niveau.isin(choix) & (TAB_R.jauge_haute_pct >= mini)]
    if cherche:
        t = t[t.zone.str.contains(cherche, case=False)]
    vue = pd.DataFrame({T["col_dep"]: t.zone, T["col_niveau"]: t.niveau.map(T["niveau"]), T["col_auj"]: t.dernier, T["col_2sem"]: t.q50,
                        T["col_borne"]: t.q90_corrige, T["col_centrale_pct"]: t.jauge_centrale_pct, T["col_borne_pct"]: t.jauge_haute_pct}).reset_index(drop=True)
    conf = {c: st.column_config.NumberColumn(format="%.0f") for c in [T["col_auj"], T["col_2sem"], T["col_borne"]]}
    conf.update({c: st.column_config.ProgressColumn(format="%.0f%%", min_value=0, max_value=150) for c in [T["col_centrale_pct"], T["col_borne_pct"]]})
    sel = st.dataframe(vue, width="stretch", hide_index=True, height=min(520, 38 + 35 * max(len(vue), 1)), on_select="rerun",
                       selection_mode="single-row", key="liste", column_config=conf)
    lignes = list(sel.selection.rows) if sel is not None else []
    if lignes:
        z = vue.iloc[lignes[0]][T["col_dep"]]
        if st.session_state.get("derniere_ligne") != z:
            st.session_state["derniere_ligne"] = z
            st.session_state["fiche_a_ouvrir"] = z
    else:
        st.session_state["derniere_ligne"] = None
    d1, d2 = st.columns([1, 3])
    d1.download_button(T["export"], vue.to_csv(index=False).encode("utf-8-sig"), file_name=T["export_nom"].format(d=DATE_PREV.strftime("%Y%m%d")), mime="text/csv")
    d2.caption(T["liste_note"].format(n=len(vue), t=len(TAB_R)) + f" · `vague.tableau` {MS_TAB:.0f} ms")

with o3:
    html("".join(["""<div class="grille g5">"""] + [f"""<div class="carte"><div class="etape-num">{i}</div><div class="libelle">{a}</div><div class="detail">{b}</div></div>"""
                  for i, (a, b) in enumerate(T["etapes"], 1)] + ["</div>"]))
    if not NATIONAL:
        html(f'<div class="note">{T["vue_ars_note"].format(r=NOM_VUE, n=len(ZONES))}</div>')
    if st.button(T["lancer"]):
        import orchestrateur
        with st.spinner(T["run_cours"] + "…"):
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
        r1.metric(T["plans_proposes"], len(o["plans"])); r2.metric(T["duree"], f"{o['duree_s']:.0f} s"); r3.metric(T["cout"], f"${o['cout_usd']:.3f}")
        with st.container(border=True):
            st.markdown(o["synthese"])
        with st.expander(T["raisonnement"]):
            st.markdown("\n".join(f"- {e}" for e in o.get("plan", [])))
            if o.get("retours"):
                st.dataframe(pd.DataFrame(o["retours"]), width="stretch", hide_index=True)
            if o.get("prevision"):
                st.json(o["prevision"], expanded=False)
            for q in o.get("requetes", []):
                st.code(q["sql"], language="sql")
            if o.get("plans"):
                st.dataframe(pd.DataFrame([{T["col_dep"]: p["zone"], T["col_niveau"]: T["reponse"].get(p["niveau"], p["niveau"]), T["col_fourchette"]: p.get("fourchette", ""),
                                            T["col_chiffres"]: p.get("chiffres_verifies")} for p in o["plans"]]), width="stretch", hide_index=True)
        if o.get("url"):
            st.markdown(f"[{T['trace_langfuse']}]({o['url']})")

    try:
        dec = db.lister_decisions()
    except Exception:
        dec = pd.DataFrame()
    if len(dec):
        dec = dec[dec.zone.isin(ZONES)]
    attente = dec[dec.statut == "en_attente"].drop_duplicates("zone") if len(dec) and "statut" in dec else pd.DataFrame()
    section(T["a_valider"].format(n=len(attente)))
    for _, r in attente.iterrows():
        p = json.loads(r.plan)
        with st.expander(f"{r.zone}  ·  {T['reponse'].get(r.niveau_reponse, r.niveau_reponse)}"):
            a, b = st.columns([1.4, 1])
            with a:
                html(rendre_actions(p.get("actions")))
                with st.popover(T["pourquoi"]):
                    st.write(p["justification"])
            with b:
                st.info(p["message_directeurs"])
                if "chiffres_verifies" in p:
                    st.progress(min(1.0, float(p["chiffres_verifies"])), text=T["chiffres_verifies"].format(p=100 * p["chiffres_verifies"]))
            motif = st.text_input(T["commentaire"], key="m" + str(r.id))
            b1, b2, _ = st.columns([1, 1, 3])
            for ok, lib, col in [(True, T["valider"], b1), (False, T["refuser"], b2)]:
                if col.button(lib, key=("v" if ok else "r") + str(r.id)):
                    from agent import valider
                    db.maj_statut(str(r.id), "valide" if ok else "refuse", VALIDEUR)
                    db.enregistrer_retour(str(r.id), r.zone, r.niveau_reponse, "valide" if ok else "refuse", motif, VALIDEUR, r.langfuse_trace_id)
                    valider(str(r.id), r.langfuse_trace_id, VALIDEUR, ok, motif)
                    st.toast(T["toast_valide"] if ok else T["toast_refuse"])
    section(T["cr_titre"], T["cr_sous"])
    valides = dec[dec.statut == "valide"].drop_duplicates("zone") if len(dec) and "statut" in dec else pd.DataFrame()
    options = [f"{r.zone} · {T['reponse'].get(r.niveau_reponse, r.niveau_reponse)} · {pd.Timestamp(r.ts).strftime(FORMAT_DATE_COURT)}" for _, r in valides.iterrows()] or [T["cr_aucun"]]
    with st.form("compte_rendu", clear_on_submit=True, border=True):
        c1, c2, c3 = st.columns([1.6, 1, 1])
        choix_plan = c1.selectbox(T["cr_plan"], options)
        realise = c2.segmented_control(T["cr_realise"], T["cr_realise_o"], default=T["cr_realise_o"][0])
        vague = c3.segmented_control(T["cr_vague"], T["cr_vague_o"], default=T["cr_vague_o"][0])
        texte = st.text_area(T["cr_texte"], placeholder=T["cr_texte_p"])
        envoye = st.form_submit_button(T["cr_envoyer"])
    if envoye:
        if not len(valides):
            st.warning(T["cr_valider_avant"])
        elif not texte.strip():
            st.warning(T["cr_ecrire"])
        else:
            r = valides.iloc[options.index(choix_plan)]
            contenu = T["cr_contenu"].format(r=realise, v=vague, t=texte.strip())
            db.enregistrer_retour(str(r.id), r.zone, r.niveau_reponse, "compte_rendu", contenu, VALIDEUR, r.langfuse_trace_id)
            try:
                from agent import lf
                if r.langfuse_trace_id:
                    lf.create_score(trace_id=r.langfuse_trace_id, name="compte_rendu_terrain",
                                    value=dict(zip(T["cr_realise_o"], [1.0, 0.5, 0.0])).get(realise, 0.5), comment=contenu)
                    lf.flush()
            except Exception:
                pass
            st.toast(T["toast_cr"].format(z=r.zone))
    try:
        retours = pd.DataFrame(db.retours_humains(n=8))
        if len(retours):
            with st.expander(T["relira"].format(n=len(retours))):
                retours["niveau_reponse"] = retours.niveau_reponse.map(lambda x: T["reponse"].get(x, x))
                retours["decision"] = retours.decision.map(lambda x: T["retour"].get(x, x))
                st.dataframe(retours.rename(columns={"ts": T["col_date"], "zone": T["col_dep"], "niveau_reponse": T["col_niveau"], "decision": T["col_type"], "motif": T["col_contenu"]}),
                             width="stretch", hide_index=True)
    except Exception:
        pass

    if len(dec):
        with st.expander(T["journal"]):
            j = dec[["ts", "zone", "niveau_reponse", "statut", "valide_par"]].copy()
            j["niveau_reponse"] = j.niveau_reponse.map(lambda x: T["reponse"].get(x, x)); j["statut"] = j.statut.map(lambda x: T["statut"].get(x, x))
            st.dataframe(j.rename(
                columns={"ts": T["col_date"], "zone": T["col_dep"], "niveau_reponse": T["col_niveau"], "statut": T["col_statut"], "valide_par": T["col_valide_par"]}),
                width="stretch", hide_index=True)

with o4:
    try:
        v, ms = verdicts_saison(SAISON_REJEU)
        v = v.copy()
    except Exception:
        v, ms = pd.DataFrame(columns=["date_prevision", "zone", "dernier", "seuil", "decision_modele", "verdict_modele", "verdict_naif"]), 0
    semaines = sorted(v.date_prevision.unique())
    v["etat"] = np.select([v.dernier >= v.seuil, v.decision_modele == "alerte", v.decision_modele == "pre_alerte"], [3, 2, 1], 0)
    v["etat_txt"] = v.etat.map(T["etat"])
    v["verdict_txt"] = v.verdict_modele.map(T["verdict_rejeu"]).fillna("")
    echelle = [[0, SABLE], [1 / 6, SABLE], [1 / 6, OCRE], [0.5, OCRE], [0.5, BRIQUE], [5 / 6, BRIQUE], [5 / 6, NAVY], [1, NAVY]]
    cum = v.assign(sc=v.verdict_modele == "bonne_alerte", sf=v.verdict_modele == "fausse_alerte", sr=v.verdict_modele == "ratee",
                   nc=v.verdict_naif == "bonne_alerte", nf=v.verdict_naif == "fausse_alerte", nr=v.verdict_naif == "ratee"
                   ).groupby("date_prevision")[["sc", "sf", "sr", "nc", "nf", "nr"]].sum().cumsum()

    def titre(s):
        c = cum.loc[s]
        return T["rejeu_semaine"].format(d=pd.Timestamp(s).strftime(FORMAT_DATE), a=int(c.sc), b=int(c.sf), c=int(c.sr), x=int(c.nc), y=int(c.nf), z=int(c.nr))

    def trace(s, complet=False):
        w = v[v.date_prevision == s]
        if not complet:   # les frames ne portent que les valeurs : les contours restent ceux de la premiere trace
            return go.Choropleth(locations=w.zone, z=w.etat, customdata=w[["etat_txt", "verdict_txt"]])
        return go.Choropleth(geojson=GEOJSON, featureidkey="properties.nom", locations=w.zone, z=w.etat, zmin=0, zmax=3, colorscale=echelle,
                             showscale=False, marker_line_color=CREME, marker_line_width=0.6, customdata=w[["etat_txt", "verdict_txt"]],
                             hovertemplate="<b>%{location}</b><br>%{customdata[0]}<br>%{customdata[1]}<extra></extra>")

    section(T["rejeu_titre"].format(s=SAISON_COURT), T["rejeu_sous"])
    html('<div class="legende">' + "".join(f'<span><i style="background:{c}"></i>{T["etat_legende"][k]}</span>'
                                           for k, c in enumerate([SABLE, OCRE, BRIQUE, NAVY])) + "</div>")
    if semaines:
        rejeu = go.Figure(data=[trace(semaines[0], complet=True)], frames=[go.Frame(data=[trace(s)], name=str(i), layout=dict(title_text=titre(s))) for i, s in enumerate(semaines)])
        rejeu.update_layout(title=dict(text=titre(semaines[0]), x=0, font=dict(size=13)),
                            updatemenus=[dict(type="buttons", direction="left", x=0, y=-0.02, xanchor="left", yanchor="top", pad=dict(r=10, t=10),
                                              bgcolor=CARTE, bordercolor=LIGNE, font=dict(color=NAVY),
                                              buttons=[dict(label=T["lecture"], method="animate", args=[None, dict(frame=dict(duration=700, redraw=True), transition=dict(duration=0), fromcurrent=True)]),
                                                       dict(label=T["pause"], method="animate", args=[[None], dict(mode="immediate", frame=dict(duration=0, redraw=False))])])],
                            sliders=[dict(active=0, x=0.16, len=0.84, y=-0.02, yanchor="top", pad=dict(t=10), bgcolor=SABLE, activebgcolor=NAVY, bordercolor=LIGNE,
                                          currentvalue=dict(visible=False), font=dict(color=GRIS, size=10),
                                          steps=[dict(label=pd.Timestamp(s).strftime(FORMAT_DATE_COURT), method="animate",
                                                      args=[[str(i)], dict(mode="immediate", frame=dict(duration=0, redraw=True), transition=dict(duration=0))])
                                                 for i, s in enumerate(semaines)])])
        mise_en_forme(geo(rejeu), 620, legende=False).update_layout(margin=dict(l=8, r=8, t=50, b=70))
        st.plotly_chart(rejeu, width="stretch", config={"displayModeBar": False, "scrollZoom": False})
        st.caption(f"{len(v)} verdicts · `vague.verdicts` {ms:.0f} ms")
    else:
        st.info(T["rejeu_vide"].format(s=SAISON_COURT))

    if len(BS):
        section(T["saison_titre"])
        f = go.Figure()
        for col, c in [("conf", NAVY), ("faux", OCRE), ("rate", BRIQUE)]:
            nom = T["series_saison"][col]
            f.add_bar(x=BS.saison, y=BS[f"sys_{col}"], name=T["serie_ogur"].format(n=nom), marker_color=c, offsetgroup=col, hovertemplate=T["survol_barre"])
            f.add_bar(x=BS.saison, y=BS[f"nai_{col}"], name=T["serie_naif"].format(n=nom), marker_color=c, opacity=0.3, offsetgroup=col + "n", hovertemplate=T["survol_barre"])
        f.update_layout(barmode="group", bargap=0.25)
        st.plotly_chart(mise_en_forme(f, 330), width="stretch", config={"displayModeBar": False})

    fj = os.path.join(ICI, "rejeu_agent.json")
    J = json.load(open(fj, encoding="utf-8")) if os.path.exists(fj) else []
    dispo = sorted({j["semaine"] for j in J})
    if dispo:
        section(T["agent_realite"])
        sem = st.segmented_control(T["semaine"], dispo, default=dispo[0], format_func=lambda x: pd.Timestamp(x).strftime(FORMAT_DATE), label_visibility="collapsed")
        plans = [j for j in J if j.get("semaine") == sem and "zone" in j]
        synth = [j for j in J if j.get("semaine") == sem and "synthese" in j]
        if plans:
            html('<div class="carte">' + "".join(f"""<div style="display:flex;justify-content:space-between;align-items:center;padding:9px 0;border-bottom:1px solid {LIGNE}">
                <span><b>{p['zone']}</b> <span class="note">· {T['reponse'].get(p['niveau'], p['niveau'])}</span></span>{pastille_verdict(p['verdict'])}</div>""" for p in plans) + "</div>")
            ok = sum(p["verdict"] == "confirmee" for p in plans); jug = sum(p["verdict"] in ("confirmee", "fausse_alerte") for p in plans)
            html(f'<div class="note" style="margin-top:0.5rem">{T["rejeu_bilan"].format(ok=ok, jug=jug)}</div>')
            if synth:
                with st.popover(T["synthese_agent"]):
                    st.markdown(synth[0]["synthese"])

with o5:
    html('<div class="grille g4">' + "".join(f'<div class="carte"><div class="surtitre">{a}</div><div class="libelle">{b}</div><div class="detail">{c}</div></div>'
                                             for a, b, c in T["methode"]) + "</div>")
    try:
        fb = fiabilite()
        p1, p2 = st.columns(2)
        with p1:
            section(T["gain_titre"])
            f = go.Figure()
            for h, c in zip(sorted(fb.horizon.unique()), [CIEL, BLEU, NAVY, GRIS]):
                s = fb[fb.horizon == h]
                f.add_bar(x=s.saison, y=s.gain_vs_naif_pct, name=T["horizon"].format(h=h), marker_color=c, hovertemplate=T["survol_pct"])
            f.update_layout(barmode="group", yaxis_ticksuffix="%")
            st.plotly_chart(mise_en_forme(f, 300), width="stretch", config={"displayModeBar": False})
        with p2:
            section(T["couverture_titre"])
            f = go.Figure()
            for h, c in zip(sorted(fb.horizon.unique()), [CIEL, BLEU, NAVY, GRIS]):
                s = fb[fb.horizon == h]
                f.add_scatter(x=s.saison, y=s.sous_q90_corrige_pct, name=T["horizon"].format(h=h), line=dict(color=c, width=2), mode="lines+markers", hovertemplate=T["survol_pct"])
            f.add_hline(y=90, line_dash="dash", line_color=GRIS)
            f.update_layout(yaxis_ticksuffix="%")
            st.plotly_chart(mise_en_forme(f, 300), width="stretch", config={"displayModeBar": False})
    except Exception as e:
        st.caption(T["fiabilite_indispo"].format(e=e))
    with st.expander(T["limites"]):
        st.markdown(T["limites_txt"])

if st.session_state.get("fiche_a_ouvrir"):
    fiche(st.session_state.pop("fiche_a_ouvrir").split(" · ")[0])
