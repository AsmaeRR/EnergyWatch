"""Vérifie que la base est bien reliée au projet et ne contient QUE les données attendues.
  python check_db.py"""
import sys
from datetime import date
import db

EXPECTED = {"buildings": 6, "meters": 30, "readings": 6 * 5 * 7 * 48}


def main():
    try:
        s = db.get_session()
    except Exception as e:
        sys.exit(f"ÉCHEC : connexion Cassandra impossible ({type(e).__name__}).")
    print("Connexion Cassandra : OK (keyspace « energy »)")
    tables = sorted(r.table_name for r in s.execute(
        "SELECT table_name FROM system_schema.tables WHERE keyspace_name='energy'"))
    print(f"Tables ({len(tables)}) : {', '.join(tables)}")

    nb = len(list(s.execute("SELECT building_id FROM buildings")))
    nm = len(list(s.execute("SELECT meter_id FROM meters")))
    parts = sorted(s.execute("SELECT DISTINCT meter_id, day FROM readings_by_meter_day"), key=lambda r: (r.day.date(), r.meter_id))
    count = db.prepare("SELECT COUNT(*) FROM readings_by_meter_day WHERE meter_id=? AND day=?")
    total = sum(s.execute(count, (p.meter_id, p.day)).one()[0] for p in parts)
    days = sorted({p.day.date() for p in parts})
    users = [(r.username, r.user_role) for r in s.execute("SELECT username, user_role FROM users")]

    print(f"Bâtiments : {nb} | Compteurs : {nm} | Mesures : {total} | Comptes : {users}")
    if days:
        print(f"Période des mesures : {days[0]} -> {days[-1]} ({len(days)} jours)")
        age = (date.today() - days[-1]).days
        if age > 1:
            print(f"! Les données ont {age} jours : l'analyse ne les voit plus -> python simulator.py --reset")
    for k, got in (("buildings", nb), ("meters", nm), ("readings", total)):
        ok = got == EXPECTED[k]
        print(f"  {'OK ' if ok else '!! '} {k:10s} attendu {EXPECTED[k]:>6} / trouvé {got}")
    if total > EXPECTED["readings"]:
        print("!! Données en trop (simulateur lancé plusieurs jours) -> python simulator.py --reset")


if __name__ == "__main__":
    main()
