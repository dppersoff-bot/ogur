"""Agent Mistral Large 4 : lit les previsions corrigees, choisit un niveau de reponse par departement,
redige le plan d'action. Chaque execution est tracee dans Langfuse. Rien n'est envoye sans validation humaine."""
import os, json, uuid, datetime as dt
import pandas as pd
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
from langfuse import observe, get_client
from mistralai.client import Mistral
import db

MODELE = os.getenv("MISTRAL_MODEL", "mistral-large-4")
lf = get_client()
CTX = {"date_ref": None}  # semaine de prevision analysee (None = la plus recente) ; permet de rejouer une saison

PLAN_GRADUE = {
    "vigilance": {"declencheur": "jauge haute entre 50 et 80% du pic de l'an dernier",
                  "actions": ["informer les directions et chefs des urgences du departement",
                              "verifier les plannings des 3 prochaines semaines et les congés de fin d'annee",
                              "recenser les lits d'aval mobilisables (SMR, HAD, EHPAD avec places temporaires)"]},
    "tension": {"declencheur": "jauge haute entre 80 et 110% du pic de l'an dernier",
                "actions": ["preparer le dispositif 'hopital en tension' dans les etablissements concernes",
                            "planifier la deprogrammation des interventions non urgentes a partir de la semaine cible",
                            "organiser les sorties anticipees et les admissions directes en HAD",
                            "renforcer les equipes de nuit aux urgences"]},
    "crise": {"declencheur": "jauge haute superieure a 110% du pic de l'an dernier",
              "actions": ["preparer le declenchement du plan blanc", "coordonner la solidarite territoriale entre etablissements (GHT)",
                          "ouvrir des lits supplementaires d'hospitalisation", "activer la reserve sanitaire si necessaire"]},
}

OUTILS = [
    {"type": "function", "function": {"name": "mon_bilan", "description": "Ton propre bilan cette saison : tes alertes passees deja jugees par la realite (confirmees, fausses, vagues ratees), comparees a la regle naive.",
                                      "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "tableau_semaine", "description": "Comptes exacts de departements par niveau d'alerte (sur 94), puis les departements les plus tendus. Jauges en % du pic de l'an dernier.",
                                      "parameters": {"type": "object", "properties": {"top": {"type": "integer"}}, "required": []}}},
    {"type": "function", "function": {"name": "historique_zone", "description": "8 dernieres semaines observees pour un departement.",
                                      "parameters": {"type": "object", "properties": {"zone": {"type": "string"}}, "required": ["zone"]}}},
    {"type": "function", "function": {"name": "fiabilite_modele", "description": "Fiabilite mesuree du modele sur les saisons passees (backtest).",
                                      "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "requete_sql", "description": (
        "Requete SELECT en lecture seule sur ClickHouse (base vague), pour une question que les autres outils ne couvrent pas. "
        "5 s max, 50 lignes renvoyees. Vues utiles : "
        "vague.tableau(d = 'AAAA-MM-JJ') [zone, date_prevision, date_cible, dernier, q50, q90_corrige, pic_saison_precedente, jauge_centrale_pct, jauge_haute_pct, niveau_alerte_3sem] ; "
        "vague.verdicts [saison, date_prevision, date_verdict, zone, indicateur, dernier, seuil, q60_h3, q80_h3, max_3sem, decision_modele, decision_naive, "
        "verdict_modele et verdict_naif parmi bonne_alerte/fausse_alerte/ratee/calme_correct/en_vague/en_attente] ; "
        "vague.fiabilite [niveau, indicateur, saison, horizon, n, couverture_brute_pct, sous_q90_corrige_pct, gain_vs_naif_pct] ; "
        "vague.surveillance FINAL [niveau dep|reg, zone, reglib, date, age (filtrer age LIKE 'Tous%'), taux_passages_grippe_sau, taux_hospit_grippe_sau, taux_actes_grippe_sos] ; "
        "vague.bilan_agent [date_prevision, zone, niveau_reponse, statut, verdict]. "
        "indicateur = 'taux_hospit_grippe_sau' pour les hospitalisations. Les taux sont pour 100 000 passages ou hospitalisations."),
        "parameters": {"type": "object", "properties": {"sql": {"type": "string"}}, "required": ["sql"]}}},
    {"type": "function", "function": {"name": "plan_gradue", "description": "Niveaux de reponse et actions types.",
                                      "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "proposer_plan", "description": "Enregistre un plan pour un departement, EN ATTENTE de validation humaine.",
                                      "parameters": {"type": "object", "properties": {
                                          "zone": {"type": "string"}, "niveau_reponse": {"type": "string", "enum": list(PLAN_GRADUE)},
                                          "actions": {"type": "array", "items": {"type": "string"}},
                                          "justification": {"type": "string"}, "message_directeurs": {"type": "string"}},
                                          "required": ["zone", "niveau_reponse", "actions", "justification", "message_directeurs"]}}},
]

SYSTEME = """Tu es l'assistant de pilotage hivernal d'une Agence regionale de sante.
Objectif : transformer les previsions d'hospitalisations pour grippe en plan d'action par departement.
Regles :
- Commence par mon_bilan : si tes fausses alertes recentes sont nombreuses, sois plus prudent sur les pre-alertes ;
  si tu as rate des vagues, dis-le et ne sous-dimensionne pas. Cite ton bilan dans la synthese.
- Utilise tableau_semaine (cite les comptes exacts, pas le nombre de lignes), puis historique_zone et fiabilite_modele.
- niveau_alerte_3sem : 'alerte' = seuil probablement franchi d'ici 3 semaines (5% de fausses alertes mesurees),
  'pre_alerte' = franchissement plausible (20% de fausses alertes) -> au plus 'vigilance', sauf si la jauge haute justifie plus.
- Un petit departement avec des valeurs a 0 ou tres irregulieres : signale la faible fiabilite, reste prudent.
- Dimensionne sur la jauge HAUTE (scenario prudent, corrige de nos erreurs passees) mais cite aussi la centrale.
- Choisis le niveau avec plan_gradue ; n'invente pas de donnees ; cite les chiffres utilises.
- Pour une question precise que les autres outils ne couvrent pas (comparaison entre departements, historique d'un verdict,
  hiver precedent), ecris une requete avec requete_sql et cite le chiffre obtenu.
- Appelle proposer_plan pour chaque departement en alerte (5 maximum, les plus tendus d'abord).
- Rien n'est envoye : un humain valide chaque plan. Termine par une synthese de 5 lignes.
- Write the plan, the justification and the message to hospital directors in English, and write the final summary in English too."""


@observe(name="outil")
def executer_outil(nom, args):
    dref = CTX["date_ref"]
    if nom == "mon_bilan":
        return json.dumps(bilan(dref), ensure_ascii=False)
    if nom == "tableau_semaine":
        top = db.tableau_semaine(args.get("top", 15), dref)
        return json.dumps({"comptes_sur_94_departements": db.compter_alertes(dref),
                           "departements_les_plus_tendus": json.loads(top.to_json(orient="records", date_format="iso"))}, ensure_ascii=False)
    if nom == "historique_zone":
        return db.historique_zone(args["zone"], 8, dref).to_json(orient="records", date_format="iso")
    if nom == "fiabilite_modele":
        K = json.load(open(os.path.join(os.path.dirname(__file__), "chiffres_cles.json"), encoding="utf-8"))["dep"]
        A = K["alerte_graduee"]["global_2023_2026"]
        return json.dumps({"gain_vs_prevision_naive_pct": K["gain_vs_naif_pct"],
                           "reel_sous_borne_haute_corrigee_pct": {k.split("|")[1]: v for k, v in K.items() if k.startswith("reel_sous_borne_haute_corrigee")},
                           "pre_alerte": A["pre_alerte_modele_q80_h3"], "alerte": A["alerte_modele_q60_h3"],
                           "regle_naive_comparable": A["naif_tendance_k1.5"]}, ensure_ascii=False)
    if nom == "requete_sql":
        r = db.requete_lecture(args.get("sql", ""))
        lf.update_current_span(metadata={"sql": args.get("sql", ""), "duree_ms": r.get("duree_ms"), "erreur": r.get("erreur")})
        return json.dumps(r, ensure_ascii=False, default=str)
    if nom == "plan_gradue":
        return json.dumps(PLAN_GRADUE, ensure_ascii=False)
    if nom == "proposer_plan":
        row = dict(id=str(uuid.uuid4()), ts=dt.datetime.now().isoformat(timespec="seconds"),
                   date_prevision=str(db.tableau_semaine(1, dref).date_prevision.iloc[0])[:10], zone=args["zone"],
                   niveau_reponse=args["niveau_reponse"], plan=json.dumps(args, ensure_ascii=False),
                   langfuse_trace_id=lf.get_current_trace_id() or "", statut=CTX.get("statut", "en_attente"), valide_par="", valide_le=None)
        db.enregistrer_decision(row)
        return json.dumps({"ok": True, "statut": "en_attente_validation_humaine", "id": row["id"]})
    return json.dumps({"erreur": "outil inconnu"})


@observe(name="appel_mistral", as_type="generation")
def appel_mistral(client, messages):
    r = client.chat.complete(model=MODELE, messages=messages, tools=OUTILS, tool_choice="auto", temperature=0.2)
    lf.update_current_generation(model=MODELE, input=messages, output=r.choices[0].message.model_dump(),
                                 usage_details={"input": r.usage.prompt_tokens, "output": r.usage.completion_tokens})
    return r.choices[0].message


def texte(content):
    if isinstance(content, str):
        return content
    return "".join(getattr(ch, "text", "") for ch in (content or []) if getattr(ch, "type", "") == "text")


def bilan(date_ref=None) -> dict:
    """Decisions de la saison en cours dont le verdict est deja connu a date_ref (vue SQL vague.mon_bilan)."""
    return db.mon_bilan(date_ref)


@observe(name="agent_pilotage_hivernal")
def lancer_agent(consigne="Analyse la semaine et propose les plans necessaires.", date_ref=None):
    CTX["date_ref"] = date_ref
    lf.update_current_span(metadata={"date_ref": str(date_ref)[:10] if date_ref is not None else "derniere"})
    client = Mistral(api_key=os.environ["MISTRAL_API_KEY"])
    messages = [{"role": "system", "content": SYSTEME}, {"role": "user", "content": consigne}]
    for _ in range(12):
        msg = appel_mistral(client, messages)
        messages.append(msg.model_dump())
        if not msg.tool_calls:
            return {"synthese": texte(msg.content), "trace_id": lf.get_current_trace_id()}
        for tc in msg.tool_calls:
            res = executer_outil(tc.function.name, json.loads(tc.function.arguments or "{}"))
            messages.append({"role": "tool", "name": tc.function.name, "content": res, "tool_call_id": tc.id})
    return {"synthese": "limite d'iterations atteinte", "trace_id": lf.get_current_trace_id()}


def valider(decision_id: str, trace_id: str, valideur: str, ok: bool, motif: str = ""):
    """Validation ou refus humain : note dans Langfuse avec le motif (relu ensuite par l'orchestrateur via vague.retours)."""
    lf.create_score(trace_id=trace_id, name="validation_humaine", value=1 if ok else 0,
                    comment=f"{valideur}:{decision_id}" + (f" | motif : {motif}" if motif else ""))
    lf.flush()


def noter_resultat(trace_id: str, alerte_confirmee: bool):
    """La semaine suivante : la realite arrive, on note la decision dans Langfuse."""
    lf.create_score(trace_id=trace_id, name="alerte_confirmee", value=1 if alerte_confirmee else 0)
    lf.flush()


if __name__ == "__main__":
    out = lancer_agent()
    print(out["synthese"]); lf.flush()
