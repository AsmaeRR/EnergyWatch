from datetime import datetime, timedelta, timezone
import numpy as np
import pandas as pd
from cassandra.concurrent import execute_concurrent_with_args
import db
import notifications

DEFAULT_SETTINGS = {"z_threshold": "6.0", "low_ratio": "0.1", "analysis_days": "8",
                    "tariff_mad_kwh": "1.2", "co2_kg_kwh": "0.6", "monthly_report_auto": "1",
                    "silent_hours": "6", "objective_kwh_per_meter": "600"}


# ---------- paramètres ----------
def get_settings():
    rows = db.get_session().execute("SELECT key, value FROM settings")
    cfg = dict(DEFAULT_SETTINGS)
    cfg.update({r.key: r.value for r in rows})
    return cfg


def save_settings(values):
    stmt = db.prepare("INSERT INTO settings (key, value) VALUES (?, ?)")
    for k, v in values.items():
        if k in DEFAULT_SETTINGS:
            db.get_session().execute(stmt, (k, str(v)))


# ---------- référentiels ----------
def today_utc():
    return datetime.now(timezone.utc).date()


def list_buildings(allowed=None):
    rows = db.get_session().execute("SELECT building_id, name, city, surface_m2, btype, address, floors FROM buildings")
    df = pd.DataFrame(list(rows), columns=["building_id", "name", "city", "surface_m2", "btype", "address", "floors"])
    df["btype"] = df["btype"].fillna("Non renseigné")
    df["address"] = df["address"].fillna(df["city"]).fillna("")
    # étages inconnus -> None (et non NaN, qui fait échouer la sérialisation JSON)
    df["floors"] = pd.Series([None if pd.isna(x) else int(x) for x in df["floors"]], index=df.index, dtype=object)
    if allowed is not None:
        df = df[df["building_id"].isin(allowed)]
    return df.sort_values("building_id").reset_index(drop=True)


def list_meters(allowed=None):
    rows = db.get_session().execute("SELECT meter_id, building_id, location, status FROM meters")
    df = pd.DataFrame(list(rows), columns=["meter_id", "building_id", "location", "status"])
    df["status"] = df["status"].fillna("actif")
    if allowed is not None:
        df = df[df["building_id"].isin(allowed)]
    return df.sort_values("meter_id").reset_index(drop=True)


# ---------- lecture / calculs ----------
def fetch_readings(meter_ids, days):
    stmt = db.prepare("SELECT meter_id, ts, kwh, voltage FROM readings_by_meter_day "
                      "WHERE meter_id=? AND day=?")
    params = [(m, d) for m in meter_ids for d in days]
    results = execute_concurrent_with_args(db.get_session(), stmt, params, concurrency=10, raise_on_first_error=False)
    rows = []
    for ok, res in results:
        if ok:
            rows.extend(res)
    df = pd.DataFrame(rows, columns=["meter_id", "ts", "kwh", "voltage"])
    if not df.empty:
        df["ts"] = pd.to_datetime(df["ts"])
        df["day"] = df["ts"].dt.date
        df = df.sort_values(["meter_id", "ts"]).reset_index(drop=True)
    return df


def daily_consumption(df):
    out = (df.groupby(["meter_id", "day"])
             .agg(kwh=("kwh", "sum"), n_readings=("kwh", "size")).reset_index())
    out["kwh"] = out["kwh"].round(3)
    return out


def detect_anomalies(df, z_thr=6.0, low_ratio=0.1):
    """Z-score robuste (médiane/MAD) par compteur et par créneau de 30 min."""
    d = df.copy()
    d["slot"] = d["ts"].dt.hour * 2 + d["ts"].dt.minute // 30
    keys = [d["meter_id"], d["slot"]]
    d["med"] = d.groupby(["meter_id", "slot"])["kwh"].transform("median")
    d["mad"] = (d["kwh"] - d["med"]).abs().groupby(keys).transform("median")
    scale = np.maximum(1.4826 * d["mad"], 0.05 * d["med"]).clip(lower=0.01)
    d["z"] = (d["kwh"] - d["med"]) / scale
    d["high"] = d["z"] > z_thr
    d["low"] = (d["kwh"] < low_ratio * d["med"]) & (d["med"] > 0.2)
    flagged = d[d["high"] | d["low"]]
    res = []
    for (m, day), g in flagged.groupby(["meter_id", "day"]):
        if g["low"].sum() >= g["high"].sum():
            kind = "coupure / consommation nulle"
        elif len(g) <= 2:
            kind = "pic ponctuel"
        elif (g["ts"].dt.hour < 6).mean() >= 0.5:
            kind = "consommation nocturne"
        else:
            kind = "surconsommation prolongée"
        res.append({"meter_id": m, "day": day, "kind": kind,
                    "score": round(float(g["z"].abs().max()), 1), "n_points": int(len(g))})
    return pd.DataFrame(res, columns=["meter_id", "day", "kind", "score", "n_points"])


def _to_date(x):
    return x.date() if hasattr(x, "date") else x


def anomalies_raw(allowed=None):
    s = db.get_session()
    stmt = db.prepare("SELECT building_id, day, meter_id, kind, score, n_points, status "
                      "FROM anomalies_by_building WHERE building_id=?")
    rows = []
    for b in list_buildings(allowed)["building_id"]:
        rows.extend(s.execute(stmt, (b,)))
    df = pd.DataFrame(rows, columns=["building_id", "day", "meter_id", "kind", "score",
                                     "n_points", "status"])
    if not df.empty:
        df["day"] = df["day"].map(_to_date)
        df["status"] = df["status"].fillna("nouvelle")
    return df


SILENCE_KINDS = ("compteur silencieux", "aucune donnée reçue")


def silence_anomalies():
    """Compteurs actifs qui n'ont jamais transmis (« aucune donnée reçue ») ou qui se sont tus
    (« compteur silencieux ») -> lignes d'anomalie au même format que detect_anomalies.
    Retourne (DataFrame, jour de référence). Les compteurs « inactif » sont ignorés."""
    rows = meters_overview()
    stamps = {r["meter_id"]: pd.Timestamp(r["last_ts"]) for r in rows if r["last_ts"]}
    ref = max(stamps.values()) if stamps else None
    day = ref.date() if ref is not None else today_utc()
    res = []
    for r in rows:
        if r["pending"]:
            res.append({"meter_id": r["meter_id"], "day": day, "kind": "aucune donnée reçue", "score": 40.0, "n_points": 0})
        elif r["silent"]:
            hours = (ref - stamps[r["meter_id"]]).total_seconds() / 3600
            res.append({"meter_id": r["meter_id"], "day": day, "kind": "compteur silencieux",
                        "score": round(min(95.0, 25 + 1.5 * hours), 1), "n_points": 0})
    return pd.DataFrame(res, columns=["meter_id", "day", "kind", "score", "n_points"]), day


def list_anomalies(allowed=None):
    df = anomalies_raw(allowed)
    if df.empty:
        return []
    df = df.sort_values(["day", "meter_id"], ascending=[False, True])
    df["day"] = df["day"].astype(str)
    return df.to_dict("records")


def run_analysis(n_days=None):
    cfg = get_settings()
    n_days = n_days or int(float(cfg["analysis_days"]))
    meters = list_meters()
    if meters.empty:
        return {"error": "aucun compteur"}
    end = today_utc()
    days = [end - timedelta(days=i) for i in range(n_days)]
    df = fetch_readings(meters["meter_id"].tolist(), days)
    if df.empty:
        return {"error": "aucune mesure"}

    bmap = dict(zip(meters["meter_id"], meters["building_id"]))
    daily = daily_consumption(df)
    anomalies = detect_anomalies(df, float(cfg["z_threshold"]), float(cfg["low_ratio"]))
    existing = {(r.meter_id, r.day) for r in anomalies_raw().itertuples()}

    s = db.get_session()
    p1 = db.prepare("INSERT INTO daily_by_meter (meter_id, day, kwh, n_readings) VALUES (?,?,?,?)")
    p2 = db.prepare("INSERT INTO daily_by_building (building_id, day, meter_id, kwh) VALUES (?,?,?,?)")
    execute_concurrent_with_args(s, p1, [(r.meter_id, r.day, r.kwh, int(r.n_readings))
                                         for r in daily.itertuples()])
    execute_concurrent_with_args(s, p2, [(bmap[r.meter_id], r.day, r.meter_id, r.kwh)
                                         for r in daily.itertuples()])

    # silence / compteur sans données : traité comme une anomalie (calculé après l'écriture des consommations)
    silence, silence_day = silence_anomalies()
    if not silence.empty:
        anomalies = pd.concat([anomalies, silence], ignore_index=True)

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    p_new = db.prepare("INSERT INTO anomalies_by_building (building_id, day, meter_id, kind, score, "
                       "n_points, status, detected_at) VALUES (?,?,?,?,?,?,'nouvelle',?)")
    p_old = db.prepare("INSERT INTO anomalies_by_building (building_id, day, meter_id, kind, score, "
                       "n_points, detected_at) VALUES (?,?,?,?,?,?,?)")
    n_new = 0
    for r in anomalies.itertuples():
        if (r.meter_id, r.day) in existing:
            s.execute(p_old, (bmap[r.meter_id], r.day, r.meter_id, r.kind, r.score, r.n_points, now))
        else:
            s.execute(p_new, (bmap[r.meter_id], r.day, r.meter_id, r.kind, r.score, r.n_points, now))
            n_new += 1
            notifications.push(
                notifications.recipients(bmap[r.meter_id]),
                f"Nouvelle anomalie – {bmap[r.meter_id]}",
                f"Compteur {r.meter_id} le {r.day} : {r.kind} (score {r.score}).", "warning")
    # une alerte de silence résolue (compteur redevenu actif, inactif ou supprimé) disparaît à l'analyse suivante
    flagged = set(silence["meter_id"]) if not silence.empty else set()
    p_del = db.prepare("DELETE FROM anomalies_by_building WHERE building_id=? AND day=? AND meter_id=?")
    for r in anomalies_raw().itertuples():
        if r.kind in SILENCE_KINDS and r.day == silence_day and r.meter_id not in flagged:
            s.execute(p_del, (r.building_id, r.day, r.meter_id))
    return {"readings_analyzed": int(len(df)), "daily_rows": int(len(daily)),
            "anomalies_detected": int(len(anomalies)), "new_anomalies": n_new}


# ---------- comparaisons ----------
def building_daily(allowed=None):
    s = db.get_session()
    stmt = db.prepare("SELECT building_id, day, meter_id, kwh FROM daily_by_building WHERE building_id=?")
    rows = []
    for b in list_buildings(allowed)["building_id"]:
        rows.extend(s.execute(stmt, (b,)))
    df = pd.DataFrame(rows, columns=["building_id", "day", "meter_id", "kwh"])
    if not df.empty:
        df["day"] = df["day"].map(_to_date)
    return df


def consumption_rows(allowed=None, building_id=None):
    df = building_daily(allowed)
    if building_id:
        df = df[df["building_id"] == building_id]
    if df.empty:
        return []
    df = df.sort_values(["day", "building_id", "meter_id"])
    df["day"] = df["day"].astype(str)
    return df.to_dict("records")


def compare_buildings(allowed=None):
    bd = building_daily(allowed)
    if bd.empty:
        return []
    b = list_buildings(allowed).set_index("building_id")
    tot = bd.groupby("building_id").agg(total_kwh=("kwh", "sum"),
                                        n_meters=("meter_id", "nunique"),
                                        n_days=("day", "nunique"))
    tot["avg_daily_kwh"] = tot["total_kwh"] / tot["n_days"]
    tot["surface_m2"] = b["surface_m2"]
    tot["kwh_per_m2_day"] = tot["avg_daily_kwh"] / tot["surface_m2"]
    tot["name"] = b["name"]
    return (tot.round(3).reset_index()
               .sort_values("kwh_per_m2_day", ascending=False).to_dict("records"))


# ---------- prédictions ----------
def forecast(allowed=None, building_id=None, horizon=7):
    bd = building_daily(allowed)
    if building_id:
        bd = bd[bd["building_id"] == building_id]
    if bd.empty:
        return {"history": [], "forecast": []}
    s = bd.groupby("day")["kwh"].sum().sort_index()
    hist = [{"day": str(d), "kwh": round(float(v), 2)} for d, v in s.items()]
    if len(s) < 3:
        return {"history": hist, "forecast": []}
    y = s.values.astype(float)
    med = np.median(y)
    mad = max(1.4826 * np.median(np.abs(y - med)), 0.01 * med)
    y_fit = np.where(np.abs(y - med) > 3 * mad, med, y)      # jours aberrants neutralisés
    x = np.arange(len(y))
    a, b = np.polyfit(x, y_fit, 1)
    sd = float(np.std(y_fit - (a * x + b), ddof=1))
    mape = None
    if len(y) >= 4:
        xb = np.arange(len(y) - 1)
        ab, bb = np.polyfit(xb, y_fit[:-1], 1)
        pred = max(ab * (len(y) - 1) + bb, 0)
        mape = round(abs(pred - y[-1]) / y[-1] * 100, 1) if y[-1] else None
    last = s.index[-1]
    out = []
    for i in range(1, horizon + 1):
        v = max(a * (len(y) - 1 + i) + b, 0)
        out.append({"day": str(last + timedelta(days=i)), "kwh": round(float(v), 2),
                    "low": round(max(float(v) - 1.96 * sd, 0), 2),
                    "high": round(float(v) + 1.96 * sd, 2)})
    return {"history": hist, "forecast": out, "mape": mape}


# ---------- vues agrégées pour le tableau de bord ----------
def meters_overview(allowed=None):
    s = db.get_session()
    cfg = get_settings()
    meters = list_meters(allowed)
    d_stmt = db.prepare("SELECT day, kwh FROM daily_by_meter WHERE meter_id=? LIMIT 7")
    r_stmt = db.prepare("SELECT ts, kwh FROM readings_by_meter_day WHERE meter_id=? AND day=? LIMIT 1")
    an = anomalies_raw(allowed)
    cnt = an.groupby("meter_id").size().to_dict() if not an.empty else {}
    rows = []
    for m in meters.itertuples():
        days = list(s.execute(d_stmt, (m.meter_id,)))
        last = s.execute(r_stmt, (m.meter_id, days[0].day)).one() if days else None
        rows.append({"meter_id": m.meter_id, "building_id": m.building_id, "location": m.location or "",
                     "status": m.status, "kwh_7d": round(sum(x.kwh for x in days), 1),
                     "last_ts": last.ts if last else None, "last_kwh": round(last.kwh, 2) if last else None,
                     "anomalies": int(cnt.get(m.meter_id, 0))})
    stamps = [r["last_ts"] for r in rows if r["last_ts"]]
    ref = max(stamps) if stamps else None
    for r in rows:
        # « en attente » : compteur actif qui n'a encore transmis aucune mesure (ex. compteur tout juste créé)
        r["pending"] = bool(r["status"] == "actif" and r["last_ts"] is None)
        # « silencieux » : compteur qui transmettait et s'est tu depuis plus de silent_hours
        r["silent"] = bool(ref and r["status"] == "actif" and r["last_ts"] is not None and
                           (ref - r["last_ts"]).total_seconds() > float(cfg["silent_hours"]) * 3600)
        r["last_ts"] = r["last_ts"].strftime("%Y-%m-%d %H:%M") if r["last_ts"] else ""
    return rows


def _week(allowed):
    bd = building_daily(allowed)
    meters = list_meters(allowed)
    if bd.empty:
        return bd, pd.DataFrame(), meters
    days = sorted(bd["day"].unique())[-7:]
    return bd, fetch_readings(meters["meter_id"].tolist(), days), meters


def dashboard_summary(allowed=None):
    cfg = get_settings()
    bd, rd, meters = _week(allowed)
    if bd.empty:
        return {}
    tot = bd.groupby("day")["kwh"].sum().sort_index()
    last_day = tot.index[-1]
    last = float(tot.iloc[-1])
    prev = float(tot.iloc[-2]) if len(tot) > 1 else None
    peak, ingest, n_last, last_ts, heat = None, None, 0, "", []
    if not rd.empty:
        ld = rd[rd["day"] == last_day]
        if not ld.empty:
            r = ld.loc[ld["kwh"].idxmax()]
            peak = {"kwh": round(float(r["kwh"]), 2), "ts": r["ts"].strftime("%Y-%m-%d %H:%M"), "meter_id": r["meter_id"]}
        n_last = int(len(ld))
        ingest = round(min(n_last / max(len(meters) * 48, 1) * 100, 100), 1)
        last_ts = rd["ts"].max().strftime("%Y-%m-%d %H:%M")
        h = rd.groupby([rd["ts"].dt.date, rd["ts"].dt.hour])["kwh"].sum()
        heat = [{"day": str(d), "hour": int(hh), "kwh": round(float(v), 2)} for (d, hh), v in h.items()]
    week = float(tot.tail(7).sum())
    target = float(cfg["objective_kwh_per_meter"]) * max(len(meters), 1)
    return {"last_day": str(last_day), "last_kwh": round(last, 1),
            "delta_pct": round((last / prev - 1) * 100, 1) if prev else None,
            "spark": [round(float(v), 1) for v in tot.tail(7).values],
            "cost": round(last * float(cfg["tariff_mad_kwh"]), 1), "co2": round(last * float(cfg["co2_kg_kwh"]), 1),
            "peak": peak, "week_kwh": round(week, 1), "objective_kwh": round(target, 1),
            "objective_pct": round(week / target * 100, 1) if target else None,
            "silent": [m["meter_id"] for m in meters_overview(allowed) if m["silent"]],
            "ingestion_pct": ingest, "readings_last_day": n_last, "last_reading": last_ts, "heatmap": heat}


def analysis_summary(allowed=None):
    bd, rd, meters = _week(allowed)
    if bd.empty:
        return {}
    b = list_buildings(allowed).set_index("building_id")
    per = bd.groupby("building_id")["kwh"].sum().sort_values(ascending=False)
    total = float(per.sum())
    off, peak, profile, stats, heat = None, None, [], [], []
    if not rd.empty:
        ts = rd["ts"]
        offmask = (ts.dt.dayofweek >= 5) | (ts.dt.hour < 8) | (ts.dt.hour >= 18)
        off = round(float(rd.loc[offmask, "kwh"].sum() / rd["kwh"].sum() * 100), 1)
        r = rd.loc[rd["kwh"].idxmax()]
        peak = {"kwh": round(float(r["kwh"]), 2), "ts": r["ts"].strftime("%Y-%m-%d %H:%M")}
        ht = rd.groupby(ts.dt.floor("h"))["kwh"].sum()
        hp = pd.DataFrame({"v": ht.values, "we": ht.index.dayofweek >= 5, "h": ht.index.hour}).groupby(["we", "h"])["v"].mean()
        profile = [{"hour": h, "kind": "weekend" if we else "weekday", "kwh": round(float(v), 2)} for (we, h), v in hp.items()]
        h2 = rd.groupby([ts.dt.date, ts.dt.hour])["kwh"].sum()
        heat = [{"day": str(d), "hour": int(hh), "kwh": round(float(v), 2)} for (d, hh), v in h2.items()]
        mb = meters.set_index("meter_id")["building_id"]
        rd = rd.assign(bid=rd["meter_id"].map(mb), off=offmask)
        for bid, g in rd.groupby("bid"):
            hb = g.groupby(g["ts"].dt.floor("h"))["kwh"].sum()
            pk = hb.idxmax()
            tb = float(g["kwh"].sum())
            nm = int((meters["building_id"] == bid).sum()) or 1
            stats.append({"building": b.loc[bid, "name"], "total": round(tb, 1), "share": round(tb / total * 100, 1) if total else 0,
                          "mean_hourly": round(float(hb.mean()), 2), "std_hourly": round(float(hb.std()), 2),
                          "peak_kwh": round(float(hb.max()), 1), "peak_ts": pk.strftime("%Y-%m-%d %H:%M"),
                          "off_pct": round(float(g.loc[g["off"], "kwh"].sum() / tb * 100), 1) if tb else 0,
                          "per_meter": round(tb / nm, 1), "per_m2": round(tb / float(b.loc[bid, "surface_m2"]), 2)})
    return {"top_building": b.loc[per.index[0], "name"], "top_share": round(float(per.iloc[0]) / total * 100, 1),
            "avg_meter_day": round(total / (max(len(meters), 1) * len(bd["day"].unique())), 1),
            "off_hours_pct": off, "peak": peak, "profile": profile, "heatmap": heat, "stats": sorted(stats, key=lambda s: -s["total"]),
            "share": [{"building": b.loc[i, "name"], "kwh": round(float(v), 1)} for i, v in per.items()]}


def forecast_hourly(allowed=None, building_id=None, horizon=7):
    """Modèle de référence : profil horaire médian par type de jour (ouvré / week-end)."""
    cfg = get_settings()
    meters = list_meters(allowed)
    if building_id:
        meters = meters[meters["building_id"] == building_id]
    bd = building_daily(allowed)
    if building_id:
        bd = bd[bd["building_id"] == building_id]
    if bd.empty or meters.empty:
        return {}
    rd = fetch_readings(meters["meter_id"].tolist(), sorted(bd["day"].unique())[-10:])
    if rd.empty:
        return {}
    hs = rd.groupby(rd["ts"].dt.floor("h"))["kwh"].sum()
    hs = hs.reindex(pd.date_range(hs.index.min(), hs.index.max(), freq="h")).interpolate().bfill()

    def profile(s):
        df = pd.DataFrame({"v": s.values, "we": s.index.dayofweek >= 5, "h": s.index.hour})
        return df.groupby(["we", "h"])["v"].median(), df.groupby("h")["v"].median()

    def predict(idx, prof):
        pw, pa = prof
        return [float(pw.get((d.dayofweek >= 5, d.hour), pa.get(d.hour, 0.0))) for d in idx]

    out = {"history": [], "forecast": [], "backtest": [], "daily": [], "mape": None}
    if len(hs) > 72:
        train, test = hs.iloc[:-48], hs.iloc[-48:]
        pred = predict(test.index, profile(train))
        nz = test.values > 0
        out["mape"] = round(float((abs(test.values[nz] - pd.Series(pred, index=test.index).values[nz]) / test.values[nz]).mean() * 100), 1)
        out["backtest"] = [{"ts": k.strftime("%Y-%m-%d %H:%M"), "actual": round(float(a), 2), "pred": round(p, 2)}
                           for k, a, p in zip(test.index, test.values, pred)]
    prof = profile(hs)
    fidx = pd.date_range(hs.index[-1] + pd.Timedelta(hours=1), periods=24 * horizon, freq="h")
    fv = predict(fidx, prof)
    out["history"] = [{"ts": k.strftime("%Y-%m-%d %H:%M"), "kwh": round(float(v), 2)} for k, v in hs.tail(24 * 7).items()]
    out["forecast"] = [{"ts": k.strftime("%Y-%m-%d %H:%M"), "kwh": round(v, 2)} for k, v in zip(fidx, fv)]
    fd = pd.Series(fv, index=fidx).groupby(fidx.date).sum()
    tariff = float(cfg["tariff_mad_kwh"])
    first_full = hs.index[-1].date() + pd.Timedelta(days=1)
    out["daily"] = [{"day": str(d), "kwh": round(float(v), 1), "cost": round(float(v) * tariff, 1),
                     "kind": "weekend" if pd.Timestamp(d).dayofweek >= 5 else "weekday"} for d, v in fd.items() if d >= first_full]
    real_daily = hs.groupby(hs.index.date).sum()
    last_real = float(real_daily.iloc[-2]) if len(real_daily) > 1 else float(real_daily.iloc[-1])
    if out["daily"]:
        out["tomorrow"] = out["daily"][0]
        out["tomorrow_delta"] = round((out["daily"][0]["kwh"] / last_real - 1) * 100, 1) if last_real else None
        tot = sum(d["kwh"] for d in out["daily"])
        ref = float(real_daily.tail(len(out["daily"])).sum())
        out["total_kwh"], out["total_delta"] = round(tot, 1), (round((tot / ref - 1) * 100, 1) if ref else None)
        out["total_cost"] = round(tot * tariff, 1)
        pk = max(fv)
        out["peak"] = {"kwh": round(pk, 1), "ts": fidx[fv.index(pk)].strftime("%Y-%m-%d %H:%M")}
    return out


def hourly(allowed=None, building_id=None, meter_id=None, start=None, end=None):
    meters = list_meters(allowed)
    if building_id:
        meters = meters[meters["building_id"] == building_id]
    if meter_id:
        meters = meters[meters["meter_id"] == meter_id]
    days = pd.date_range(start, end).date.tolist()[:31]
    rd = fetch_readings(meters["meter_id"].tolist(), days)
    if rd.empty:
        return []
    h = rd.groupby(rd["ts"].dt.floor("h"))["kwh"].sum()
    return [{"ts": k.strftime("%Y-%m-%d %H:%M"), "kwh": round(float(v), 2)} for k, v in h.items()]
