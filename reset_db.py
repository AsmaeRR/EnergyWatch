"""Supprime et recrée la base « energy » SANS cqlsh (utilise le driver Python du projet).

  python reset_db.py              -> supprime l'ancienne base puis la recrée (schema.cql)
  python reset_db.py --drop-only  -> supprime seulement
  python reset_db.py --create-only-> crée seulement (sans rien supprimer)
"""
import os
import re
import sys
from pathlib import Path

from cassandra.cluster import Cluster
from cassandra.io.asyncioreactor import AsyncioConnection

KEYSPACE = "energy"


def statements(path):
    text = re.sub(r"--[^\n]*", "", Path(path).read_text(encoding="utf-8"))
    out = [s.strip() for s in text.split(";") if s.strip()]
    return [s for s in out if not s.upper().startswith("USE ")]


def main():
    drop = "--create-only" not in sys.argv
    create = "--drop-only" not in sys.argv
    hosts = os.getenv("CASSANDRA_HOSTS", "127.0.0.1").split(",")
    port = int(os.getenv("CASSANDRA_PORT", "9042"))
    cluster = Cluster(hosts, port=port, protocol_version=5,
                      connection_class=AsyncioConnection,
                      connect_timeout=30, control_connection_timeout=30,
                      max_schema_agreement_wait=120)
    session = cluster.connect()
    session.default_timeout = 180   # DROP/CREATE sont lents sur une VM chargée
    if drop:
        session.execute(f"DROP KEYSPACE IF EXISTS {KEYSPACE}")
        print(f"Keyspace « {KEYSPACE} » supprimé.")
    if create:
        for stmt in statements(Path(__file__).with_name("schema.cql")):
            session.execute(stmt)
            if stmt.upper().startswith("CREATE KEYSPACE"):
                session.set_keyspace(KEYSPACE)
        tables = [r.table_name for r in session.execute(
            "SELECT table_name FROM system_schema.tables WHERE keyspace_name=%s", (KEYSPACE,))]
        print(f"Base recréée : {len(tables)} tables -> {', '.join(sorted(tables))}")
    cluster.shutdown()


if __name__ == "__main__":
    main()
