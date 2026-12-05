"""Reseau Sentinelles (Inserm / Sorbonne Universite) : incidence hebdomadaire des syndromes grippaux, depuis 1984.
Telecharge national + regional et affiche la profondeur d'historique."""
import io, requests, pandas as pd
for niv, u in [("nat", "https://www.sentiweb.fr/datasets/all/inc-3-PAY.csv"), ("reg", "https://www.sentiweb.fr/datasets/all/inc-3-REG.csv")]:
    try:
        r = requests.get(u, timeout=120); print(niv, r.status_code, len(r.content))
        t = r.text
        d = pd.read_csv(io.StringIO(t), skiprows=1)
        print(d.columns.tolist()); print(d.head(3)); print(d.tail(3))
        d.to_csv(f"sentinelles_{niv}.csv", index=False)
    except Exception as e:
        print(niv, "ERREUR", e)
