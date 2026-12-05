"""Rejeu de la saison 2025-26 : l'agent Mistral decide semaine apres semaine, puis la realite (3 semaines plus tard)
juge chacun de ses plans (vue SQL vague.verdicts). Chaque verdict est envoye a Langfuse comme score de la trace.
Usage : python rejeu_agent.py [date1 date2 ...]   (par defaut : les semaines de montee de la vague 2025-26)"""
import sys, json, os
import pandas as pd
import agent, db

SEMAINES = sys.argv[1:] or ["2025-11-17", "2025-11-24", "2025-12-01"]
journal = []
for s in SEMAINES:
    dref = pd.Timestamp(s)
    agent.CTX["statut"] = "rejeu"
    avant = set(db.lister_decisions().id.astype(str))
    out = agent.lancer_agent(f"Nous sommes le {s}. Analyse la semaine et propose les plans necessaires.", date_ref=dref)
    dec = db.lister_decisions()
    dec = dec[~dec.id.astype(str).isin(avant)]
    for _, r in dec.iterrows():
        x = db.verdict(r.zone, dref)
        if x is None or pd.isna(x.max_3sem):
            v = "en_attente"
        elif x.dernier >= x.seuil:
            v = "deja_en_vague"
        else:
            v = "confirmee" if x.max_3sem >= x.seuil else "fausse_alerte"
        if v in ("confirmee", "fausse_alerte") and r.langfuse_trace_id:
            agent.noter_resultat(r.langfuse_trace_id, v == "confirmee")
        journal.append(dict(semaine=s, zone=r.zone, niveau=r.niveau_reponse, verdict=v,
                            reel_max_3sem=None if x is None or pd.isna(x.max_3sem) else round(float(x.max_3sem), 1),
                            seuil=None if x is None else round(float(x.seuil), 1), trace=r.langfuse_trace_id))
        print(s, r.zone, r.niveau_reponse, "->", v, flush=True)
    try:
        url = agent.lf.get_trace_url(trace_id=out["trace_id"])
    except Exception:
        url = ""
    journal.append(dict(semaine=s, synthese=out["synthese"], trace=out["trace_id"], url=url))
agent.lf.flush()
json.dump(journal, open(os.path.join(db.ICI, "rejeu_agent.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("ok", len(journal))
