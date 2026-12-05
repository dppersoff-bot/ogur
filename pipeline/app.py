"""Interface de demo : jauges par departement, agent Mistral, validation humaine, et rejeu ou l'agent rend des comptes."""
import os, json, pandas as pd, streamlit as st, plotly.graph_objects as go
import db

st.set_page_config(page_title="Vague - pilotage hivernal", layout="wide")
ICI = os.path.dirname(__file__)
K = json.load(open(os.path.join(ICI, "chiffres_cles.json"), encoding="utf-8"))
SOURCE = "ClickHouse Cloud (toute la logique de decision en vues SQL)"

st.title("Vague : anticiper la tension hospitaliere liee a la grippe")
st.caption(f"Previsions Timestral-209M, decisions Mistral Large 4, tracees dans Langfuse. Donnees : {SOURCE}.")
onglet1, onglet2 = st.tabs(["Cette semaine", "Rejeu 2025-26 : l'agent rend des comptes"])

with onglet1:
    A = K["dep"]["alerte_graduee"]["global_2023_2026"]
    pa, nv = A["pre_alerte_modele_q80_h3"], A["naif_tendance_k1.5"]
    act = db.compter_alertes()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Vagues vues >= 14 j avant (pre-alerte)", f"{pa['pct14']:.0f} %", help=f"{pa['cas']} depassements de seuil, saisons 2023-2026, hors echantillon")
    c2.metric("Fausses pre-alertes", f"{pa['pct_fausses']:.0f} %", delta=f"{pa['pct_fausses'] - nv['pct_fausses']:.0f} pts vs tendance naive", delta_color="inverse")
    c3.metric("Erreur en moins vs 'meme chose que cette semaine' (hospit., 2 sem.)", f"{K['dep']['gain_vs_naif_pct']['taux_hospit_grippe_sau|h2']:.0f} %")
    c4.metric("Departements en alerte / pre-alerte (3 sem.)", f"{act['alerte']} / {act['pre_alerte']}", help="sur 94 departements")

    st.subheader(f"Tension prevue (donnees au {K['dep']['actuel']['date_donnees']}) : jauges a 2 semaines, niveau d'alerte a 3 semaines")
    t = db.tableau_semaine(25)
    st.dataframe(t.style.background_gradient(subset=["jauge_haute_pct"], cmap="Reds"), width="stretch")

    zone = st.selectbox("Departement", t.zone.tolist())
    d = db.previsions_corrigees("dep", zone)
    d = d[(d.indicateur == db.HOSP) & (d.horizon == 2)].sort_values("date_cible")
    fig = go.Figure()
    fig.add_scatter(x=d.date_cible, y=d.reel, name="Observe", mode="lines")
    fig.add_scatter(x=d.date_cible, y=d.q50, name="Prevision centrale", line=dict(dash="dot"))
    fig.add_scatter(x=d.date_cible, y=d.q90_corrige, name="Borne haute corrigee", line=dict(dash="dash"))
    fig.add_scatter(x=d.date_cible, y=d.seuil_alerte, name="Seuil d'alerte", line=dict(color="red", width=1))
    st.plotly_chart(fig, width="stretch")

    st.subheader("Agent Mistral Large 4")
    if st.button("Analyser la semaine et proposer les plans"):
        import agent
        agent.CTX["statut"] = "en_attente"
        with st.spinner("L'agent consulte son bilan, les previsions et redige les plans..."):
            out = agent.lancer_agent()
        st.session_state["synthese"] = out["synthese"]
    if "synthese" in st.session_state:
        st.markdown(st.session_state["synthese"])

    dec = db.lister_decisions()
    if len(dec) and "statut" in dec:
        attente = dec[dec.statut == "en_attente"]
        if len(attente):
            st.markdown(f"**{len(attente)} plan(s) en attente de validation humaine**")
        for _, r in attente.iterrows():
            p = json.loads(r.plan)
            with st.expander(f"{r.zone} - niveau {r.niveau_reponse}"):
                st.write(p["justification"]); st.write(p["actions"]); st.info(p["message_directeurs"])
                if st.button("Valider et envoyer", key=str(r.id)):
                    from agent import valider
                    db.maj_statut(str(r.id), "valide", "Responsable ARS")
                    valider(str(r.id), r.langfuse_trace_id, "Responsable ARS", True)
                    st.success("Valide, envoi simule, decision tracee dans Langfuse.")

with onglet2:
    st.markdown("Chaque lundi, le systeme decide (alerte, pre-alerte ou rien) pour chaque departement. "
                "**Trois semaines plus tard, la realite le juge.** Meme exercice pour la regle naive "
                "(prolonger la tendance). Rien n'est appris sur la saison rejouee.")
    v = db.lire_verdicts("2025-2026")
    v = v[v.indicateur == db.HOSP].copy()
    v["date_prevision"] = pd.to_datetime(v.date_prevision)
    semaines = sorted(v.date_prevision.unique())
    sem = st.select_slider("Semaine rejouee", options=semaines, value=semaines[min(4, len(semaines) - 1)],
                           format_func=lambda x: pd.Timestamp(x).strftime("%d/%m/%Y"))
    jusq = v[v.date_prevision <= sem]

    def score(col):
        c = jusq[col].value_counts()
        b, f, r = c.get("bonne_alerte", 0), c.get("fausse_alerte", 0), c.get("ratee", 0)
        return b, f, r, (100 * f / (b + f) if b + f else 0)
    bm, fm, rm, pm = score("verdict_modele")
    bn, fn, rn, pn = score("verdict_naif")
    st.markdown(f"#### Bilan des decisions prises jusqu'au {pd.Timestamp(sem).strftime('%d/%m/%Y')} (chacune jugee 3 semaines apres)")
    k1, k2, k3 = st.columns(3)
    k1.metric("Alertes confirmees", int(bm), delta=f"{int(bm - bn):+d} vs naif")
    k2.metric("Fausses alertes", f"{int(fm)} ({pm:.0f} %)", delta=f"{pm - pn:+.0f} pts vs naif", delta_color="inverse")
    k3.metric("Vagues ratees", int(rm), delta=f"{int(rm - rn):+d} vs naif", delta_color="inverse")

    cum = v.groupby("date_prevision").agg(
        bm=("verdict_modele", lambda s: (s == "bonne_alerte").sum()), fm=("verdict_modele", lambda s: (s == "fausse_alerte").sum()),
        rm=("verdict_modele", lambda s: (s == "ratee").sum()), bn=("verdict_naif", lambda s: (s == "bonne_alerte").sum()),
        fn=("verdict_naif", lambda s: (s == "fausse_alerte").sum()), rn=("verdict_naif", lambda s: (s == "ratee").sum())).cumsum()
    g = go.Figure()
    g.add_scatter(x=cum.index, y=cum.bm, name="Systeme : alertes confirmees", line=dict(color="#2b6cb0"))
    g.add_scatter(x=cum.index, y=cum.bn, name="Naif : alertes confirmees", line=dict(color="#2b6cb0", dash="dot"))
    g.add_scatter(x=cum.index, y=cum.fm + cum.rm, name="Systeme : erreurs (fausses + ratees)", line=dict(color="#c53030"))
    g.add_scatter(x=cum.index, y=cum.fn + cum.rn, name="Naif : erreurs (fausses + ratees)", line=dict(color="#c53030", dash="dot"))
    g.add_vline(x=pd.Timestamp(sem), line_dash="dash", line_color="grey")
    g.update_layout(height=380, yaxis_title="cumul sur 94 departements", legend=dict(orientation="h", y=-0.2))
    st.plotly_chart(g, width="stretch")

    st.markdown("#### Ce que l'agent a decide cette semaine-la, et ce que la realite a dit")
    f = os.path.join(ICI, "rejeu_agent.json")
    J = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else []
    s_txt = pd.Timestamp(sem).strftime("%Y-%m-%d")
    plans = [j for j in J if j.get("semaine") == s_txt and "zone" in j]
    synth = [j for j in J if j.get("semaine") == s_txt and "synthese" in j]
    if not plans:
        st.info("Pas de rejeu de l'agent pour cette semaine. Semaines rejouees : "
                + ", ".join(sorted({j['semaine'] for j in J})) if J else "Lancer : python rejeu_agent.py")
    else:
        icone = {"confirmee": "OK - vague arrivee", "fausse_alerte": "FAUX - pas de vague", "deja_en_vague": "deja au-dessus du seuil", "en_attente": "en attente"}
        st.dataframe(pd.DataFrame([dict(departement=p["zone"], niveau=p["niveau"], verdict_3_sem_plus_tard=icone.get(p["verdict"], p["verdict"]),
                                        max_observe_3sem=p["reel_max_3sem"], seuil=p["seuil"]) for p in plans]), width="stretch", hide_index=True)
        ok = sum(p["verdict"] == "confirmee" for p in plans); jug = sum(p["verdict"] in ("confirmee", "fausse_alerte") for p in plans)
        st.success(f"{ok} plan(s) confirme(s) sur {jug} juge(s). Chaque verdict est ecrit dans Langfuse (score 'alerte_confirmee').")
        if synth:
            with st.expander("Synthese de l'agent ce jour-la"):
                st.markdown(synth[0]["synthese"])
                if synth[0].get("url"):
                    st.markdown(f"[Voir la trace complete dans Langfuse]({synth[0]['url']})")
