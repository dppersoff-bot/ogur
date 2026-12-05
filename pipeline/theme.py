"""Identite visuelle d'OGUR, en un seul endroit : couleurs, polices, tokens (espacement, mouvement) et CSS.
Partage par la page Streamlit (st.markdown) et par le hero (st.iframe)."""

# ---------- couleurs ----------
NAVY, BLEU, CREME, CARTE, LIGNE, SABLE, CIEL = "#14213D", "#1F3A68", "#FBF8F1", "#FFFDF8", "#E7DFCF", "#ECE4D4", "#A9BCD6"
GRIS = "#8C8578"            # traits et graphiques seulement
GRIS_TEXTE = "#6B655A"      # texte secondaire : 5,4:1 sur creme (le gris ci-dessus ne fait que 3,5:1)
BRIQUE, OCRE, SAUGE = "#B4442E", "#C98A2B", "#6B8F71"

# niveaux : couleur pleine (carte), fond teinte + texte fonce (pastilles, >= 7:1), forme (lisible sans la couleur)
NIVEAUX = {
    "alerte":     {"plein": BRIQUE, "fond": "#F6E1DB", "texte": "#7E2A1A", "forme": "triangle"},
    "pre_alerte": {"plein": OCRE,   "fond": "#F6E9D2", "texte": "#6E4710", "forme": "losange"},
    "sous_seuil": {"plein": SAUGE,  "fond": "#E3ECE3", "texte": "#3A5640", "forme": "rond"},
}
TEXTE_NIVEAU = {"alerte": "#A33A25", "pre_alerte": "#9A6516", "sous_seuil": "#4E6F54"}   # chiffres colores sur creme (>= 3:1, gros texte)

FORMES = {
    "triangle": '<path d="M5 0.8 9.4 9H0.6Z"/>',
    "losange": '<path d="M5 0.4 9.6 5 5 9.6 0.4 5Z"/>',
    "rond": '<circle cx="5" cy="5" r="4.2"/>',
}


def icone(niveau, couleur=None, taille=10):
    n = NIVEAUX.get(niveau, NIVEAUX["sous_seuil"])
    return (f'<svg width="{taille}" height="{taille}" viewBox="0 0 10 10" fill="{couleur or n["plein"]}" aria-hidden="true">'
            f'{FORMES[n["forme"]]}</svg>')


# ---------- polices ----------
POLICES = ("@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700"
           "&family=Source+Serif+4:opsz,wght@8..60,500;8..60,600;8..60,700&display=swap');")
SERIF = "'Source Serif 4', Georgia, serif"
SANS = "'Inter', system-ui, sans-serif"

# ---------- tokens communs (st.markdown et iframe du hero) ----------
RACINE = f"""
:root {{
  --navy: {NAVY}; --bleu: {BLEU}; --creme: {CREME}; --carte: {CARTE}; --ligne: {LIGNE}; --sable: {SABLE}; --ciel: {CIEL};
  --gris: {GRIS}; --gris-texte: {GRIS_TEXTE}; --brique: {BRIQUE}; --ocre: {OCRE}; --sauge: {SAUGE};
  --serif: {SERIF}; --sans: {SANS};
  /* espacement : echelle de 4 px */
  --e1: 4px; --e2: 8px; --e3: 12px; --e4: 16px; --e5: 20px; --e6: 24px; --e8: 32px; --e10: 40px;
  --rayon-s: 10px; --rayon: 16px; --rayon-l: 24px;
  /* mouvement : une courbe, trois durees */
  --ease-out: cubic-bezier(0.23, 1, 0.32, 1);
  --duree-rapide: 150ms; --duree: 200ms; --duree-lente: 300ms;
}}
@media (prefers-reduced-motion: reduce) {{
  :root {{ --duree-rapide: 0ms; --duree: 0ms; --duree-lente: 0ms; }}
}}
"""

# ---------- page Streamlit ----------
CSS_APP = f"""
<style>
{POLICES}
{RACINE}
html, body, .stApp, .stMarkdown, p, li, label, input, textarea, button {{ font-family: var(--sans); }}
.stApp {{ background: var(--creme); color: var(--navy); }}
.stApp p, .stApp li, .stApp label {{ color: var(--navy); }}
h1, h2, h3, h4 {{ font-family: var(--serif) !important; color: var(--navy) !important; letter-spacing: -0.01em; text-wrap: balance; }}
header[data-testid="stHeader"] {{ background: transparent; height: 0; }}
[data-testid="stToolbar"], #MainMenu, footer {{ display: none; }}
.block-container {{ max-width: 1200px; padding-top: var(--e4); padding-bottom: 4rem; }}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{ color: var(--gris-texte) !important; }}

/* barre du haut : selecteur de vue */
.st-key-barre {{ padding-bottom: var(--e2); }}
.barre-titre {{ font-size: 0.86rem; color: var(--gris-texte) !important; line-height: 2.5rem; }}
.barre-titre b {{ color: var(--navy); font-weight: 600; }}

/* onglets */
.stTabs [role="tablist"] {{ gap: 6px; background: var(--sable); padding: 5px; border-radius: 999px; width: fit-content; border: none !important;
                           box-shadow: none; margin: var(--e5) 0 var(--e2) 0; }}
.stTabs [role="tablist"]::after, .stTabs [role="tablist"]::before {{ display: none !important; }}
.stTabs [data-testid="stTab"] {{ padding: 7px 18px; border-radius: 999px; background: transparent; height: auto; border: none !important;
                                transition: background-color var(--duree) var(--ease-out); }}
.stTabs [data-testid="stTab"] p {{ color: var(--bleu); font-weight: 500; font-size: 0.9rem; }}
.stTabs [data-testid="stTab"][aria-selected="true"] {{ background: var(--navy); box-shadow: 0 2px 8px rgba(20,33,61,0.18); }}
.stTabs [data-testid="stTab"][aria-selected="true"] p {{ color: var(--creme); }}
.stTabs [data-testid="stTab"] > div:last-child:not([data-testid]) {{ display: none; }}
.stTabs [data-testid="stTab"]:focus-visible {{ outline: 2px solid var(--bleu); outline-offset: 2px; }}

/* composants Streamlit */
div[data-testid="stMetric"] {{ background: var(--carte); border: 1px solid var(--ligne); border-radius: var(--rayon); padding: var(--e3) var(--e5); }}
div[data-testid="stMetricValue"] {{ font-family: var(--serif); color: var(--navy); font-variant-numeric: tabular-nums; }}
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {{
  background: var(--navy); color: var(--creme); border: none; border-radius: 999px; padding: 0.5rem 1.3rem; font-weight: 500;
  transition: background-color var(--duree-rapide) var(--ease-out), transform var(--duree-rapide) var(--ease-out); }}
.stButton > button:active, .stDownloadButton > button:active, [data-testid="stFormSubmitButton"] > button:active {{ transform: scale(0.98); }}
.stButton > button p, .stDownloadButton > button p, [data-testid="stFormSubmitButton"] > button p {{ color: var(--creme); }}
.stButton > button:focus-visible, .stDownloadButton > button:focus-visible {{ outline: 2px solid var(--bleu); outline-offset: 2px; }}
div[data-testid="stExpander"] {{ background: var(--carte); border: 1px solid var(--ligne); border-radius: var(--rayon); }}
[data-testid="stButtonGroup"] button {{ border-radius: 999px; border: 1px solid var(--ligne); background: var(--carte);
                                       transition: border-color var(--duree-rapide) var(--ease-out); font-variant-numeric: tabular-nums; }}
div[role="dialog"] {{ background: var(--creme); border-radius: 18px; overscroll-behavior: contain; }}
[data-testid="stDataFrame"] {{ font-variant-numeric: tabular-nums; }}
[data-testid="stStatusWidget"] {{ font-variant-numeric: tabular-nums; }}

@media (hover: hover) and (pointer: fine) {{
  .stTabs [data-testid="stTab"]:not([aria-selected="true"]):hover {{ background: rgba(20,33,61,0.07); }}
  .stButton > button:hover, .stDownloadButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {{ background: var(--bleu); color: var(--creme); }}
  [data-testid="stButtonGroup"] button:hover {{ border-color: var(--navy); }}
  .carte {{ transition: border-color var(--duree) var(--ease-out); }}
  .carte:hover {{ border-color: #D6CBB4; }}
}}

/* blocs maison */
.surtitre {{ letter-spacing: 0.02em; font-size: 0.78rem; color: var(--gris-texte) !important; font-weight: 600; }}
.grille {{ display: grid; gap: var(--e3); margin: var(--e3) 0; }}
.g4 {{ grid-template-columns: repeat(4, minmax(0, 1fr)); }} .g5 {{ grid-template-columns: repeat(5, minmax(0, 1fr)); }}
@media (max-width: 900px) {{ .g4, .g5 {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
.carte {{ background: var(--carte); border: 1px solid var(--ligne); border-radius: var(--rayon); padding: var(--e4) var(--e5); min-width: 0; }}
.chiffre {{ font-family: var(--serif); font-size: 1.9rem; font-weight: 600; line-height: 1.05; color: var(--navy); font-variant-numeric: tabular-nums; }}
.libelle {{ font-weight: 600; margin-top: var(--e1); font-size: 0.92rem; }}
.detail {{ font-size: 0.82rem; line-height: 1.45; color: var(--gris-texte) !important; margin-top: var(--e1); }}
.pastille {{ display: inline-flex; align-items: center; gap: 6px; padding: 2px 10px; border-radius: 999px; font-size: 0.76rem; font-weight: 600;
            white-space: nowrap; }}
.legende {{ display: flex; gap: var(--e4); flex-wrap: wrap; font-size: 0.82rem; margin: var(--e1) 0 var(--e3) 0; }}
.legende span {{ display: inline-flex; align-items: center; gap: 6px; }}
.legende i {{ width: 12px; height: 12px; border-radius: 3px; display: inline-block; }}
.note {{ font-size: 0.8rem; color: var(--gris-texte) !important; }}
.section {{ font-family: var(--serif); font-size: 1.5rem; font-weight: 600; margin: var(--e6) 0 var(--e1) 0; text-wrap: balance; }}
.ligne-dep {{ display: flex; justify-content: space-between; align-items: center; gap: var(--e3); padding: var(--e2) 0;
             border-bottom: 1px solid var(--ligne); font-size: 0.88rem; font-variant-numeric: tabular-nums; }}

/* pied de bloc : requete ClickHouse et temps */
.requete {{ font-size: 0.76rem; color: var(--gris-texte) !important; font-variant-numeric: tabular-nums; margin-top: var(--e1); }}
.requete code {{ font-size: 0.74rem; background: var(--sable); color: var(--navy); padding: 1px 6px; border-radius: 6px; }}
.requete details summary {{ cursor: pointer; display: inline; list-style: none; }}
.requete details summary::-webkit-details-marker {{ display: none; }}
.requete details summary:focus-visible {{ outline: 2px solid var(--bleu); outline-offset: 2px; border-radius: 4px; }}
.requete summary .voir {{ text-decoration: underline; text-underline-offset: 2px; margin-left: 6px; }}
.requete pre {{ margin: var(--e2) 0 0 0; padding: var(--e3); background: var(--carte); border: 1px solid var(--ligne); border-radius: var(--rayon-s);
               font-size: 0.74rem; line-height: 1.5; white-space: pre-wrap; overflow-x: auto; color: var(--navy); }}

/* etapes des agents */
.etapes {{ display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: var(--e2); margin: var(--e3) 0; }}
@media (max-width: 900px) {{ .etapes {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
.etape {{ background: var(--carte); border: 1px solid var(--ligne); border-radius: var(--rayon); padding: var(--e3) var(--e4); min-width: 0;
         transition: border-color var(--duree) var(--ease-out), background-color var(--duree) var(--ease-out); }}
.etape .num {{ font-family: var(--serif); font-size: 1.2rem; font-weight: 700; color: var(--ciel); font-variant-numeric: tabular-nums; }}
.etape.fait .num {{ color: var(--sauge); }}
.etape.encours {{ border-color: var(--navy); background: #F3EEE3; }}
.etape.encours .num {{ color: var(--navy); }}
.etape .etat {{ font-size: 0.74rem; font-weight: 600; margin-top: var(--e1); color: var(--gris-texte); }}
.etape.encours .etat {{ color: var(--navy); }}
</style>
"""

# ---------- hero (iframe) ----------
CSS_HERO = f"""
<style>
{POLICES}
{RACINE}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ overflow: hidden; }}
body {{ font-family: var(--sans); color: var(--navy); background: transparent; }}
.hero {{ position: relative; overflow: hidden; background: var(--navy); border-radius: var(--rayon-l); padding: var(--e8) var(--e10) var(--e8) var(--e10); color: var(--creme); }}
.vagues {{ position: absolute; left: 0; bottom: 0; height: 120px; opacity: .22; }}
.vagues path {{ animation: glisse 12s linear infinite; }}
.vagues path:nth-child(2) {{ animation-duration: 18s; opacity: .6; }}
@keyframes glisse {{ from {{ transform: translateX(0); }} to {{ transform: translateX(-50%); }} }}
.haut {{ position: relative; display: flex; justify-content: space-between; align-items: flex-start; gap: var(--e8); }}
.marque {{ display: flex; align-items: center; gap: var(--e3); }}
.logo {{ width: 52px; height: 52px; border-radius: 14px; background: var(--creme); display: grid; place-items: center; }}
.nom {{ font-family: var(--serif); font-size: 3.4rem; font-weight: 700; letter-spacing: 0.06em; line-height: 1; }}
.accroche {{ font-family: var(--serif); font-size: 1.45rem; margin-top: var(--e4); max-width: 560px; line-height: 1.3; color: #E9E2D3; text-wrap: balance; }}
.direct {{ display: inline-flex; align-items: center; gap: var(--e2); margin-top: var(--e4); font-size: .8rem; letter-spacing: .02em; color: var(--ciel); }}
.point {{ width: 8px; height: 8px; border-radius: 50%; background: #E07A5F; animation: pouls 2.4s var(--ease-out) infinite; flex: none; }}
@keyframes pouls {{ 0% {{ box-shadow: 0 0 0 0 rgba(224,122,95,.7); }} 70% {{ box-shadow: 0 0 0 10px rgba(224,122,95,0); }} 100% {{ box-shadow: 0 0 0 0 rgba(224,122,95,0); }} }}
.kpis {{ display: flex; gap: var(--e3); }}
.kpi {{ background: var(--creme); border-radius: var(--rayon); padding: var(--e3) var(--e4); min-width: 116px; }}
.kpi-n {{ font-family: var(--serif); font-size: 2.4rem; font-weight: 700; line-height: 1; font-variant-numeric: tabular-nums; }}
.kpi-l {{ display: flex; align-items: center; gap: 6px; font-size: .8rem; color: var(--gris-texte); margin-top: var(--e1); }}
.gains {{ position: relative; display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: var(--e3); margin-top: var(--e6); }}
.gain {{ background: rgba(251,248,241,.07); border: 1px solid rgba(251,248,241,.14); border-radius: var(--rayon); padding: var(--e3) var(--e4); }}
.gain-n {{ font-family: var(--serif); font-size: 2rem; font-weight: 700; color: var(--creme); font-variant-numeric: tabular-nums; }}
.gain-l {{ font-size: .88rem; font-weight: 600; margin-top: 2px; }}
.gain-c {{ font-size: .78rem; color: var(--ciel); margin-top: 6px; font-variant-numeric: tabular-nums; }}
@media (max-width: 1000px) {{ .haut {{ flex-direction: column; gap: var(--e5); }} .gains {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
@media (max-width: 520px) {{ .hero {{ padding: var(--e6); }} .kpis {{ flex-wrap: wrap; }} .gains {{ grid-template-columns: 1fr; }} .nom {{ font-size: 2.6rem; }} }}
@media (prefers-reduced-motion: reduce) {{ .vagues path, .point {{ animation: none; }} }}
</style>
"""

# compteurs du hero : la valeur finale est deja dans le HTML ; on ne l'anime que si le mouvement est autorise
JS_COMPTEURS = """
<script>
if (!window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
  document.querySelectorAll('[data-n]').forEach((el, i) => {
    const n = parseFloat(el.dataset.n), pre = el.dataset.pre || '', suf = el.dataset.suf || '';
    const d = 900 + i * 60; let t0 = null;
    function f(t) { t0 = t0 || t; const k = Math.min(1, (t - t0) / d), e = 1 - Math.pow(1 - k, 3);
      el.textContent = pre + Math.round(n * e) + suf; if (k < 1) requestAnimationFrame(f); }
    el.textContent = pre + '0' + suf; requestAnimationFrame(f);
  });
}
</script>
"""
