"""Test hors ligne : l'appli Streamlit s'execute sans erreur, les outils de l'agent repondent."""
from streamlit.testing.v1 import AppTest
at = AppTest.from_file("app.py", default_timeout=180).run()
print("exceptions app:", [e.value for e in at.exception] or "aucune")
print("metriques:", [(m.label, m.value) for m in at.metric])
import agent, json
for o in ["tableau_semaine", "fiabilite_modele", "plan_gradue"]:
    r = agent.executer_outil(o, {"top": 3})
    print(o, "OK", len(r), "car.", r[:160].replace("\n", " "))
print("historique", agent.executer_outil("historique_zone", {"zone": "Seine-et-Marne"})[:200])
