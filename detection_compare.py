"""Compare 4 méthodes de détection sur les mesures, avec la vérité terrain connue du simulateur."""
import time
import numpy as np
import pandas as pd

# (compteur, décalage en jours depuis le 1er jour de données) = anomalies injectées par simulator.py
GROUND_TRUTH = [("M-04", 1), ("M-09", 2), ("M-14", 3), ("M-21", 4), ("M-27", 5)]


def _slots(df):
    d = df.copy()
    d["slot"] = d["ts"].dt.hour * 2 + d["ts"].dt.minute // 30
    d["day"] = d["ts"].dt.date
    return d


def m_robust(df):
    import analysis
    a = analysis.detect_anomalies(df.assign(day=df["ts"].dt.date), 6.0, 0.1)
    return set(zip(a["meter_id"], a["day"]))


def m_zscore(df):
    d = _slots(df)
    g = d.groupby("meter_id")["kwh"]
    z = (d["kwh"] - g.transform("mean")) / g.transform("std")
    f = d[z.abs() > 3]
    return set(zip(f["meter_id"], f["day"]))


def m_static(df):
    d = _slots(df)
    f = d[d["kwh"] > 2.4 * d.groupby("meter_id")["kwh"].transform("mean")]
    return set(zip(f["meter_id"], f["day"]))


def m_iforest(df):
    from sklearn.ensemble import IsolationForest
    d = _slots(df)
    d["ratio"] = d["kwh"] / d.groupby("meter_id")["kwh"].transform("mean")
    d["hs"] = np.sin(2 * np.pi * d["slot"] / 48)
    d["hc"] = np.cos(2 * np.pi * d["slot"] / 48)
    model = IsolationForest(n_estimators=100, contamination=0.01, random_state=42)
    d["flag"] = model.fit_predict(d[["ratio", "hs", "hc"]]) == -1
    cnt = d[d["flag"]].groupby(["meter_id", "day"]).size()
    return {k for k, v in cnt.items() if v >= 2}


METHODS = [
    ("Z-score robuste (médiane/MAD par créneau)", "Méthode retenue : écart à la médiane du même créneau horaire.", m_robust),
    ("Z-score classique (|z| > 3)", "Écart à la moyenne globale du compteur, sensible aux valeurs extrêmes.", m_zscore),
    ("Seuil statique (2,4 × moyenne)", "Seuil fixe par compteur, ignore le profil horaire.", m_static),
    ("Isolation Forest (apprentissage non supervisé)", "Modèle sklearn, 1 % de contamination, ≥ 2 points par jour.", m_iforest),
]


def evaluate(df):
    """df : meter_id, ts, kwh. Retourne la liste des résultats par méthode."""
    start = df["ts"].dt.date.min()
    truth = {(m, start + pd.Timedelta(days=o)) for m, o in GROUND_TRUTH}
    truth = {(m, d if not hasattr(d, "date") else d.date()) for m, d in truth}
    out = []
    for name, desc, fn in METHODS:
        t0 = time.time()
        try:
            found = fn(df)
            err = None
        except Exception as e:                      # ex. scikit-learn absent
            found, err = set(), f"{type(e).__name__}"
        sec = time.time() - t0
        tp, fp, fn_ = len(found & truth), len(found - truth), len(truth - found)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn_) if tp + fn_ else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        out.append({"method": name, "description": desc, "tp": tp, "fp": fp, "fn": fn_,
                    "precision": round(prec, 3), "recall": round(rec, 3), "f1": round(f1, 3),
                    "seconds": round(sec, 2), "error": err,
                    "missed": sorted(f"{m} {d}" for m, d in truth - found),
                    "false_alarms": sorted(f"{m} {d}" for m, d in found - truth)})
    return out


def run():
    import analysis
    meters = analysis.list_meters()
    days = [analysis.today_utc() - pd.Timedelta(days=i) for i in range(30)]
    df = analysis.fetch_readings(meters["meter_id"].tolist(), days)
    if df.empty:
        return []
    return evaluate(df)
