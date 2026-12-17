"""Mesures de démonstration pour un compteur qui n'a encore transmis aucune donnée.

Les mesures couvrent exactement les mêmes jours que les données déjà simulées (sinon le compteur serait
jugé « silencieux » par rapport aux autres) et sont écrites aux mêmes clés (compteur, jour, heure) :
relancer la génération pour un même compteur remplace ses mesures sans jamais en ajouter en double."""
import zlib
from datetime import datetime, time, timedelta

import numpy as np
from cassandra.concurrent import execute_concurrent_with_args

import analysis
import db

INSERT = "INSERT INTO readings_by_meter_day (meter_id, day, ts, kwh, voltage) VALUES (?,?,?,?,?)"
STEP_MIN = 30


def profile(hour):
    return np.interp(hour, [0, 5, 7, 9, 17, 19, 22, 24], [0.2, 0.2, 0.6, 1, 1, 0.5, 0.25, 0.2])


def dataset_days():
    """Jours déjà présents dans la base ; à défaut, les 7 jours qui précèdent aujourd'hui."""
    rows = db.get_session().execute("SELECT DISTINCT meter_id, day FROM readings_by_meter_day")
    days = sorted({analysis._to_date(r.day) for r in rows})
    if not days:
        end = analysis.today_utc()
        days = [end - timedelta(days=i) for i in range(7, 0, -1)]
    return days


def generate(meter_id, surface_m2):
    rng = np.random.default_rng(zlib.crc32(meter_id.encode()))      # mêmes valeurs à chaque appel
    factor = surface_m2 / 2000 * rng.uniform(0.7, 1.3)
    params = []
    for day in dataset_days():
        start = datetime.combine(day, time.min)
        for i in range(24 * 60 // STEP_MIN):
            ts = start + timedelta(minutes=i * STEP_MIN)
            h = ts.hour + ts.minute / 60
            v = factor * (0.3 + 1.7 * profile(h)) * (1 + rng.normal(0, 0.04))
            params.append((meter_id, day, ts, round(max(float(v), 0.0), 4), round(float(rng.normal(230, 2)), 1)))
    results = execute_concurrent_with_args(db.get_session(), db.prepare(INSERT), params,
                                           concurrency=10, raise_on_first_error=False)
    return len(params) - sum(1 for ok, _ in results if not ok)
