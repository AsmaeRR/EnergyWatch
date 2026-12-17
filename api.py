import json
import math
from contextlib import asynccontextmanager
from datetime import date, datetime, timezone
from typing import List, Literal, Optional
from uuid import UUID

from cassandra.concurrent import execute_concurrent_with_args
from cassandra.util import datetime_from_uuid1
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

import analysis, auth, db, demo_data, detection_compare, monthly_report, notifications, reco_engine
from fastapi.responses import JSONResponse, Response
from auth import current_user, require

Role = Literal["ADMIN", "ANALYST", "MANAGER"]


def seed_demo_users():
    try:
        s = db.get_session()
        if s.execute("SELECT username FROM users LIMIT 1").one():
            return
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        ins = db.prepare("INSERT INTO users (username, full_name, email, user_role, pw, active, created_at) "
                         "VALUES (?,?,?,?,?,true,?)")
        for u, n, r, p in [("admin", "Administrateur", "ADMIN", "admin123"),
                           ("analyst", "Analyste Énergie", "ANALYST", "analyst123"),
                           ("manager", "Responsable Bâtiment", "MANAGER", "manager123")]:
            s.execute(ins, (u, n, f"{u}@energywatch.local", r, auth.hash_password(p), now))
        for b in ("B1", "B2"):
            s.execute(db.prepare("INSERT INTO manager_buildings (username, building_id) VALUES (?,?)"),
                      ("manager", b))
        print("Comptes de démonstration créés : admin/admin123, analyst/analyst123, manager/manager123")
    except Exception as e:
        print("Seed utilisateurs ignoré :", e)


def fix_demo_emails():
    """Comptes de démonstration d'une ancienne base : adresse absente ou ancienne adresse en .local.
    Une vraie adresse saisie par l'utilisateur n'est jamais modifiée."""
    try:
        s = db.get_session()
        for u in ("admin", "analyst", "manager"):
            row = s.execute(db.prepare("SELECT email FROM users WHERE username=?"), (u,)).one()
            if not row:
                continue
            old = (row.email or "").strip().lower()
            new = f"{u}@energywatch.local"
            if old != new and (not old or old.endswith(".local")):
                s.execute(db.prepare("UPDATE users SET email=? WHERE username=?"), (new, u))
    except Exception as e:
        print("Mise à jour des adresses ignorée :", e)


def ensure_tables():
    try:
        s = db.get_session()
        for stmt in ("ALTER TABLE buildings ADD btype text", "ALTER TABLE buildings ADD address text",
                     "ALTER TABLE buildings ADD floors int", "ALTER TABLE meters ADD status text"):
            try:
                s.execute(stmt)
            except Exception:
                pass                      # colonne déjà présente
        s.execute("CREATE TABLE IF NOT EXISTS activity_log (bucket text, id timeuuid, username text, full_name text, "
                  "action text, detail text, PRIMARY KEY ((bucket), id)) WITH CLUSTERING ORDER BY (id DESC)")
        s.execute("CREATE TABLE IF NOT EXISTS monthly_reports (building_id text, month text, created_at timestamp, "
                  "pdf blob, emailed_to text, PRIMARY KEY ((building_id), month)) WITH CLUSTERING ORDER BY (month DESC)")
    except Exception as e:
        print("Création des tables ignorée :", e)


@asynccontextmanager
async def lifespan(app):
    ensure_tables()
    seed_demo_users()
    fix_demo_emails()
    monthly_report.start_scheduler()
    yield


def _clean(o):
    """Remplace NaN / ±inf par null : le JSON strict les refuse (erreur 500 « not JSON compliant »)."""
    if isinstance(o, float):
        return o if math.isfinite(o) else None
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    return o


class SafeJSONResponse(JSONResponse):
    def render(self, content):
        return json.dumps(_clean(content), ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")


app = FastAPI(title="Energy Watch – API", lifespan=lifespan, default_response_class=SafeJSONResponse)


def log_activity(user, action, detail=""):
    """Journal d'activité affiché sur le tableau de bord (jamais bloquant)."""
    try:
        if not user or user.get("role") == "SYSTEM":
            return
        db.get_session().execute(db.prepare(
            "INSERT INTO activity_log (bucket, id, username, full_name, action, detail) VALUES ('all', now(), ?, ?, ?, ?)"),
            (user["username"], user.get("full_name") or user["username"], action, detail))
    except Exception:
        pass


# ======================= Modèles =======================
class Login(BaseModel):
    username: str
    password: str


class PasswordChange(BaseModel):
    old_password: str
    new_password: str = Field(min_length=8)


class UserIn(BaseModel):
    username: str = Field(min_length=3, pattern=r"^[a-zA-Z0-9_.-]+$")
    full_name: str
    email: str = ""
    role: Role
    password: str = Field(min_length=8)
    buildings: List[str] = []


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    role: Optional[Role] = None
    active: Optional[bool] = None
    password: Optional[str] = Field(None, min_length=8)
    buildings: Optional[List[str]] = None


class Building(BaseModel):
    building_id: str
    name: str
    city: str = ""
    surface_m2: int = Field(gt=0)
    btype: Optional[str] = None
    address: Optional[str] = None
    floors: Optional[int] = None


class Meter(BaseModel):
    meter_id: str
    building_id: str
    location: str = ""
    status: Literal["actif", "inactif"] = "actif"


class Reading(BaseModel):
    meter_id: str
    ts: datetime
    kwh: float = Field(ge=0)
    voltage: Optional[float] = None


class Recommendation(BaseModel):
    building_id: str
    title: str
    body: str
    priority: Literal["basse", "moyenne", "haute"] = "moyenne"


class StatusIn(BaseModel):
    status: str


class AnomalyStatus(BaseModel):
    building_id: str
    day: date
    meter_id: str
    status: Literal["nouvelle", "en cours", "résolue", "faux positif"]


class AnomalyEvent(BaseModel):
    building_id: str
    day: date
    meter_id: str
    kind: Literal["commentaire", "signalement"] = "commentaire"
    message: str = Field(min_length=1)


def _utc_naive(ts: datetime) -> datetime:
    if ts.tzinfo is not None:
        ts = ts.astimezone(timezone.utc).replace(tzinfo=None)
    return ts


def meter_building(meter_id):
    row = db.get_session().execute(db.prepare("SELECT building_id FROM meters WHERE meter_id=?"),
                                   (meter_id,)).one()
    if not row:
        raise HTTPException(404, "Compteur inconnu")
    return row.building_id


# ======================= Authentification =======================
@app.get("/health")
def health():
    import time
    t0 = time.time()
    db.get_session().execute("SELECT now() FROM system.local")
    return {"status": "ok", "cassandra_ms": round((time.time() - t0) * 1000)}


FAILED = {}


def _locked(username):
    import time
    if FAILED.get(username, (0, 0))[1] > time.time():
        raise HTTPException(429, "Trop de tentatives : réessayez dans quelques minutes")


def _fail(username):
    import time
    n = FAILED.get(username, (0, 0))[0] + 1
    FAILED[username] = (n, time.time() + 300 if n >= 5 else 0)


def _resolve_username(identifier, password):
    """Accepte le nom d'utilisateur ou l'adresse e-mail.
    Si plusieurs comptes partagent une adresse, on retient celui dont le mot de passe correspond."""
    ident = identifier.strip().lower()
    if "@" not in ident:
        return identifier.strip()
    matches = [r for r in db.get_session().execute("SELECT username, email, pw FROM users")
               if (r.email or "").strip().lower() == ident]
    for r in matches:
        if auth.verify_password(password, r.pw):
            return r.username
    return matches[0].username if matches else ident


@app.post("/auth/login")
def login(body: Login):
    uname = _resolve_username(body.username, body.password)
    _locked(uname)
    row = db.get_session().execute(db.prepare("SELECT pw, active FROM users WHERE username=?"), (uname,)).one()
    if not row or not row.active or not auth.verify_password(body.password, row.pw):
        _fail(uname)
        raise HTTPException(401, "Identifiants incorrects")
    FAILED.pop(uname, None)
    user = auth.load_user(uname)
    log_activity(user, "Connexion")
    return {"token": auth.make_token(uname), "user": user}


@app.get("/auth/me")
def me(user=Depends(current_user)):
    return user


@app.post("/auth/change-password")
def change_password(body: PasswordChange, user=Depends(current_user)):
    s = db.get_session()
    row = s.execute(db.prepare("SELECT pw FROM users WHERE username=?"), (user["username"],)).one()
    if not auth.verify_password(body.old_password, row.pw):
        raise HTTPException(400, "Ancien mot de passe incorrect")
    s.execute(db.prepare("UPDATE users SET pw=? WHERE username=?"),
              (auth.hash_password(body.new_password), user["username"]))
    notifications.push([user["username"]], "Mot de passe modifié", "Votre mot de passe a été changé.", "info")
    return {"ok": True}


# ======================= Utilisateurs (ADMIN) =======================
def _set_buildings(username, ids):
    s = db.get_session()
    s.execute(db.prepare("DELETE FROM manager_buildings WHERE username=?"), (username,))
    for b in ids:
        s.execute(db.prepare("INSERT INTO manager_buildings (username, building_id) VALUES (?,?)"),
                  (username, b))


@app.get("/users")
def users(_=Depends(require("ADMIN"))):
    s = db.get_session()
    out = []
    for r in s.execute("SELECT username, full_name, email, user_role, active FROM users"):
        blds = [x.building_id for x in s.execute(
            db.prepare("SELECT building_id FROM manager_buildings WHERE username=?"), (r.username,))]
        out.append({"username": r.username, "full_name": r.full_name, "email": r.email or "",
                    "role": r.user_role, "active": r.active, "buildings": blds})
    return sorted(out, key=lambda u: u["username"])


@app.post("/users")
def create_user(u: UserIn, admin=Depends(require("ADMIN"))):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    res = db.get_session().execute(db.prepare(
        "INSERT INTO users (username, full_name, email, user_role, pw, active, created_at) "
        "VALUES (?,?,?,?,?,true,?) IF NOT EXISTS"),
        (u.username, u.full_name, u.email, u.role, auth.hash_password(u.password), now))
    if not res.one().applied:
        raise HTTPException(409, "Ce nom d'utilisateur existe déjà")
    if u.role == "MANAGER":
        _set_buildings(u.username, u.buildings)
    log_activity(admin, "Compte utilisateur créé", u.username)
    notifications.push(notifications.recipients(None, ("ADMIN",)), "Nouveau compte créé", f"{u.full_name} ({u.role}) a été ajouté par {admin['full_name']}.", "info")
    return {"ok": True}


@app.put("/users/{username}")
def update_user(username: str, u: UserUpdate, admin=Depends(require("ADMIN"))):
    s = db.get_session()
    if not s.execute(db.prepare("SELECT username FROM users WHERE username=?"), (username,)).one():
        raise HTTPException(404, "Utilisateur inconnu")
    if username == admin["username"] and (u.active is False or (u.role and u.role != "ADMIN")):
        raise HTTPException(400, "Vous ne pouvez pas retirer vos propres droits d'administrateur")
    fields = {"full_name": u.full_name, "email": u.email, "user_role": u.role, "active": u.active}
    if u.password:
        fields["pw"] = auth.hash_password(u.password)
    for col, val in fields.items():
        if val is not None:
            s.execute(f"UPDATE users SET {col}=%s WHERE username=%s", (val, username))
    if u.buildings is not None:
        _set_buildings(username, u.buildings)
    return {"ok": True}


@app.delete("/users/{username}")
def delete_user(username: str, admin=Depends(require("ADMIN"))):
    if username == admin["username"]:
        raise HTTPException(400, "Vous ne pouvez pas supprimer votre propre compte")
    s = db.get_session()
    s.execute(db.prepare("DELETE FROM users WHERE username=?"), (username,))
    s.execute(db.prepare("DELETE FROM manager_buildings WHERE username=?"), (username,))
    s.execute(db.prepare("DELETE FROM notifications_by_user WHERE username=?"), (username,))
    return {"ok": True}


# ======================= Bâtiments et compteurs =======================
@app.get("/buildings")
def buildings(user=Depends(current_user)):
    return analysis.list_buildings(auth.scope(user)).to_dict("records")


@app.post("/buildings")
def add_building(b: Building, user=Depends(auth.admin_or_key)):
    log_activity(user, "Bâtiment ajouté", b.name)
    db.get_session().execute(db.prepare(
        "INSERT INTO buildings (building_id, name, city, surface_m2, btype, address, floors) VALUES (?,?,?,?,?,?,?)"),
        (b.building_id, b.name, b.city, b.surface_m2, b.btype, b.address, b.floors))
    return {"ok": True}


@app.delete("/buildings/{building_id}")
def delete_building(building_id: str, _=Depends(require("ADMIN"))):
    s = db.get_session()
    for m in analysis.list_meters()["meter_id"][analysis.list_meters()["building_id"] == building_id]:
        s.execute(db.prepare("DELETE FROM meters WHERE meter_id=?"), (m,))
    s.execute(db.prepare("DELETE FROM buildings WHERE building_id=?"), (building_id,))
    return {"ok": True}


@app.get("/meters")
def meters(building_id: Optional[str] = None, user=Depends(current_user)):
    df = analysis.list_meters(auth.scope(user))
    if building_id:
        df = df[df["building_id"] == building_id]
    return df.to_dict("records")


_CACHE = {}


def cached(name, ttl, fn, *args):
    import time
    key = (name,) + tuple(repr(a) for a in args)
    hit = _CACHE.get(key)
    if hit and time.time() - hit[0] < ttl:
        return hit[1]
    _CACHE[key] = (time.time(), fn(*args))
    return _CACHE[key][1]


@app.get("/meters/overview")
def meters_overview(user=Depends(current_user)):
    return cached("mo", 60, analysis.meters_overview, auth.scope(user))


@app.get("/dashboard/summary")
def dashboard_summary(user=Depends(current_user)):
    return cached("ds", 120, analysis.dashboard_summary, auth.scope(user))


@app.get("/analysis/summary")
def analysis_summary(user=Depends(require("ADMIN", "ANALYST"))):
    return cached("as", 120, analysis.analysis_summary, auth.scope(user))


@app.get("/consumption/hourly")
def consumption_hourly(start: date, end: date, building_id: Optional[str] = None,
                       meter_id: Optional[str] = None, user=Depends(current_user)):
    if building_id:
        auth.check_building(user, building_id)
    if meter_id:
        auth.check_building(user, meter_building(meter_id))
    return analysis.hourly(auth.scope(user), building_id, meter_id, start, end)


@app.post("/meters")
def add_meter(m: Meter, user=Depends(auth.admin_or_key)):
    log_activity(user, "Compteur ajouté", m.meter_id)
    db.get_session().execute(db.prepare(
        "INSERT INTO meters (meter_id, building_id, location, status) VALUES (?,?,?,?)"),
        (m.meter_id, m.building_id, m.location, m.status))
    return {"ok": True}


@app.post("/meters/{meter_id}/demo-readings")
def demo_readings(meter_id: str, admin=Depends(require("ADMIN"))):
    """Génère des mesures de démonstration pour un compteur (mêmes jours que les données existantes)."""
    s = db.get_session()
    m = s.execute(db.prepare("SELECT building_id FROM meters WHERE meter_id=?"), (meter_id,)).one()
    if not m:
        raise HTTPException(404, "Compteur inconnu")
    b = s.execute(db.prepare("SELECT surface_m2 FROM buildings WHERE building_id=?"), (m.building_id,)).one()
    n = demo_data.generate(meter_id, int(b.surface_m2) if b and b.surface_m2 else 1000)
    log_activity(admin, "Mesures de démonstration générées", meter_id)
    _CACHE.clear()
    return {"inserted": n}


@app.delete("/meters/{meter_id}")
def delete_meter(meter_id: str, _=Depends(require("ADMIN"))):
    db.get_session().execute(db.prepare("DELETE FROM meters WHERE meter_id=?"), (meter_id,))
    return {"ok": True}


# ======================= Ingestion (clé machine) =======================
INSERT_READING = ("INSERT INTO readings_by_meter_day (meter_id, day, ts, kwh, voltage) "
                  "VALUES (?,?,?,?,?)")


@app.post("/readings")
def ingest_one(r: Reading, _=Depends(auth.ingest_key)):
    ts = _utc_naive(r.ts)
    db.get_session().execute(db.prepare(INSERT_READING), (r.meter_id, ts.date(), ts, r.kwh, r.voltage))
    return {"inserted": 1}


@app.post("/readings/batch")
def ingest_batch(readings: List[Reading], _=Depends(auth.ingest_key)):
    params = []
    for r in readings:
        ts = _utc_naive(r.ts)
        params.append((r.meter_id, ts.date(), ts, r.kwh, r.voltage))
    results = execute_concurrent_with_args(db.get_session(), db.prepare(INSERT_READING),
                                           params, concurrency=10, raise_on_first_error=False)
    failed = sum(1 for ok, _ in results if not ok)
    return {"inserted": len(params) - failed, "failed": failed}


# ======================= Consultation des données =======================
@app.get("/meters/{meter_id}/readings")
def readings(meter_id: str, day: date, start: Optional[datetime] = None,
             end: Optional[datetime] = None, user=Depends(current_user)):
    auth.check_building(user, meter_building(meter_id))
    s = db.get_session()
    if start and end:
        rows = s.execute(db.prepare(
            "SELECT ts, kwh, voltage FROM readings_by_meter_day "
            "WHERE meter_id=? AND day=? AND ts>=? AND ts<=? ORDER BY ts ASC"),
            (meter_id, day, _utc_naive(start), _utc_naive(end)))
    else:
        rows = s.execute(db.prepare(
            "SELECT ts, kwh, voltage FROM readings_by_meter_day "
            "WHERE meter_id=? AND day=? ORDER BY ts ASC"), (meter_id, day))
    return [{"ts": r.ts.isoformat(), "kwh": r.kwh, "voltage": r.voltage} for r in rows]


@app.get("/meters/{meter_id}/daily")
def daily(meter_id: str, user=Depends(current_user)):
    auth.check_building(user, meter_building(meter_id))
    rows = db.get_session().execute(db.prepare(
        "SELECT day, kwh, n_readings FROM daily_by_meter WHERE meter_id=? LIMIT 60"), (meter_id,))
    return [{"day": str(r.day), "kwh": r.kwh, "n_readings": r.n_readings} for r in rows]


@app.get("/consumption/daily")
def consumption(building_id: Optional[str] = None, user=Depends(current_user)):
    if building_id:
        auth.check_building(user, building_id)
    return analysis.consumption_rows(auth.scope(user), building_id)


@app.get("/buildings/daily")
def buildings_daily(user=Depends(current_user)):
    rows = analysis.consumption_rows(auth.scope(user))
    if not rows:
        return []
    import pandas as pd
    df = pd.DataFrame(rows).groupby(["building_id", "day"], as_index=False)["kwh"].sum()
    return df.to_dict("records")


@app.get("/buildings/compare")
def compare(user=Depends(current_user)):
    return analysis.compare_buildings(auth.scope(user))


@app.get("/predictions")
def predictions(building_id: Optional[str] = None, horizon: int = 7, user=Depends(current_user)):
    if building_id:
        auth.check_building(user, building_id)
    return cached("fc", 120, analysis.forecast_hourly, auth.scope(user), building_id, max(1, min(horizon, 14)))


# ======================= Analyse et anomalies =======================
@app.post("/analysis/run")
def run(n_days: Optional[int] = None, user=Depends(require("ADMIN", "ANALYST"))):
    log_activity(user, "Analyse lancée")
    _CACHE.clear()
    out = analysis.run_analysis(n_days)
    if "error" in out:
        raise HTTPException(400, out["error"])
    notifications.push([user["username"]], "Analyse terminée", f"{out.get('readings_analyzed', 0)} mesures analysées, {out.get('new_anomalies', 0)} nouvelle(s) anomalie(s).", "info")
    try:
        notifications.check_silent_meters()
    except Exception:
        pass
    return out


@app.get("/anomalies")
def anomalies(user=Depends(current_user)):
    return analysis.list_anomalies(auth.scope(user))


@app.put("/anomalies/status")
def anomaly_status(a: AnomalyStatus, admin=Depends(require("ADMIN"))):
    log_activity(admin, "Anomalie mise à jour", f"{a.meter_id} : {a.status}")
    notifications.push(notifications.recipients(a.building_id, ("MANAGER", "ANALYST")), f"Anomalie mise à jour – {a.building_id}", f"{a.meter_id} ({a.day}) : {a.status}.", "info")
    db.get_session().execute(db.prepare(
        "UPDATE anomalies_by_building SET status=? WHERE building_id=? AND day=? AND meter_id=?"),
        (a.status, a.building_id, a.day, a.meter_id))
    return {"ok": True}


@app.get("/anomalies/events")
def anomaly_events(building_id: Optional[str] = None, day: Optional[date] = None,
                   meter_id: Optional[str] = None, user=Depends(current_user)):
    if building_id:
        auth.check_building(user, building_id)
        ids = [building_id]
    else:
        ids = analysis.list_buildings(auth.scope(user))["building_id"].tolist()
    s = db.get_session()
    stmt = db.prepare("SELECT building_id, day, meter_id, eid, author, kind, message "
                      "FROM anomaly_events WHERE building_id=?")
    out = []
    for b in ids:
        for r in s.execute(stmt, (b,)):
            if (day and r.day.date() != day) or (meter_id and r.meter_id != meter_id):
                continue
            out.append({"building_id": r.building_id, "day": str(r.day), "meter_id": r.meter_id,
                        "author": r.author, "kind": r.kind, "message": r.message,
                        "created_at": datetime_from_uuid1(r.eid).strftime("%Y-%m-%d %H:%M")})
    return sorted(out, key=lambda e: e["created_at"], reverse=True)


@app.post("/anomalies/events")
def add_event(e: AnomalyEvent, user=Depends(current_user)):
    auth.check_building(user, e.building_id)
    if meter_building(e.meter_id) != e.building_id:
        raise HTTPException(400, "Ce compteur n'appartient pas à ce bâtiment")
    db.get_session().execute(db.prepare(
        "INSERT INTO anomaly_events (building_id, day, meter_id, eid, author, kind, message) "
        "VALUES (?,?,?,now(),?,?,?)"),
        (e.building_id, e.day, e.meter_id, user["username"], e.kind, e.message))
    if e.kind == "signalement":
        notifications.push(notifications.recipients(e.building_id, ("ADMIN", "ANALYST")),
                           f"Signalement – {e.building_id}",
                           f"{user['full_name']} signale le compteur {e.meter_id} ({e.day}) : {e.message}",
                           "warning")
    return {"ok": True}


# ======================= Recommandations =======================
@app.get("/recommendations")
def recommendations(building_id: Optional[str] = None, user=Depends(current_user)):
    if building_id:
        auth.check_building(user, building_id)
        ids = [building_id]
    else:
        ids = analysis.list_buildings(auth.scope(user))["building_id"].tolist()
    s = db.get_session()
    stmt = db.prepare("SELECT building_id, rid, title, body, priority, status, author "
                      "FROM recommendations_by_building WHERE building_id=?")
    out = []
    for b in ids:
        for r in s.execute(stmt, (b,)):
            out.append({"building_id": r.building_id, "rid": str(r.rid), "title": r.title,
                        "body": r.body, "priority": r.priority, "status": r.status,
                        "author": r.author,
                        "created_at": datetime_from_uuid1(r.rid).strftime("%Y-%m-%d %H:%M")})
    return sorted(out, key=lambda x: x["created_at"], reverse=True)


@app.post("/recommendations")
def add_recommendation(r: Recommendation, user=Depends(require("ADMIN", "ANALYST"))):
    db.get_session().execute(db.prepare(
        "INSERT INTO recommendations_by_building (building_id, rid, title, body, priority, status, author) "
        "VALUES (?, now(), ?, ?, ?, 'proposée', ?)"),
        (r.building_id, r.title, r.body, r.priority, user["username"]))
    notifications.push(notifications.recipients(r.building_id, ("ADMIN", "MANAGER")),
                       f"Nouvelle recommandation – {r.building_id}", r.title, "info")
    return {"ok": True}


@app.put("/recommendations/{building_id}/{rid}")
def update_recommendation(building_id: str, rid: UUID, s_in: StatusIn, _=Depends(require("ADMIN"))):
    if s_in.status not in ("proposée", "validée", "appliquée", "rejetée"):
        raise HTTPException(400, "Statut invalide")
    db.get_session().execute(db.prepare(
        "UPDATE recommendations_by_building SET status=? WHERE building_id=? AND rid=?"),
        (s_in.status, building_id, rid))
    return {"ok": True}


@app.delete("/recommendations/{building_id}/{rid}")
def delete_recommendation(building_id: str, rid: UUID, _=Depends(require("ADMIN"))):
    db.get_session().execute(db.prepare(
        "DELETE FROM recommendations_by_building WHERE building_id=? AND rid=?"), (building_id, rid))
    return {"ok": True}


# ======================= Notifications =======================
def _notifs(username):
    rows = db.get_session().execute(db.prepare(
        "SELECT nid, title, message, level, is_read FROM notifications_by_user "
        "WHERE username=? LIMIT 100"), (username,))
    return [{"username": username, "id": str(r.nid), "title": r.title, "message": r.message,
             "level": r.level, "is_read": bool(r.is_read),
             "category": ("anomalies" if "anomalie" in (r.title or "").lower() else
                          "compteurs" if "compteur" in (r.title or "").lower() else "systeme"),
             "created_at": datetime_from_uuid1(r.nid).strftime("%Y-%m-%d %H:%M")} for r in rows]


@app.get("/notifications")
def get_notifications(all_users: bool = False, user=Depends(current_user)):
    if all_users:
        if user["role"] != "ADMIN":
            raise HTTPException(403, "Accès refusé pour votre rôle")
        out = []
        for u in db.get_session().execute("SELECT username FROM users"):
            out.extend(_notifs(u.username))
        return sorted(out, key=lambda n: n["created_at"], reverse=True)
    return _notifs(user["username"])


class OneNotif(BaseModel):
    id: UUID


@app.post("/notifications/read-one")
def read_one(body: OneNotif, user=Depends(current_user)):
    db.get_session().execute(db.prepare("UPDATE notifications_by_user SET is_read=true WHERE username=? AND nid=?"),
                             (user["username"], body.id))
    return {"ok": True}


@app.post("/notifications/read")
def read_notifications(user=Depends(current_user)):
    s = db.get_session()
    rows = s.execute(db.prepare("SELECT nid FROM notifications_by_user WHERE username=? LIMIT 200"),
                     (user["username"],))
    upd = db.prepare("UPDATE notifications_by_user SET is_read=true WHERE username=? AND nid=?")
    execute_concurrent_with_args(s, upd, [(user["username"], r.nid) for r in rows])
    return {"ok": True}


# ======================= Paramètres (ADMIN) =======================
@app.get("/settings")
def get_settings(_=Depends(require("ADMIN"))):
    return analysis.get_settings()


@app.put("/settings")
def put_settings(values: dict, admin=Depends(require("ADMIN"))):
    log_activity(admin, "Seuil d'alerte modifié")
    try:
        for k, v in values.items():
            if k in analysis.DEFAULT_SETTINGS:
                float(v)
    except ValueError:
        raise HTTPException(400, "Valeur numérique attendue")
    _CACHE.clear()
    analysis.save_settings(values)
    return {"ok": True}


# ======================= Intelligence artificielle =======================
class GenerateReq(BaseModel):
    building_id: Optional[str] = None


class AnomalyRef(BaseModel):
    building_id: str
    day: date
    meter_id: str


@app.get("/ai/status")
def ai_status(_=Depends(current_user)):
    return {"llm_configured": reco_engine.llm_configured(), "model": reco_engine.MODEL}


@app.post("/recommendations/generate")
def generate_recommendations(req: GenerateReq, user=Depends(require("ADMIN", "ANALYST"))):
    ids = [req.building_id] if req.building_id else analysis.list_buildings()["building_id"].tolist()
    s = db.get_session()
    sel = db.prepare("SELECT title FROM recommendations_by_building WHERE building_id=?")
    ins = db.prepare("INSERT INTO recommendations_by_building (building_id, rid, title, body, priority, status, "
                     "author) VALUES (?, now(), ?, ?, ?, 'proposée', ?)")
    created = skipped = 0
    engines, notes = set(), []
    for bid in ids:
        engine, recos, note = reco_engine.generate_for_building(bid)
        if note:
            notes.append(f"{bid} : {note}")
        if not recos:
            continue
        engines.add(engine)
        known = {r.title.lower() for r in s.execute(sel, (bid,))}
        author = "IA (Claude)" if engine == "claude" else "Moteur d'analyse local"
        new = 0
        for r in recos:
            if r["title"].lower() in known:
                skipped += 1
                continue
            s.execute(ins, (bid, r["title"], r["body"], r["priority"], author))
            created += 1
            new += 1
        if new:
            notifications.push(notifications.recipients(bid, ("ADMIN", "MANAGER")),
                               f"{new} nouvelle(s) recommandation(s) – {bid}", "Générées automatiquement.", "info")
    return {"created": created, "skipped": skipped, "engines": sorted(engines), "notes": notes}


@app.post("/anomalies/explain")
def explain_anomaly(ref: AnomalyRef, user=Depends(current_user)):
    auth.check_building(user, ref.building_id)
    df = analysis.anomalies_raw(None)
    row = df[(df["building_id"] == ref.building_id) & (df["meter_id"] == ref.meter_id) & (df["day"] == ref.day)]
    if row.empty:
        raise HTTPException(404, "Anomalie introuvable")
    a = row.iloc[0]
    rows = db.get_session().execute(db.prepare(
        "SELECT day, kwh FROM daily_by_meter WHERE meter_id=? LIMIT 60"), (ref.meter_id,))
    daily = {r.day.date(): r.kwh for r in rows}
    others = [v for d, v in daily.items() if d != ref.day]
    f = {"meter_id": ref.meter_id, "day": str(ref.day), "kind": a["kind"], "score": float(a["score"]),
         "n_points": int(a["n_points"]), "day_kwh": float(daily.get(ref.day, 0)),
         "avg_other_kwh": float(sum(others) / len(others)) if others else 0.0}
    engine, text = reco_engine.explain(f)
    return {"engine": engine, "text": text}


# ======================= Rapports mensuels PDF =======================
class MonthlyReq(BaseModel):
    building_id: Optional[str] = None
    month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    send: bool = True
    lang: Literal["fr", "en"] = "fr"


@app.get("/reports/monthly")
def list_monthly(building_id: Optional[str] = None, user=Depends(current_user)):
    if building_id:
        auth.check_building(user, building_id)
        ids = [building_id]
    else:
        ids = analysis.list_buildings(auth.scope(user))["building_id"].tolist()
    stmt = db.prepare("SELECT building_id, month, created_at, emailed_to FROM monthly_reports WHERE building_id=?")
    out = []
    for b in ids:
        for r in db.get_session().execute(stmt, (b,)):
            out.append({"building_id": r.building_id, "month": r.month,
                        "created_at": r.created_at.strftime("%Y-%m-%d %H:%M"), "emailed_to": r.emailed_to or ""})
    return sorted(out, key=lambda x: (x["month"], x["building_id"]), reverse=True)


@app.get("/reports/monthly/{building_id}/{month}/pdf")
def monthly_pdf(building_id: str, month: str, user=Depends(current_user)):
    auth.check_building(user, building_id)
    row = db.get_session().execute(db.prepare(
        "SELECT pdf FROM monthly_reports WHERE building_id=? AND month=?"), (building_id, month)).one()
    if not row:
        raise HTTPException(404, "Rapport introuvable")
    return Response(content=bytes(row.pdf), media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="rapport_{building_id}_{month}.pdf"'})


@app.post("/reports/monthly/generate")
def generate_monthly(req: MonthlyReq, user=Depends(require("ADMIN", "ANALYST"))):
    ids = [req.building_id] if req.building_id else analysis.list_buildings()["building_id"].tolist()
    done, empty = [], []
    for b in ids:
        r = monthly_report.generate_and_store(b, req.month, req.send, req.lang)
        (done if r else empty).append(r or b)
    return {"generated": done, "no_data": empty}


# ======================= Comparaison des méthodes de détection =======================
@app.get("/analysis/compare-methods")
def compare_methods(_=Depends(require("ADMIN", "ANALYST"))):
    res = detection_compare.run()
    if not res:
        raise HTTPException(400, "Aucune mesure disponible")
    return res


@app.get("/activity")
def activity(limit: int = 8, _=Depends(require("ADMIN", "ANALYST"))):
    rows = db.get_session().execute(db.prepare("SELECT id, username, full_name, action, detail FROM activity_log WHERE bucket='all' LIMIT 30"))
    return [{"action": r.action, "detail": r.detail or "", "who": r.full_name or r.username,
             "at": datetime_from_uuid1(r.id).strftime("%Y-%m-%d %H:%M")} for r in list(rows)[:max(1, min(limit, 30))]]


@app.post("/notifications/test")
def test_notification(user=Depends(current_user)):
    """Envoie une notification de test à l'utilisateur connecté (vérifie la cloche)."""
    notifications.push([user["username"]], "Notification de test", "Si vous lisez ce message, les notifications fonctionnent.", "info")
    return {"ok": True}
