"""Multi-agents OGUR. Mistral Large 4 orchestre ; chaque sous-agent a un role, ses outils et sa trace Langfuse :
  - agent_prevision : fait tourner Timestral sur l'historique lu dans ClickHouse, reecrit les quantiles dans ClickHouse ;
  - agent_donnees   : Mistral Small, repond a une question en ecrivant du SQL en lecture seule sur ClickHouse ;
  - agent_critique  : Mistral Small, verifie la fourchette et l'historique de fiabilite d'un departement, peut BLOQUER ;
  - agent_redacteur : Mistral Small, redige le plan avec la fourchette (mediane / borne haute), EN ATTENTE de validation humaine.
Cout par run : calcule a chaque appel (tarifs ci-dessous) et envoye a Langfuse (cost_details + score cout_run_usd).
Usage : python orchestrateur.py ["consigne"] [AAAA-MM-JJ]"""
import os, re, sys, json, time, uuid, datetime as dt
import pandas as pd
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
from langfuse import observe, get_client
from mistralai.client import Mistral
import db
from agent import PLAN_GRADUE

lf = get_client()
CHEF = os.getenv("MISTRAL_MODEL", "mistral-large-4")
SOUS = os.getenv("MISTRAL_MODEL_SOUS_AGENT", "mistral-small-latest")
# tarifs publics en $ par million de tokens (entree, sortie) ; a ajuster si la grille change
TARIFS = {"mistral-large-4": (1.36, 4.18), "mistral-small-latest": (0.10, 0.30)}
RUN = {"cout": 0.0, "date_ref": None, "plans": [], "etapes": [], "requetes": [], "prevision": None}
client = Mistral(api_key=os.environ["MISTRAL_API_KEY"])


def _dref():
    if RUN.get("d") is None:
        RUN["d"] = pd.Timestamp(RUN["date_ref"] if RUN["date_ref"] is not None else db.derniere_date()).date()
    return RUN["d"]


@observe(name="appel_mistral", as_type="generation")
def appel(modele, messages, outils=None, json_mode=False):
    kw = dict(model=modele, messages=messages, temperature=0.2)
    if outils: kw.update(tools=outils, tool_choice="auto")
    if json_mode: kw["response_format"] = {"type": "json_object"}
    r = client.chat.complete(**kw)
    pi, po = TARIFS.get(modele, (0, 0)); ti, to = r.usage.prompt_tokens, r.usage.completion_tokens
    ci, co = ti * pi / 1e6, to * po / 1e6; RUN["cout"] += ci + co
    lf.update_current_generation(model=modele, input=messages, output=r.choices[0].message.model_dump(),
                                 usage_details={"input": ti, "output": to}, cost_details={"input": ci, "output": co, "total": ci + co})
    return r.choices[0].message


_NB = re.compile(r"\d+(?:[.,]\d+)?")


def _nombres(x):
    s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False, default=str)
    return [float(n.replace(",", ".")) for n in _NB.findall(s)]


def verifier_chiffres(plan, sources):
    """Evaluation automatique : part des nombres du plan (> 3) qu'on retrouve dans les donnees donnees au redacteur."""
    connus = set()
    for v in _nombres(sources):
        connus.update({round(v, 1), float(round(v))})
    cites = [v for v in _nombres({k: plan.get(k) for k in ("actions", "justification", "message_directeurs")}) if v > 3]
    inconnus = {v for v in cites if round(v, 1) not in connus and float(round(v)) not in connus}
    score = 1.0 if not cites else round(1 - sum(v in inconnus for v in cites) / len(cites), 3)
    return score, sorted(inconnus)


def texte(c):
    return c if isinstance(c, str) else "".join(getattr(x, "text", "") for x in (c or []) if getattr(x, "type", "") == "text")


# ---------------- sous-agent 1 : prevision (Timestral, depuis et vers ClickHouse) ----------------
@observe(name="agent_prevision", as_type="agent")
def agent_prevision(forcer=False):
    c = db.client()
    der_obs = c.query("SELECT max(date) FROM vague.surveillance FINAL WHERE niveau = 'dep'").result_rows[0][0]
    der_prev = c.query("SELECT max(date_prevision) FROM vague.previsions FINAL WHERE niveau = 'dep'").result_rows[0][0]
    if RUN["date_ref"] is not None:
        return {"statut": "rejeu", "semaine_analysee": str(_dref()), "message": "previsions de cette semaine deja calculees pendant le backtest"}
    if der_prev >= der_obs and not forcer:
        return {"statut": "a_jour", "derniere_semaine_observee": str(der_obs), "derniere_prevision": str(der_prev),
                "modele": "Timestral-209M", "message": "aucune nouvelle semaine publiee, previsions deja a jour"}
    import prevoir_clickhouse  # lit l'historique dans ClickHouse, ecrit les quantiles dans vague.previsions
    t = time.time(); prevoir_clickhouse.prevoir("dep")
    return {"statut": "recalcule", "semaine": str(der_obs), "duree_s": round(time.time() - t, 1), "modele": "Timestral-209M"}


# ---------------- sous-agent 2 : donnees (SQL en lecture seule) ----------------
OUTIL_SQL = [{"type": "function", "function": {"name": "requete_sql", "description": "SELECT en lecture seule sur ClickHouse (base vague). "
    "vague.tableau(d = 'AAAA-MM-JJ') [zone, date_prevision, date_cible, dernier, q50, q90_corrige, pic_saison_precedente, jauge_centrale_pct, jauge_haute_pct, niveau_alerte_3sem] ; "
    "vague.verdicts [saison, date_prevision, zone, indicateur, dernier, seuil, q60_h3, q80_h3, max_3sem, verdict_modele, verdict_naif : bonne_alerte/fausse_alerte/ratee/calme_correct/en_vague/en_attente] ; "
    "vague.surveillance FINAL [niveau dep|reg, zone, reglib, date, age LIKE 'Tous%', taux_passages_grippe_sau, taux_hospit_grippe_sau, taux_actes_grippe_sos] ; "
    "vague.fiabilite [niveau, indicateur, saison, horizon, n, sous_q90_corrige_pct, gain_vs_naif_pct]. Hospitalisations : indicateur = 'taux_hospit_grippe_sau'.",
    "parameters": {"type": "object", "properties": {"sql": {"type": "string"}}, "required": ["sql"]}}}]


@observe(name="requete_sql", as_type="tool")
def requete_sql(sql):
    r = db.requete_lecture(sql)
    lf.update_current_span(metadata={"sql": sql, "duree_ms": r.get("duree_ms"), "lignes": r.get("lignes"), "erreur": r.get("erreur")})
    return r


@observe(name="agent_donnees", as_type="agent")
def agent_donnees(question):
    msgs = [{"role": "system", "content": f"Tu es l'agent donnees. Reponds a la question en interrogeant ClickHouse avec requete_sql. "
             f"Semaine de reference : {_dref()}. Pour les departements en alerte ou les jauges, utilise TOUJOURS la vue de decision, par exemple : "
             f"SELECT zone, jauge_centrale_pct, jauge_haute_pct, niveau_alerte_3sem FROM vague.tableau(d = '{_dref()}') "
             f"WHERE niveau_alerte_3sem = 'alerte' ORDER BY jauge_haute_pct DESC LIMIT 10 . Ne recalcule jamais les jauges toi-meme. "
             f"Reponds brievement (une ligne par departement, 10 au plus), avec les chiffres exacts de la requete, sans rien inventer."},
            {"role": "user", "content": question}]
    requetes = []
    for _ in range(4):
        m = appel(SOUS, msgs, OUTIL_SQL); msgs.append(m.model_dump())
        if not m.tool_calls:
            return {"reponse": texte(m.content), "requetes": requetes}
        for tc in m.tool_calls:
            sql = json.loads(tc.function.arguments or "{}").get("sql", "")
            r = requete_sql(sql); requetes.append({"sql": sql, "duree_ms": r.get("duree_ms"), "erreur": r.get("erreur")})
            msgs.append({"role": "tool", "name": "requete_sql", "content": json.dumps(r, ensure_ascii=False, default=str)[:6000], "tool_call_id": tc.id})
    return {"reponse": "pas de reponse en 5 etapes", "requetes": requetes}


# ---------------- sous-agent 3 : critique (peut bloquer) ----------------
def _faits(zone):
    d = _dref()
    t = db.sql("SELECT * FROM vague.tableau(d = {d:Date}) WHERE zone = {z:String}", d=d, z=zone)
    if t.empty:
        return None
    t = t.iloc[0]
    h = db.historique_zone(zone, 6, d)
    v = db.sql("SELECT countIf(verdict_modele = 'bonne_alerte') AS bonnes, countIf(verdict_modele = 'fausse_alerte') AS fausses, "
               "countIf(verdict_modele = 'ratee') AS ratees FROM vague.verdicts WHERE zone = {z:String} AND indicateur = 'taux_hospit_grippe_sau' "
               "AND date_verdict <= {d:Date}", z=zone, d=d).iloc[0]
    largeur = float(t.q90_corrige) / max(float(t.q50), 1e-6)
    return {"zone": zone, "semaine": str(d), "niveau_alerte_3sem": t.niveau_alerte_3sem, "jauge_centrale_pct": float(t.jauge_centrale_pct),
            "jauge_haute_pct": float(t.jauge_haute_pct), "largeur_fourchette_borne_haute_sur_mediane": round(largeur, 2),
            "semaines_a_zero_sur_6": int((h.taux_hospit_grippe_sau.fillna(0) == 0).sum()),
            "historique_hospit_6_sem": [round(float(x)) for x in h.taux_hospit_grippe_sau.fillna(0)],
            "passe_de_ce_departement": {"bonnes_alertes": int(v.bonnes), "fausses_alertes": int(v.fausses), "vagues_ratees": int(v.ratees)}}


@observe(name="agent_critique", as_type="agent")
def agent_critique(zone):
    f = _faits(zone)
    if f is None:
        return {"avis": "rejeter", "raison": f"departement inconnu : {zone}"}
    garde = []
    if f["semaines_a_zero_sur_6"] >= 2: garde.append("donnees irregulieres (semaines a zero)")
    if f["largeur_fourchette_borne_haute_sur_mediane"] > 3: garde.append("fourchette tres large")
    msgs = [{"role": "system", "content": "Tu es l'agent critique. Avant toute action, tu verifies que la prevision est assez fiable pour agir. "
             "Reponds en JSON {\"avis\": \"valider\" | \"prudence\" | \"rejeter\", \"raison\": \"une phrase avec les chiffres\"}. "
             "valider : fourchette raisonnable et departement fiable par le passe. prudence : action legere seulement (vigilance). "
             "rejeter : donnees trop irregulieres ou trop de fausses alertes passees pour agir."},
            {"role": "user", "content": json.dumps({"faits": f, "signaux_automatiques": garde}, ensure_ascii=False)}]
    try:
        avis = json.loads(texte(appel(SOUS, msgs, json_mode=True).content))
    except Exception:
        avis = {"avis": "prudence", "raison": "reponse du critique illisible, prudence par defaut"}
    if garde and avis.get("avis") == "valider":
        avis = {"avis": "prudence", "raison": avis.get("raison", "") + " (abaisse : " + ", ".join(garde) + ")"}
    avis["faits"] = f
    lf.update_current_span(metadata={"zone": zone, "avis": avis.get("avis")})
    return avis


# ---------------- sous-agent 4 : redacteur (plan en attente de validation humaine) ----------------
@observe(name="agent_redacteur", as_type="agent")
def agent_redacteur(zone, niveau_reponse, avis_critique=""):
    if niveau_reponse not in PLAN_GRADUE:
        return {"erreur": f"niveau inconnu : {niveau_reponse}"}
    f = _faits(zone)
    if f is None:
        return {"erreur": f"departement inconnu : {zone}"}
    # la fourchette est ecrite par le code a partir de ClickHouse : le modele ne peut pas la modifier
    refus = [r for r in db.retours_humains(zone, 5) if r["decision"] in ("refuse", "compte_rendu")]
    fourchette = (f"Dimensionner sur la borne haute : {f['jauge_haute_pct']:.0f} % du pic de l'hiver dernier dans 2 semaines ; "
                  f"a la mediane : {f['jauge_centrale_pct']:.0f} %.")
    msgs = [{"role": "system", "content": "Tu es l'agent redacteur d'une ARS. Redige un plan d'action concret pour le departement. "
             "La fourchette t'est donnee : recopie-la mot pour mot dans le message aux directeurs, n'ecris aucun autre pourcentage de jauge. "
             "Reprends les actions types du niveau choisi. Si des refus ou comptes rendus terrain passes sont fournis pour ce departement, adapte le plan a leur contenu "
             "et explique-le dans la justification. Reponds en JSON {\"actions\": [..], \"justification\": \"..\", \"message_directeurs\": \"..\"}. "
             "Write the plan, the justification and the message to hospital directors in English."},
            {"role": "user", "content": json.dumps({"zone": zone, "niveau_reponse": niveau_reponse, "fourchette": fourchette,
                                                   "actions_types": PLAN_GRADUE[niveau_reponse], "faits": f, "avis_critique": avis_critique,
                                                   "refus_passes": refus}, ensure_ascii=False)}]
    try:
        plan = json.loads(texte(appel(SOUS, msgs, json_mode=True).content))
    except Exception as e:
        return {"erreur": f"redaction impossible : {e}"}
    if fourchette not in plan.get("message_directeurs", ""):
        plan["message_directeurs"] = fourchette + " " + plan.get("message_directeurs", "")
    plan.update(zone=zone, niveau_reponse=niveau_reponse, avis_critique=avis_critique, fourchette=fourchette,
                jauge_centrale_pct=f["jauge_centrale_pct"], jauge_haute_pct=f["jauge_haute_pct"])
    score, inconnus = verifier_chiffres(plan, {"fourchette": fourchette, "faits": f, "actions_types": PLAN_GRADUE[niveau_reponse],
                                               "avis_critique": avis_critique, "refus_passes": refus})
    plan.update(chiffres_verifies=score, chiffres_non_sources=inconnus)
    com = f"{zone} : " + ("tous les chiffres viennent des outils" if not inconnus else "non sources : " + ", ".join(f"{v:g}" for v in inconnus))
    try:
        lf.score_current_span(name="chiffres_verifies", value=score, comment=com)
    except Exception:
        lf.create_score(trace_id=lf.get_current_trace_id(), name="chiffres_verifies", value=score, comment=com)
    row = dict(id=str(uuid.uuid4()), ts=dt.datetime.now().isoformat(timespec="seconds"), date_prevision=str(_dref()), zone=zone,
               niveau_reponse=niveau_reponse, plan=json.dumps(plan, ensure_ascii=False), langfuse_trace_id=lf.get_current_trace_id() or "",
               statut="en_attente" if RUN["date_ref"] is None else "rejeu", valide_par="", valide_le=None)
    db.enregistrer_decision(row); RUN["plans"].append({"zone": zone, "niveau": niveau_reponse, "id": row["id"], "chiffres_verifies": score,
                                                      "chiffres_non_sources": inconnus, "fourchette": fourchette})
    return {"ok": True, "statut": "en_attente_validation_humaine", "id": row["id"], "fourchette": plan.get("fourchette", "")}


# ---------------- orchestrateur : Mistral Large 4 ----------------
def _f(nom, desc, props=None, req=None):
    return {"type": "function", "function": {"name": nom, "description": desc,
            "parameters": {"type": "object", "properties": props or {}, "required": req or []}}}


OUTILS_CHEF = [
    _f("annoncer_plan", "Annonce ton plan de travail : la liste des etapes et l'agent charge de chacune.",
       {"etapes": {"type": "array", "items": {"type": "string"}}}, ["etapes"]),
    _f("agent_prevision", "Agent prevision : met a jour les previsions Timestral a partir de ClickHouse si une nouvelle semaine est publiee."),
    _f("mon_bilan", "Ton bilan de la saison : tes alertes passees deja jugees par la realite, comparees a la regle naive."),
    _f("retours_humains", "Derniers plans refuses ou valides par les responsables ARS, avec leur motif. A lire avant de decider."),
    _f("agent_donnees", "Agent donnees : pose-lui une question precise, il ecrit le SQL sur ClickHouse et repond avec les chiffres.",
       {"question": {"type": "string"}}, ["question"]),
    _f("agent_critique", "Agent critique : avant d'agir, il verifie la fourchette et la fiabilite passee de chaque departement. "
       "Donne-lui tous les departements d'un coup (ils sont examines en parallele). Avis valider / prudence / rejeter.",
       {"zones": {"type": "array", "items": {"type": "string"}}}, ["zones"]),
    _f("agent_redacteur", "Agent redacteur : redige les plans (fourchette incluse) et les enregistre EN ATTENTE de validation humaine. "
       "Donne-lui tous les plans d'un coup (rediges en parallele).",
       {"plans": {"type": "array", "items": {"type": "object", "properties": {
           "zone": {"type": "string"}, "niveau_reponse": {"type": "string", "enum": list(PLAN_GRADUE)}, "avis_critique": {"type": "string"}},
           "required": ["zone", "niveau_reponse"]}}}, ["plans"]),
]


def _parallele(fonction, liste_args):
    """Execute en parallele en gardant le contexte Langfuse (chaque sous-agent reste rattache a la trace du run)."""
    import contextvars
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=5) as ex:
        futs = [ex.submit(contextvars.copy_context().run, fonction, *a) for a in liste_args]
        return [f.result() for f in futs]

SYSTEME = f"""Tu es l'orchestrateur OGUR, au service d'une Agence regionale de sante. Tu ne calcules rien toi-meme : tu delegues.
Deroule :
1. annoncer_plan (etapes et agent responsable de chacune).
2. agent_prevision, puis mon_bilan (si tu as rate des vagues, ne sous-dimensionne pas ; si tu as beaucoup de fausses alertes, sois prudent),
   puis retours_humains : respecte les motifs de refus (ne repropose pas le meme niveau pour un departement refuse sans element nouveau,
   et dis dans la synthese comment tu en as tenu compte) ; lis aussi les comptes rendus terrain (decision 'compte_rendu') :
   actions reellement faites et arrivee ou non de la vague, et adapte le niveau en consequence.
3. agent_donnees, UNE seule fois : demande les departements en 'alerte' a 3 semaines, avec leurs jauges centrale et haute, classes par jauge haute.
   Ne le rappelle que si sa reponse est vide ou en erreur (chaque appel coute du temps et de l'argent).
4. Pour les 5 plus tendus au maximum : UN appel agent_critique avec les 5 zones, puis UN appel agent_redacteur avec tous les plans
   des zones dont l'avis n'est pas 'rejeter'.
   Avis 'prudence' -> niveau 'vigilance' au plus. Sinon choisis le niveau selon la jauge haute : {json.dumps({k: v['declencheur'] for k, v in PLAN_GRADUE.items()}, ensure_ascii=False)}.
5. Rien n'est envoye : chaque plan attend la validation d'un humain. Termine par une synthese de 6 lignes : qui a fait quoi, les decisions
   avec leur fourchette (mediane et borne haute), les departements bloques par le critique et pourquoi, et la question posee a l'humain.
Write the plan, the justification and the message to hospital directors in English, and write the final summary in English too."""


def outil_chef(nom, a):
    if nom == "annoncer_plan":
        RUN["etapes"] = a.get("etapes", []); return {"ok": True, "plan_enregistre": RUN["etapes"]}
    if nom == "agent_prevision":
        RUN["prevision"] = agent_prevision(); return RUN["prevision"]
    if nom == "mon_bilan": return db.mon_bilan(RUN["date_ref"])
    if nom == "retours_humains":
        r = db.retours_humains(); RUN["retours"] = r
        return r or {"message": "aucun retour humain pour l'instant"}
    if nom == "agent_donnees":
        r = agent_donnees(a.get("question", "")); RUN["requetes"] += r.get("requetes", []); return r
    if nom == "agent_critique":
        zones = a.get("zones") or ([a["zone"]] if a.get("zone") else [])
        return dict(zip(zones, _parallele(agent_critique, [(z,) for z in zones[:5]])))
    if nom == "agent_redacteur":
        plans = a.get("plans") or ([a] if a.get("zone") else [])
        res = _parallele(agent_redacteur, [(p.get("zone", ""), p.get("niveau_reponse", ""), p.get("avis_critique", "")) for p in plans[:5]])
        return [dict(zone=p.get("zone"), **r) for p, r in zip(plans, res)]
    return {"erreur": "outil inconnu"}


@observe(name="ogur_orchestrateur", as_type="agent")
def lancer(consigne="Analyse la semaine et propose les plans necessaires.", date_ref=None):
    RUN.update(cout=0.0, date_ref=date_ref, plans=[], etapes=[], d=None, requetes=[], prevision=None, retours=[])
    t0 = time.time(); _dref()
    lf.update_current_span(metadata={"date_ref": str(date_ref)[:10] if date_ref is not None else "derniere"})
    msgs = [{"role": "system", "content": SYSTEME}, {"role": "user", "content": consigne}]
    synthese = "limite d'iterations atteinte"
    for _ in range(25):
        m = appel(CHEF, msgs, OUTILS_CHEF); msgs.append(m.model_dump())
        if not m.tool_calls:
            synthese = texte(m.content); break
        for tc in m.tool_calls:
            res = outil_chef(tc.function.name, json.loads(tc.function.arguments or "{}"))
            msgs.append({"role": "tool", "name": tc.function.name, "content": json.dumps(res, ensure_ascii=False, default=str)[:8000], "tool_call_id": tc.id})
    tid = lf.get_current_trace_id(); duree = round(time.time() - t0, 1)
    lf.create_score(trace_id=tid, name="cout_run_usd", value=round(RUN["cout"], 5), comment=f"{duree} s, {len(RUN['plans'])} plans")
    if RUN["plans"]:
        lf.create_score(trace_id=tid, name="chiffres_verifies_run", value=min(p["chiffres_verifies"] for p in RUN["plans"]),
                        comment="minimum sur les plans du run")
    return {"synthese": synthese, "trace_id": tid, "cout_usd": round(RUN["cout"], 4), "duree_s": duree, "plans": RUN["plans"], "plan": RUN["etapes"],
            "requetes": RUN["requetes"], "prevision": RUN["prevision"], "retours": RUN.get("retours", [])}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    consigne = sys.argv[1] if len(sys.argv) > 1 else "Analyse la semaine et propose les plans necessaires."
    dref = pd.Timestamp(sys.argv[2]) if len(sys.argv) > 2 else None
    out = lancer(consigne, dref)
    print("PLAN :", out["plan"]); print(out["synthese"]); print("plans :", out["plans"])
    print(f"cout {out['cout_usd']} $ | duree {out['duree_s']} s | trace {out['trace_id']}")
    try: print(lf.get_trace_url(trace_id=out["trace_id"]))
    except Exception: pass
    lf.flush()
