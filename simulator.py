"""Simulateur de 30 compteurs (6 bâtiments x 5) : 7 jours x 48 mesures/jour = 10 080 mesures,
avec 5 anomalies fictives injectées. Les mesures sont envoyées à l'API d'ingestion.

  python simulator.py          -> génère les données UNIQUEMENT si la base est vide
                                  (sinon : rien n'est ajouté, un message l'indique)
  python simulator.py --reset  -> vide les données simulées puis les régénère à partir d'aujourd'hui
                                  (les comptes utilisateurs et les paramètres sont conservés)
"""
import os
import random
import sys
from datetime import datetime, timedelta, timezone, time
import numpy as np
import requests

API = os.getenv("API_URL", "http://127.0.0.1:8000")
H = {"X-API-Key": os.getenv("INGEST_KEY", "dev-ingest-key")}
N_BUILDINGS, METERS_PER_BUILDING, DAYS, STEP_MIN = 6, 5, 7, 30
random.seed(42)
rng = np.random.default_rng(42)

# (compteur, indice du jour, type)
ANOMALIES = [("M-04", 1, "spike"), ("M-09", 2, "night"), ("M-14", 3, "outage"),
             ("M-21", 4, "overuse"), ("M-27", 5, "evening")]


def profile(hour):
    return np.interp(hour, [0, 5, 7, 9, 17, 19, 22, 24], [0.2, 0.2, 0.6, 1, 1, 0.5, 0.25, 0.2])


def apply_anomaly(kind, hour, v):
    if kind == "spike" and int(hour) == 14:
        return v * 8
    if kind == "night" and hour < 6:
        return v * 6
    if kind == "outage" and 10 <= hour < 16:
        return 0.0
    if kind == "overuse":
        return v * 2
    if kind == "evening" and hour >= 18:
        return v * 3
    return v


# Tables remplies par la simulation et par l'analyse (les comptes et les paramètres ne sont pas touchés).
WIPE = ["readings_by_meter_day", "daily_by_meter", "daily_by_building", "anomalies_by_building",
        "anomaly_events", "notifications_by_user", "recommendations_by_building",
        "monthly_reports", "meters", "buildings"]


def has_data(session):
    return any(session.execute(f"SELECT * FROM {t} LIMIT 1").one() for t in ("readings_by_meter_day", "meters"))


def wipe(session):
    for t in WIPE:
        try:
            session.execute(f"TRUNCATE {t}", timeout=180)
        except Exception as e:                       # table pas encore créée (ex. monthly_reports) : sans importance
            print(f"  (ignoré : {t} -> {type(e).__name__})")
    print("Données simulées supprimées (comptes et paramètres conservés).")


def main():
    try:
        import db
        session = db.get_session()
    except Exception as e:
        sys.exit(f"Impossible de joindre Cassandra ({type(e).__name__}). Vérifiez 'nodetool status' et que la base est créée.")
    if "--reset" in sys.argv:
        wipe(session)
    elif has_data(session):
        print("La base contient déjà des données : AUCUNE donnée ajoutée.\n"
              "Pour repartir de zéro :  python simulator.py --reset")
        return

    surfaces, buildings = {}, []
    for b in range(1, N_BUILDINGS + 1):
        surfaces[f"B{b}"] = random.choice([800, 1200, 2000, 2200, 3200, 4000])
        buildings.append({"building_id": f"B{b}", "name": f"Bâtiment {b}",
                          "city": random.choice(["Casablanca", "Rabat", "Tanger"]),
                          "surface_m2": surfaces[f"B{b}"]})
    for b in buildings:
        requests.post(f"{API}/buildings", json=b, headers=H).raise_for_status()

    start = datetime.combine(datetime.now(timezone.utc).date() - timedelta(days=DAYS), time.min)
    anom = {(m, d): k for m, d, k in ANOMALIES}
    readings, idx = [], 0
    for b in range(1, N_BUILDINGS + 1):
        for _ in range(METERS_PER_BUILDING):
            idx += 1
            mid, bid = f"M-{idx:02d}", f"B{b}"
            requests.post(f"{API}/meters", json={"meter_id": mid, "building_id": bid,
                                                 "location": f"Étage {random.randint(0, 5)}"}, headers=H).raise_for_status()
            factor = surfaces[bid] / 2000 * random.uniform(0.7, 1.3)
            for d in range(DAYS):
                for i in range(24 * 60 // STEP_MIN):
                    ts = start + timedelta(days=d, minutes=i * STEP_MIN)
                    h = ts.hour + ts.minute / 60
                    v = factor * (0.3 + 1.7 * profile(h)) * (1 + rng.normal(0, 0.04))
                    if (mid, d) in anom:
                        v = apply_anomaly(anom[(mid, d)], h, v)
                    readings.append({"meter_id": mid, "ts": ts.isoformat(),
                                     "kwh": round(max(v, 0), 4),
                                     "voltage": round(float(rng.normal(230, 2)), 1)})

    print(f"{len(readings)} mesures générées, envoi à l'API...")
    sent = 0
    for i in range(0, len(readings), 200):
        r = requests.post(f"{API}/readings/batch", json=readings[i:i + 200], headers=H)
        r.raise_for_status()
        sent += r.json()["inserted"]
    print(f"{sent} mesures insérées. Anomalies injectées : {ANOMALIES}")
    print("Étape suivante : dashboard > Paramètres > « Lancer l'analyse maintenant ».")


if __name__ == "__main__":
    main()
