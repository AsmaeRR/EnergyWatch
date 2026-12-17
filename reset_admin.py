"""Crée ou réinitialise un compte administrateur directement dans Cassandra.
Usage :  python reset_admin.py [nom_utilisateur] [mot_de_passe]      (par défaut : admin / admin123)"""
import sys
from datetime import datetime, timezone
import auth
import db

user = sys.argv[1] if len(sys.argv) > 1 else "admin"
pwd = sys.argv[2] if len(sys.argv) > 2 else "admin123"
if len(pwd) < 8:
    sys.exit("Le mot de passe doit contenir au moins 8 caractères.")
db.get_session().execute(db.prepare(
    "INSERT INTO users (username, full_name, email, user_role, pw, active, created_at) VALUES (?,?,?,?,?,true,?)"),
    (user, "Administrateur", f"{user}@energywatch.local", "ADMIN", auth.hash_password(pwd), datetime.now(timezone.utc).replace(tzinfo=None)))
print(f"Compte administrateur prêt : {user} / {pwd}  (e-mail : {user}@energywatch.local)")
