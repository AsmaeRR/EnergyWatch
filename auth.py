import base64, hashlib, hmac, json, os, secrets, time
from typing import Optional
from fastapi import Depends, Header, HTTPException
import db

SECRET = os.getenv("APP_SECRET", "change-me-in-production").encode()
INGEST_KEY = os.getenv("INGEST_KEY", "dev-ingest-key")
TOKEN_TTL = 8 * 3600


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()
    return f"{salt}${digest}"


def verify_password(password, stored):
    salt = stored.split("$")[0]
    return hmac.compare_digest(hash_password(password, salt), stored)


def make_token(username, purpose=None, ttl=TOKEN_TTL, extra=None):
    """Jeton signé. Un jeton avec un « purpose » ne peut pas servir de jeton de session (voir current_user)."""
    payload = base64.urlsafe_b64encode(
        json.dumps({"u": username, "p": purpose, "exp": int(time.time()) + ttl, **(extra or {})}).encode()).decode()
    sig = hmac.new(SECRET, payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def parse_token(token):
    try:
        payload, sig = token.rsplit(".", 1)
        expected = hmac.new(SECRET, payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        data = json.loads(base64.urlsafe_b64decode(payload.encode()))
        return data if data["exp"] > time.time() else None
    except Exception:
        return None


def load_user(username):
    s = db.get_session()
    row = s.execute(db.prepare("SELECT username, full_name, email, user_role, active "
                               "FROM users WHERE username=?"), (username,)).one()
    if not row or not row.active:
        raise HTTPException(401, "Compte inexistant ou désactivé")
    blds = [r.building_id for r in s.execute(
        db.prepare("SELECT building_id FROM manager_buildings WHERE username=?"), (username,))]
    return {"username": row.username, "full_name": row.full_name, "email": row.email or "",
            "role": row.user_role, "buildings": blds}


def current_user(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Non authentifié")
    data = parse_token(authorization[7:])
    if not data or data.get("p"):
        raise HTTPException(401, "Session invalide ou expirée")
    return load_user(data["u"])


def require(*roles):
    def dep(user=Depends(current_user)):
        if user["role"] not in roles:
            raise HTTPException(403, "Accès refusé pour votre rôle")
        return user
    return dep


def ingest_key(x_api_key: Optional[str] = Header(None)):
    if not x_api_key or not hmac.compare_digest(x_api_key, INGEST_KEY):
        raise HTTPException(401, "Clé d'ingestion invalide")
    return True


def admin_or_key(x_api_key: Optional[str] = Header(None),
                 authorization: Optional[str] = Header(None)):
    if x_api_key and hmac.compare_digest(x_api_key, INGEST_KEY):
        return {"username": "ingest", "role": "SYSTEM", "buildings": []}
    user = current_user(authorization)
    if user["role"] != "ADMIN":
        raise HTTPException(403, "Accès refusé pour votre rôle")
    return user


def scope(user):
    """None = tous les bâtiments ; sinon liste des bâtiments autorisés (MANAGER)."""
    return None if user["role"] in ("ADMIN", "ANALYST") else user["buildings"]


def check_building(user, building_id):
    allowed = scope(user)
    if allowed is not None and building_id not in allowed:
        raise HTTPException(403, "Ce bâtiment ne vous est pas affecté")
