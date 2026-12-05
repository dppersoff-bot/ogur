"""Prevision Timestral v2 : passages + hospitalisations prevus conjointement,
SOS Medecins (regional) en covariable passee, vacances scolaires en covariable connue."""
import numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore")
from timestral import TimestralForecaster

IND = ["taux_passages_grippe_sau", "taux_hospit_grippe_sau"]
_model = None


def modele():
    global _model
    if _model is None:
        _model = TimestralForecaster.from_pretrained("mistralai/Timestral-209M", device="cpu")
    return _model


def vacances(dates: pd.DatetimeIndex) -> np.ndarray:
    wk = dates.isocalendar().week.values
    return ((wk >= 52) | (wk <= 1)).astype(float) + ((wk >= 7) & (wk <= 9)).astype(float) * 0.5


def panneaux(dep: pd.DataFrame, reg: pd.DataFrame, niveau: str):
    """Retourne dates, zones, cible (B,2,T), sos (B,1,T)."""
    src = dep if niveau == "dep" else reg
    src = src[src.age.str.contains("Tous")]
    rg = reg[reg.age.str.contains("Tous")]
    piv = {c: src.pivot_table(index="date", columns="zone", values=c).sort_index() for c in IND}
    dates = piv[IND[0]].index
    zones = list(piv[IND[0]].columns)
    cible = np.stack([np.stack([piv[c][z].reindex(dates).interpolate(limit_direction="both").values for c in IND]) for z in zones])
    sos_reg = rg.pivot_table(index="date", columns="zone", values="taux_actes_grippe_sos").reindex(dates).interpolate(limit_direction="both")
    z2r = src.drop_duplicates("zone").set_index("zone")["reglib"].to_dict()
    sos = np.stack([[sos_reg[z2r[z] if niveau == "dep" else z].values] for z in zones])
    return dates, zones, cible, sos


def prevoir(dates, cible, sos, i, H=3):
    """Prevision a partir des i premieres semaines. Renvoie quantiles (B,2,H,Q) et niveaux."""
    futur = pd.DatetimeIndex(list(dates[:i]) + [dates[i - 1] + pd.Timedelta(weeks=k + 1) for k in range(H)])
    hol = np.tile(vacances(futur), (cible.shape[0], 1, 1))
    fc = modele().forecast(cible[:, :, :i].copy(), prediction_length=H,
                           past_covariates=sos[:, :, :i].copy(), known_covariates=hol)
    return np.asarray(fc.quantiles), np.asarray(fc.quantile_levels)
