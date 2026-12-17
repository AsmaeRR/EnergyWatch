from cassandra.concurrent import execute_concurrent_with_args
import db


def recipients(building_id, roles=("ADMIN", "ANALYST", "MANAGER")):
    s = db.get_session()
    stmt = db.prepare("SELECT building_id FROM manager_buildings WHERE username=?")
    out = []
    for u in s.execute("SELECT username, user_role, active FROM users"):
        if not u.active or u.user_role not in roles:
            continue
        if building_id is not None and u.user_role == "MANAGER" and not any(
                r.building_id == building_id for r in s.execute(stmt, (u.username,))):
            continue
        out.append(u.username)
    return out


def push(usernames, title, message, level="info", dedupe=False):
    """Crée une notification par destinataire. dedupe=True : ignore si une notification non lue identique existe déjà."""
    if not usernames:
        return
    s = db.get_session()
    if dedupe:
        sel = db.prepare("SELECT title, message, is_read FROM notifications_by_user WHERE username=? LIMIT 50")
        usernames = [u for u in usernames if not any(r.title == title and r.message == message and not r.is_read for r in s.execute(sel, (u,)))]
    stmt = db.prepare("INSERT INTO notifications_by_user (username, nid, title, message, level, is_read) VALUES (?, now(), ?, ?, ?, false)")
    execute_concurrent_with_args(s, stmt, [(u, title, message, level) for u in usernames])
