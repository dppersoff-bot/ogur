"""Identite visuelle d'OGUR, en un seul endroit : couleurs, polices, tokens (espacement, mouvement) et CSS.
Partage par la page Streamlit (st.markdown) et par le hero (st.iframe)."""

# ---------- couleurs ----------
# palette monochrome (meme langage que Quorum) ; noms gardes pour ne rien casser dans app.py
NAVY, BLEU, CREME, CARTE, LIGNE, SABLE, CIEL = "#0A0A0A", "#3F3F3F", "#FFFFFF", "#F4F4F4", "#E8E8E8", "#E8E8E8", "#BDBDBD"
GRIS = "#9C9C9C"            # traits et graphiques seulement
GRIS_TEXTE = "#6B6B6B"      # texte secondaire : 5,3:1 sur blanc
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
POLICES = "@import url('https://fonts.googleapis.com/css2?family=Geist:wght@300..800&family=Geist+Mono:wght@400;500&display=swap');"
SERIF = "Geist, system-ui, sans-serif"      # titres : Geist 600, tres serre
SANS = "Geist, system-ui, sans-serif"
MONO = "'Geist Mono', ui-monospace, monospace"

# ---------- tokens communs (st.markdown et iframe du hero) ----------
RACINE = f"""
:root {{
  --navy: {NAVY}; --bleu: {BLEU}; --creme: {CREME}; --carte: {CARTE}; --ligne: {LIGNE}; --sable: {SABLE}; --ciel: {CIEL};
  --gris: {GRIS}; --gris-texte: {GRIS_TEXTE}; --brique: {BRIQUE}; --ocre: {OCRE}; --sauge: {SAUGE};
  --serif: {SERIF}; --sans: {SANS}; --mono: {MONO};
  --m1: #2E2E2E; --m2: #171717; --m3: #0B0B0B; --dot: rgba(238,238,238,.95); --brush: rgba(255,255,255,.03);
  /* espacement : echelle de 4 px */
  --e1: 4px; --e2: 8px; --e3: 12px; --e4: 16px; --e5: 20px; --e6: 24px; --e8: 32px; --e10: 40px;
  --rayon-s: 12px; --rayon: 20px; --rayon-l: 22px;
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
h1, h2, h3, h4 {{ font-family: var(--serif) !important; color: var(--navy) !important; font-weight: 600; letter-spacing: -0.04em; text-wrap: balance; }}
header[data-testid="stHeader"] {{ background: transparent; height: 0; }}
[data-testid="stToolbar"], #MainMenu, footer {{ display: none; }}
.block-container {{ max-width: 1200px; padding-top: var(--e4); padding-bottom: 4rem; }}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{ color: var(--gris-texte) !important; }}

/* barre du haut : selecteur de vue */
.st-key-barre {{ padding-bottom: var(--e2); }}
.barre-titre {{ font: 500 12px var(--mono); color: var(--gris-texte) !important; line-height: 2.5rem; }}
.barre-titre b {{ font-weight: 500; }}
.barre-titre b {{ color: var(--navy); font-weight: 600; }}

/* onglets */
.stTabs [role="tablist"] {{ gap: 4px; background: rgba(250,250,250,.86); padding: 6px; border-radius: 999px; width: fit-content; border: none !important;
                           box-shadow: 0 16px 40px -18px rgba(0,0,0,.24), 0 0 0 1px var(--ligne); margin: var(--e5) 0 var(--e2) 0; }}
.stTabs [role="tablist"]::after, .stTabs [role="tablist"]::before {{ display: none !important; }}
.stTabs [data-testid="stTab"] {{ padding: 9px 14px; border-radius: 999px; background: transparent; height: auto; border: none !important;
                                transition: background-color var(--duree) var(--ease-out); }}
.stTabs [data-testid="stTab"] p {{ color: var(--navy); font-weight: 500; font-size: 0.9rem; }}
.stTabs [data-testid="stTab"][aria-selected="true"] {{ background: var(--navy); box-shadow: none; }}
.stTabs [data-testid="stTab"][aria-selected="true"] p {{ color: var(--creme); }}
.stTabs [data-testid="stTab"] > div:last-child:not([data-testid]) {{ display: none; }}
.stTabs [data-testid="stTab"]:focus-visible {{ outline: 2px solid var(--bleu); outline-offset: 2px; }}

/* composants Streamlit */
div[data-testid="stMetric"] {{ background: var(--carte); border: none; border-radius: var(--rayon); padding: var(--e4) var(--e5); }}
div[data-testid="stMetricValue"] {{ font-family: var(--serif); color: var(--navy); font-weight: 600; letter-spacing: -0.045em; font-variant-numeric: tabular-nums; }}
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {{
  background: var(--navy); color: var(--creme); border: none; border-radius: 999px; padding: 0.5rem 1.3rem; font-weight: 500;
  transition: background-color var(--duree-rapide) var(--ease-out), transform var(--duree-rapide) var(--ease-out); }}
.stButton > button:active, .stDownloadButton > button:active, [data-testid="stFormSubmitButton"] > button:active {{ transform: scale(0.98); }}
.stButton > button p, .stDownloadButton > button p, [data-testid="stFormSubmitButton"] > button p {{ color: var(--creme); }}
.stButton > button:focus-visible, .stDownloadButton > button:focus-visible {{ outline: 2px solid var(--bleu); outline-offset: 2px; }}
div[data-testid="stExpander"] {{ background: var(--carte); border: none; border-radius: var(--rayon); }}
div[data-testid="stExpander"] details {{ border: none !important; }}
[data-testid="stButtonGroup"] button {{ border-radius: 999px; border: 1px solid var(--ligne); background: var(--carte);
                                       transition: border-color var(--duree-rapide) var(--ease-out); font-variant-numeric: tabular-nums; }}
div[role="dialog"] {{ background: var(--creme); border-radius: 18px; overscroll-behavior: contain; }}
[data-testid="stDataFrame"] {{ font-variant-numeric: tabular-nums; }}
[data-testid="stStatusWidget"] {{ font-variant-numeric: tabular-nums; }}

@media (hover: hover) and (pointer: fine) {{
  .stTabs [data-testid="stTab"]:not([aria-selected="true"]):hover {{ background: var(--carte); }}
  .stButton > button:hover, .stDownloadButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {{ background: var(--bleu); color: var(--creme); }}
  [data-testid="stButtonGroup"] button:hover {{ border-color: var(--navy); }}
  .carte {{ transition: transform var(--duree-lente) var(--ease-out); }}
  .carte:hover {{ transform: translateY(-2px); }}
}}

/* blocs maison */
.surtitre {{ font: 500 12px var(--mono); color: var(--gris-texte) !important; }}
.grille {{ display: grid; gap: var(--e3); margin: var(--e3) 0; }}
.g4 {{ grid-template-columns: repeat(4, minmax(0, 1fr)); }} .g5 {{ grid-template-columns: repeat(5, minmax(0, 1fr)); }}
@media (max-width: 900px) {{ .g4, .g5 {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
.carte {{ background: var(--carte); border: none; border-radius: var(--rayon); padding: var(--e5) var(--e6); min-width: 0; }}
.chiffre {{ font-family: var(--serif); font-size: 2.1rem; font-weight: 600; letter-spacing: -0.045em; line-height: 1.1; color: var(--navy); font-variant-numeric: tabular-nums; margin-top: var(--e1); }}
.libelle {{ font-weight: 600; margin-top: var(--e1); font-size: 0.92rem; }}
.detail {{ font-size: 0.82rem; line-height: 1.45; color: var(--gris-texte) !important; margin-top: var(--e1); }}
.pastille {{ display: inline-flex; align-items: center; gap: 6px; padding: 2px 10px; border-radius: 999px; font-size: 0.76rem; font-weight: 600;
            white-space: nowrap; }}
.legende {{ display: flex; gap: var(--e4); flex-wrap: wrap; font-size: 0.82rem; margin: var(--e1) 0 var(--e3) 0; }}
.legende span {{ display: inline-flex; align-items: center; gap: 6px; }}
.legende i {{ width: 12px; height: 12px; border-radius: 3px; display: inline-block; }}
.note {{ font-size: 0.8rem; color: var(--gris-texte) !important; }}
.section {{ font-family: var(--serif); font-size: 2rem; font-weight: 600; letter-spacing: -0.045em; line-height: 1.05; margin: var(--e8) 0 var(--e2) 0; text-wrap: balance; }}
.ligne-dep {{ display: flex; justify-content: space-between; align-items: center; gap: var(--e3); padding: var(--e2) 0;
             border-bottom: 1px solid var(--ligne); font-size: 0.88rem; font-variant-numeric: tabular-nums; }}

/* pied de bloc : requete ClickHouse et temps */
.requete {{ font-size: 0.76rem; color: var(--gris-texte) !important; font-variant-numeric: tabular-nums; margin-top: var(--e1); }}
.requete {{ font-family: var(--mono); }}
.requete code {{ font: 12px var(--mono); background: transparent; color: var(--navy); padding: 2px 8px; border-radius: 999px; box-shadow: inset 0 0 0 1px var(--ligne); }}
.requete details summary {{ cursor: pointer; display: inline; list-style: none; }}
.requete details summary::-webkit-details-marker {{ display: none; }}
.requete details summary:focus-visible {{ outline: 2px solid var(--bleu); outline-offset: 2px; border-radius: 4px; }}
.requete summary .voir {{ text-decoration: underline; text-underline-offset: 2px; margin-left: 6px; }}
.requete pre {{ margin: var(--e2) 0 0 0; padding: var(--e3); background: var(--carte); border: 1px solid var(--ligne); border-radius: var(--rayon-s);
               font-size: 0.74rem; line-height: 1.5; white-space: pre-wrap; overflow-x: auto; color: var(--navy); }}

/* etapes des agents */
.etapes {{ display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: var(--e2); margin: var(--e3) 0; }}
@media (max-width: 900px) {{ .etapes {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
.etape {{ background: var(--carte); border: none; border-radius: var(--rayon); padding: var(--e5); min-width: 0;
         transition: background-color var(--duree-lente) var(--ease-out), transform var(--duree-lente) var(--ease-out); }}
.etape .num {{ font: 500 12px var(--mono); color: var(--gris-texte); font-variant-numeric: tabular-nums; }}
.etape .libelle {{ font-size: 1.05rem; letter-spacing: -0.02em; }}
.etape.encours {{ background: var(--navy); transform: translateY(-4px); }}
.etape.encours .num, .etape.encours .libelle, .etape.encours .detail, .etape.encours .etat {{ color: #FFFFFF !important; }}
.etape.encours .detail {{ opacity: .7; }}
.etape .etat {{ display: inline-block; font: 500 11px var(--mono); margin-top: var(--e3); padding: 3px 10px; border-radius: 999px;
               color: var(--gris-texte); box-shadow: inset 0 0 0 1px currentColor; }}
.etape.fait .etat {{ background: var(--navy); color: #FFFFFF; box-shadow: none; }}
.etape.encours .etat {{ box-shadow: inset 0 0 0 1px #FFFFFF; }}
</style>
"""

# ---------- hero (iframe) ----------
CSS_HERO = f"""
<style>
{POLICES}
{RACINE}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ overflow: hidden; }}
body {{ font-family: var(--sans); color: var(--navy); background: transparent; -webkit-font-smoothing: antialiased; }}
.hero {{ position: relative; overflow: hidden; border-radius: var(--rayon-l); padding: var(--e8) var(--e10); color: #F4F4F4;
         background: linear-gradient(160deg, var(--m1) 0%, var(--m2) 55%, var(--m3) 100%);
         box-shadow: 0 30px 50px -28px rgba(0,0,0,.24), inset 0 1px 0 rgba(255,255,255,.09); }}
.hero::before {{ content: ""; position: absolute; inset: 0; pointer-events: none;
                 background: repeating-linear-gradient(90deg, var(--brush) 0 1px, transparent 1px 3px); }}
.blob {{ position: absolute; width: 420px; height: 440px; right: -60px; top: -120px; pointer-events: none;
         background-image: radial-gradient(circle, var(--dot) 1.25px, transparent 1.8px); background-size: 6px 6px;
         -webkit-mask-image: radial-gradient(closest-side, #000 35%, transparent 100%); mask-image: radial-gradient(closest-side, #000 35%, transparent 100%);
         border-radius: 42% 58% 63% 37% / 45% 40% 60% 55%; opacity: .55; animation: morph 16s ease-in-out infinite alternate; }}
@keyframes morph {{ 0% {{ border-radius: 42% 58% 63% 37% / 45% 40% 60% 55%; transform: none; }}
                    50% {{ border-radius: 62% 38% 33% 67% / 55% 62% 38% 45%; transform: translate(-9%, 7%) rotate(24deg); }}
                    100% {{ border-radius: 33% 67% 55% 45% / 40% 55% 45% 60%; transform: translate(5%, -6%) rotate(-14deg); }} }}
.haut {{ position: relative; display: flex; justify-content: space-between; align-items: flex-start; gap: var(--e8); }}
.marque {{ display: flex; align-items: center; gap: var(--e3); }}
.logo {{ width: 44px; height: 44px; border-radius: 12px; background: #FFFFFF; display: grid; place-items: center; }}
.nom {{ font-family: var(--serif); font-size: 1.6rem; font-weight: 600; letter-spacing: -0.03em; line-height: 1; }}
.accroche {{ font-family: var(--serif); font-size: clamp(2rem, 4vw, 3.2rem); font-weight: 600; letter-spacing: -0.045em; line-height: 1;
             margin-top: var(--e6); max-width: 15ch; color: #F4F4F4; text-wrap: balance; }}
.direct {{ display: inline-flex; align-items: center; gap: var(--e2); margin-top: var(--e5); font: 12px var(--mono); color: #9C9C9C; }}
.point {{ width: 7px; height: 7px; border-radius: 50%; background: #E0735C; animation: pouls 1.6s ease-in-out infinite; flex: none; }}
@keyframes pouls {{ 50% {{ opacity: .3; }} }}
.kpis {{ display: flex; gap: var(--e3); }}
.kpi {{ background: #FFFFFF; border-radius: var(--rayon); padding: var(--e4) var(--e5); min-width: 120px; }}
.kpi-n {{ font-family: var(--serif); font-size: 2.6rem; font-weight: 600; letter-spacing: -0.045em; line-height: 1; font-variant-numeric: tabular-nums; }}
.kpi-l {{ display: flex; align-items: center; gap: 6px; font-size: .8rem; color: var(--gris-texte); margin-top: var(--e2); }}
.gains {{ position: relative; display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: var(--e3); margin-top: var(--e8); }}
.gain {{ background: rgba(255,255,255,.06); box-shadow: inset 0 0 0 1px rgba(255,255,255,.1); border-radius: var(--rayon); padding: var(--e4) var(--e5); }}
.gain-n {{ font-family: var(--serif); font-size: 2rem; font-weight: 600; letter-spacing: -0.045em; color: #FFFFFF; font-variant-numeric: tabular-nums; }}
.gain-l {{ font-size: .88rem; font-weight: 500; margin-top: 2px; }}
.gain-c {{ font: 12px var(--mono); color: #9C9C9C; margin-top: 6px; font-variant-numeric: tabular-nums; }}
@media (max-width: 1000px) {{ .haut {{ flex-direction: column; gap: var(--e5); }} .gains {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
@media (max-width: 520px) {{ .hero {{ padding: var(--e6); }} .kpis {{ flex-wrap: wrap; }} .gains {{ grid-template-columns: 1fr; }} }}
@media (prefers-reduced-motion: reduce) {{ .blob, .point {{ animation: none; }} }}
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
