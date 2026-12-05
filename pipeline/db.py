"""Acces aux donnees : ClickHouse Cloud uniquement. Toute la logique (calibration, seuils, alertes, verdicts, bilan)
vit dans les vues SQL de schema.sql ; ce module ne fait que les interroger."""
import os, functools, pandas as pd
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
                                         connect_timeout=30, send_receive_timeout=600, compress=True)


def sql(q: str, **params) -> pd.DataFrame:
    return client().query_df(q, parameters=params or None)


def previsions_corrigees(niveau="dep", zone=None) -> pd.DataFrame:
    if zone:
        return sql("SELECT * FROM vague.previsions_corrigees WHERE niveau = {n:String} AND zone = {z:String}", n=niveau, z=zone)
    return sql("SELECT * FROM vague.previsions_corrigees WHERE niveau = {n:String}", n=niveau)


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


# ---------- decisions de l'agent ----------
def enregistrer_decision(row: dict):
    r = dict(row); r["ts"] = pd.Timestamp(r["ts"]).to_pydatetime(); r["date_prevision"] = pd.Timestamp(r["date_prevision"]).date()
    client().insert("vague.decisions", [list(r.values())], column_names=list(r.keys()))


def lister_decisions() -> pd.DataFrame:
    return sql("SELECT toString(id) AS id, ts, date_prevision, zone, niveau_reponse, plan, langfuse_trace_id, statut, valide_par "
               "FROM vague.decisions ORDER BY ts DESC")


def maj_statut(decision_id: str, statut: str, valide_par: str):
    client().command("ALTER TABLE vague.decisions UPDATE statut = {s:String}, valide_par = {v:String}, valide_le = now() "
                     "WHERE id = toUUID({i:String}) SETTINGS mutations_sync = 1",
                     parameters={"s": statut, "v": valide_par, "i": decision_id})
