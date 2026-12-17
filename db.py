import os
from cassandra.cluster import Cluster
from cassandra.io.asyncioreactor import AsyncioConnection

_session = None
_prepared = {}


def get_session():
    global _session
    if _session is None:
        hosts = os.getenv("CASSANDRA_HOSTS", "127.0.0.1").split(",")
        port = int(os.getenv("CASSANDRA_PORT", "9042"))
        # Délais élargis : sur une VM chargée, la 1re connexion dépasse les 5 s par défaut.
        cluster = Cluster(hosts, port=port, protocol_version=5,
                          connection_class=AsyncioConnection,
                          connect_timeout=30, control_connection_timeout=30)
        _session = cluster.connect("energy")
    return _session


def prepare(cql):
    if cql not in _prepared:
        _prepared[cql] = get_session().prepare(cql)
    return _prepared[cql]
