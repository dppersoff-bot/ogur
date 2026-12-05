"""Acces aux donnees : ClickHouse Cloud uniquement. Toute la logique (calibration, seuils, alertes, verdicts, bilan)
vit dans les vues SQL de schema.sql ; ce module ne fait que les interroger."""
import os, json, functools, pandas as pd
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
ICI = os.path.dirname(__file__)
HOSP = "taux_hospit_grippe_sau"


@functools.lru_cache(maxsize=1)
def client():
    if not (os.getenv("CLICKHOUSE_HOST") and os.getenv("CLICKHOUSE_PASSWORD")):
        raise RuntimeError("ClickHouse non configure : renseigner CLICKHOUSE_HOST et CLICKHOUSE_PASSWORD dans .env")
    import clickhouse_connect
    return clickhouse_connect.get_client(host=os.getenv("CLICKHOUSE_HOST"), username=os.getenv("CLICKHOUSE_USER", "default"),
                                         password=os.getenv("CLICKHOUSE_PASSWORD"), secure=True,
                                         connect_timeout=30, send_receive_timeout=600, compress=True,
                                         autogenerate_session_id=False)  # sans session : requetes concurrentes possibles (agents en parallele)


def sql(q: str, **params) -> pd.DataFrame:
    return client().query_df(q, parameters=params or None)


def previsions_corrigees(niveau="dep", zone=None) -> pd.DataFrame:
    if zone:
        return sql("SELECT * FROM vague.previsions_corrigees WHERE niveau = {n:String} AND zone = {z:String}", n=niveau, z=zone)
    return sql("SELECT * FROM vague.previsions_corrigees WHERE niveau = {n:String}", n=niveau)


def provenance(zone: str, niveau="dep") -> dict:
    r = sql("SELECT max(p.date_prevision) AS d_prev, argMax(p.modele, p.date_prevision) AS mod, "
            "argMax(p.cree_le, p.date_prevision) AS cree, argMax(p.mode_calcul, p.date_prevision) AS mode "
            "FROM vague.previsions AS p FINAL WHERE p.niveau = {n:String} AND p.zone = {z:String}", n=niveau, z=zone).iloc[0]
    return {"date_prevision": r.d_prev, "modele": r["mod"], "cree_le": r.cree, "mode_calcul": r["mode"]}


def derniere_date():
    return sql("SELECT max(date_prevision) AS d FROM vague.previsions").d.iloc[0]


def tableau_semaine(top=15, date_ref=None) -> pd.DataFrame:
    d = pd.Timestamp(date_ref if date_ref is not None else derniere_date()).date()
    return sql("SELECT * FROM vague.tableau(d = {d:Date}) LIMIT {top:UInt32}", d=d, top=int(top))


def compter_alertes(date_ref=None) -> dict:
    d = pd.Timestamp(date_ref if date_ref is not None else derniere_date()).date()
    r = sql("""SELECT countIf(niveau_alerte_3sem = 'alerte') AS alerte, countIf(niveau_alerte_3sem = 'pre_alerte') AS pre_alerte,
                      countIf(niveau_alerte_3sem NOT IN ('alerte', 'pre_alerte')) AS aucune, count() AS total
               FROM vague.tableau(d = {d:Date})""", d=d).iloc[0]
    return {k: int(r[k]) for k in ["alerte", "pre_alerte", "aucune", "total"]}


def historique_zone(zone: str, semaines=8, date_ref=None) -> pd.DataFrame:
    d = pd.Timestamp(date_ref if date_ref is not None else derniere_date()).date()
    return sql("""SELECT date, taux_passages_grippe_sau, taux_hospit_grippe_sau FROM vague.surveillance FINAL
                  WHERE niveau = 'dep' AND zone = {z:String} AND age LIKE 'Tous%' AND date <= {d:Date}
                  ORDER BY date DESC LIMIT {n:UInt32}""", z=zone, d=d, n=int(semaines)).sort_values("date")


def mon_bilan(date_ref=None) -> dict:
    d = pd.Timestamp(date_ref if date_ref is not None else derniere_date()).date()
    r = sql("SELECT * FROM vague.mon_bilan(d = {d:Date})", d=d)
    if r.empty:
        return {"message": "aucune decision de cette saison n'a encore ete jugee"}
    r = r.iloc[0]
    out = {"saison": r.saison, "decisions_deja_jugees": int(r.decisions_jugees)}
    for qui, p in [("systeme", "systeme"), ("regle_naive", "naif")]:
        b, f, ra = int(r[f"{p}_confirmees"]), int(r[f"{p}_fausses"]), int(r[f"{p}_ratees"])
        out[qui] = {"alertes_jugees": b + f, "alertes_confirmees": b, "fausses_alertes": f, "vagues_ratees": ra,
                    "pct_fausses_alertes": round(100 * f / (b + f)) if b + f >= 10 else "trop peu d'alertes jugees pour conclure"}
    out["fausses_alertes_recentes_zones"] = list(r.fausses_alertes_recentes)[:10]
    out["vagues_ratees_recentes_zones"] = list(r.vagues_ratees_recentes)[:10]
    return out


def lire_verdicts(saison=None) -> pd.DataFrame:
    if saison:
        return sql("SELECT * FROM vague.verdicts WHERE saison = {s:String}", s=saison)
    return sql("SELECT * FROM vague.verdicts")


def verdict(zone: str, date_ref):
    r = sql("SELECT dernier, seuil, max_3sem FROM vague.verdicts WHERE indicateur = {i:String} AND zone = {z:String} "
            "AND date_prevision = {d:Date}", i=HOSP, z=zone, d=pd.Timestamp(date_ref).date())
    return None if r.empty else r.iloc[0]


# ---------- outil SQL en lecture seule pour l'agent ----------
import re, time
_INTERDIT = re.compile(r"\b(url|file|remote|remoteSecure|cluster|s3|s3Cluster|hdfs|mysql|postgresql|jdbc|odbc|mongodb|redis|"
                       r"executable|input|azureBlobStorage|gcs|iceberg|deltaLake|hudi|dictionary)\s*\(|\binto\s+outfile\b|\bsystem\.|"
                       r"\binformation_schema\b|\bsettings\b", re.I)


def requete_lecture(q: str, max_lignes=50) -> dict:
    """Execute une requete SELECT de l'agent. Garde-fous : une seule requete, SELECT/WITH uniquement, base vague seulement,
    aucune fonction de table externe, readonly=2 (aucune ecriture), 5 s et 10 000 lignes lues en resultat au maximum."""
    q = q.strip().rstrip(";").strip()
    if ";" in q or not re.match(r"^(select|with)\b", q, re.I):
        return {"erreur": "une seule requete SELECT (ou WITH ... SELECT) est autorisee"}
    if _INTERDIT.search(q):
        return {"erreur": "fonction ou objet interdit (tables externes, system, SETTINGS)"}
    for t in re.findall(r"\b(?:from|join)\s+([a-zA-Z_][\w.]*)", q, re.I):
        if "." in t and not t.lower().startswith("vague."):
            return {"erreur": f"seule la base vague est accessible ({t})"}
    t0 = time.time()
    try:
        r = client().query_df(q, settings={"readonly": 2, "max_execution_time": 5, "max_result_rows": 10000,
                                           "result_overflow_mode": "break", "max_rows_to_read": 50_000_000})
    except Exception as e:
        return {"erreur": str(e).split("\n")[0][:300]}
    ms = round(1000 * (time.time() - t0))
    return {"sql": q, "duree_ms": ms, "lignes": int(len(r)), "colonnes": list(r.columns),
            "resultat": json.loads(r.head(max_lignes).to_json(orient="records", date_format="iso", force_ascii=False))}


# ---------- decisions de l'agent ----------
def enregistrer_decision(row: dict):
    r = dict(row); r["ts"] = pd.Timestamp(r["ts"]).to_pydatetime(); r["date_prevision"] = pd.Timestamp(r["date_prevision"]).date()
    client().insert("vague.decisions", [list(r.values())], column_names=list(r.keys()))


def lister_decisions() -> pd.DataFrame:
    return sql("SELECT toString(id) AS id, ts, date_prevision, zone, niveau_reponse, plan, langfuse_trace_id, statut, valide_par "
               "FROM vague.decisions ORDER BY ts DESC")


_DDL_RETOURS = """CREATE TABLE IF NOT EXISTS vague.retours (
    ts DateTime DEFAULT now(), decision_id String, zone String, niveau_reponse LowCardinality(String),
    decision LowCardinality(String), motif String, valide_par String, langfuse_trace_id String
) ENGINE = MergeTree ORDER BY (zone, ts)"""


def enregistrer_retour(decision_id, zone, niveau_reponse, decision, motif, valide_par, trace_id):
    client().command(_DDL_RETOURS)
    client().insert("vague.retours", [[decision_id, zone, niveau_reponse, decision, motif or "", valide_par, trace_id or ""]],
                    column_names=["decision_id", "zone", "niveau_reponse", "decision", "motif", "valide_par", "langfuse_trace_id"])


def retours_humains(zone=None, n=10) -> list:
    """Derniers retours humains (refus en priorite), relus par les agents avant de decider."""
    client().command(_DDL_RETOURS)
    q = ("SELECT toString(ts) AS ts, zone, niveau_reponse, decision, motif FROM vague.retours "
         + ("WHERE zone = {z:String} " if zone else "") + "ORDER BY decision = 'refuse' DESC, ts DESC LIMIT {n:UInt32}")
    r = sql(q, **({"z": zone} if zone else {}), n=int(n))
    return json.loads(r.to_json(orient="records", force_ascii=False))


def maj_statut(decision_id: str, statut: str, valide_par: str):
    client().command("ALTER TABLE vague.decisions UPDATE statut = {s:String}, valide_par = {v:String}, valide_le = now() "
                     "WHERE id = toUUID({i:String}) SETTINGS mutations_sync = 1",
                     parameters={"s": statut, "v": valide_par, "i": decision_id})
