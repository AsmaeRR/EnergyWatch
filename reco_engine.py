"""Génération des recommandations et explications d'anomalies.
Deux moteurs : Claude (API Anthropic, si ANTHROPIC_API_KEY est défini) ou moteur d'analyse local (règles
+ statistiques). L'API indique toujours lequel a produit le résultat."""
import json
import os
import re

import requests

MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")
PRIORITIES = ("basse", "moyenne", "haute")


def llm_configured():
    return bool(os.getenv("ANTHROPIC_API_KEY"))


def ask_llm(prompt, max_tokens=1500):
    r = requests.post("https://api.anthropic.com/v1/messages",
                      headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"],
                               "anthropic-version": "2023-06-01", "content-type": "application/json"},
                      json={"model": MODEL, "max_tokens": max_tokens,
                            "messages": [{"role": "user", "content": prompt}]}, timeout=60)
    r.raise_for_status()
    return "".join(b.get("text", "") for b in r.json()["content"] if b.get("type") == "text")


def parse_recos(text):
    data = json.loads(re.search(r"\[.*\]", text, re.S).group(0))
    out = []
    for d in data:
        if isinstance(d, dict) and d.get("title") and d.get("body"):
            p = str(d.get("priority", "moyenne")).lower()
            out.append({"title": str(d["title"])[:120], "body": str(d["body"])[:900],
                        "priority": p if p in PRIORITIES else "moyenne"})
    return out[:5]


# ---------- collecte des faits (agrégats uniquement, aucune donnée personnelle) ----------
def gather_facts(building_id):
    import pandas as pd
    import analysis
    comp = analysis.compare_buildings(None)
    row = next((r for r in comp if r["building_id"] == building_id), None)
    if not row:
        return None
    port_avg = sum(r["kwh_per_m2_day"] for r in comp) / len(comp)
    an = analysis.anomalies_raw(None)
    an = an[an["building_id"] == building_id]
    df = pd.DataFrame(analysis.consumption_rows(None, building_id))
    per_meter = df.groupby("meter_id")["kwh"].mean()
    mean_m = per_meter.mean()
    outliers = [{"meter_id": m, "avg_daily_kwh": round(float(v), 1),
                 "vs_building_pct": round(float((v / mean_m - 1) * 100), 1)}
                for m, v in per_meter.items() if v > 1.25 * mean_m]
    fc = analysis.forecast(None, building_id, 7)
    trend = None
    if fc["forecast"] and fc["history"]:
        h = [x["kwh"] for x in fc["history"]]
        trend = round((fc["forecast"][-1]["kwh"] / (sum(h) / len(h)) - 1) * 100, 1)
    return {"building_id": building_id, "name": row["name"], "surface_m2": row["surface_m2"],
            "avg_daily_kwh": row["avg_daily_kwh"], "kwh_per_m2_day": row["kwh_per_m2_day"],
            "portfolio_avg_kwh_per_m2_day": round(port_avg, 3),
            "vs_portfolio_pct": round((row["kwh_per_m2_day"] / port_avg - 1) * 100, 1),
            "meter_outliers": outliers, "trend_7d_pct": trend,
            "anomalies": [{"meter_id": a.meter_id, "day": str(a.day), "kind": a.kind, "score": a.score,
                           "n_points": int(a.n_points)} for a in an.itertuples()]}


# ---------- moteur local ----------
KIND_ADVICE = {
    "consommation nocturne": ("Réduire les consommations de nuit",
        "Une consommation nocturne anormale a été relevée sur {m}. Vérifiez la programmation de la "
        "climatisation, de l'éclairage et des équipements laissés en veille, puis planifiez une extinction automatique.", "haute"),
    "coupure / consommation nulle": ("Contrôler une coupure de mesure ou d'alimentation",
        "{m} a affiché une consommation nulle sur une plage normalement active. Contrôlez "
        "l'alimentation, le disjoncteur et la liaison du compteur pour écarter une panne ou une perte de données.", "haute"),
    "pic ponctuel": ("Identifier la cause d'un pic de consommation",
        "Un pic isolé a été mesuré sur {m}. Recherchez l'équipement à l'origine (démarrage simultané de "
        "machines, charge exceptionnelle) et envisagez un démarrage échelonné pour lisser la puissance appelée.", "moyenne"),
    "compteur silencieux": ("Rétablir la transmission d'un compteur silencieux",
        "{m} ne transmet plus de mesures. Vérifiez son alimentation, sa liaison réseau et la passerelle "
        "de collecte ; marquez-le « inactif » s'il est volontairement arrêté.", "haute"),
    "aucune donnée reçue": ("Raccorder un compteur qui n'a transmis aucune donnée",
        "{m} n'a transmis aucune mesure depuis sa création. Vérifiez son installation et l'envoi vers l'API ; "
        "marquez-le « inactif » tant qu'il n'est pas raccordé.", "moyenne"),
    "surconsommation prolongée": ("Auditer une surconsommation prolongée",
        "{m} a consommé nettement plus que d'habitude sur une période prolongée. Passez en revue les "
        "équipements restés en fonctionnement, les consignes de température et d'éventuelles fuites d'énergie.", "haute"),
}


def local_recos(f):
    out = []
    if f["vs_portfolio_pct"] > 15:
        out.append({"title": "Réduire l'intensité énergétique du bâtiment",
                    "body": f"{f['name']} consomme {f['kwh_per_m2_day']:.3f} kWh/m²/jour, soit {f['vs_portfolio_pct']:.0f} % "
                            f"de plus que la moyenne du parc ({f['portfolio_avg_kwh_per_m2_day']:.3f}). Un audit énergétique "
                            "(éclairage, CVC, isolation) est recommandé.", "priority": "haute" if f["vs_portfolio_pct"] > 30 else "moyenne"})
    elif f["vs_portfolio_pct"] < -15:
        out.append({"title": "Capitaliser sur les bonnes pratiques du bâtiment",
                    "body": f"{f['name']} consomme {abs(f['vs_portfolio_pct']):.0f} % de moins que la moyenne du parc. "
                            "Documentez ses pratiques et réutilisez-les dans les bâtiments les plus énergivores.", "priority": "basse"})
    for kind in {a["kind"] for a in f["anomalies"]}:
        if kind in KIND_ADVICE:
            t, b, p = KIND_ADVICE[kind]
            meters = ", ".join(sorted({a["meter_id"] for a in f["anomalies"] if a["kind"] == kind}))
            body = b.format(m=f"le compteur {meters}")
            out.append({"title": t, "body": body[0].upper() + body[1:], "priority": p})
    for o in f["meter_outliers"]:
        out.append({"title": f"Audit ciblé du compteur {o['meter_id']}",
                    "body": f"{o['meter_id']} consomme en moyenne {o['avg_daily_kwh']} kWh/jour, soit {o['vs_building_pct']:.0f} % "
                            "au-dessus de la moyenne des compteurs du bâtiment. Identifiez les usages raccordés.", "priority": "moyenne"})
    if f["trend_7d_pct"] is not None and f["trend_7d_pct"] > 5:
        out.append({"title": "Surveiller la hausse de consommation prévue",
                    "body": f"La tendance projette {f['trend_7d_pct']:.0f} % de consommation en plus sur 7 jours. "
                            "Vérifiez l'évolution de l'occupation et des équipements récemment ajoutés.", "priority": "moyenne"})
    if not out:
        out.append({"title": "Aucune action urgente : maintenir le suivi",
                    "body": "Aucune anomalie ni écart notable. Conservez la surveillance et relancez l'analyse régulièrement.", "priority": "basse"})
    return out[:5]


def generate_for_building(building_id):
    """Retourne (moteur, recommandations, note)."""
    facts = gather_facts(building_id)
    if facts is None:
        return "aucun", [], "aucune donnée analysée"
    if llm_configured():
        prompt = ("Tu es un expert en efficacité énergétique des bâtiments tertiaires. À partir des faits ci-dessous "
                  "(agrégats de consommation d'un bâtiment, en kWh), rédige 3 à 5 recommandations concrètes, "
                  "hiérarchisées et chiffrées quand c'est possible, en français. Réponds UNIQUEMENT par un tableau "
                  'JSON de la forme [{"title":"...","body":"...","priority":"basse|moyenne|haute"}]. '
                  "title : 12 mots max ; body : 2 à 3 phrases.\n\nFaits : " + json.dumps(facts, ensure_ascii=False))
        try:
            recos = parse_recos(ask_llm(prompt))
            if recos:
                return "claude", recos, ""
        except Exception as e:
            return "local", local_recos(facts), f"IA indisponible ({type(e).__name__}), moteur local utilisé"
    return "local", local_recos(facts), ""


# ---------- explication d'une anomalie ----------
def explain(f):
    """f : kind, score, n_points, day, meter_id, day_kwh, avg_other_kwh. Retourne (moteur, texte)."""
    if llm_configured():
        prompt = ("Tu es un expert en efficacité énergétique. Explique en français, en 4 phrases maximum et sans titre, "
                  "cette anomalie détectée sur un compteur : causes probables, niveau de gravité et premières vérifications "
                  "à faire. Reste prudent : ce sont des hypothèses.\n\nDonnées : " + json.dumps(f, ensure_ascii=False))
        try:
            return "claude", ask_llm(prompt, 500).strip()
        except Exception:
            pass
    k = f["kind"]
    delta = f["day_kwh"] - f["avg_other_kwh"]
    ctx = (f"Ce jour-là, {f['meter_id']} a consommé {f['day_kwh']:.0f} kWh contre {f['avg_other_kwh']:.0f} kWh "
           f"en moyenne les autres jours ({delta:+.0f} kWh). ")
    texts = {
        "pic ponctuel": "Un pic bref et isolé évoque un démarrage simultané d'équipements ou une charge exceptionnelle. Gravité faible à modérée si non répété. Vérifiez l'agenda d'exploitation de ce créneau.",
        "consommation nocturne": "Une consommation élevée la nuit indique souvent des équipements restés allumés (CVC, éclairage, serveurs) ou une programmation défaillante. Gravité élevée si elle se répète. Vérifiez les horaires de programmation.",
        "coupure / consommation nulle": "Une consommation nulle sur une plage active suggère une coupure d'alimentation, un compteur défaillant ou une perte de transmission. Contrôlez le disjoncteur et la liaison du compteur.",
        "compteur silencieux": "Ce compteur transmettait puis s'est tu : coupure d'alimentation, perte de liaison réseau ou panne de la passerelle sont les causes les plus probables. Vérifiez l'alimentation et la connexion, ou marquez-le « inactif » s'il est arrêté volontairement.",
        "aucune donnée reçue": "Ce compteur n'a encore transmis aucune mesure : il n'est probablement pas encore raccordé ou configuré pour envoyer ses données. Vérifiez son installation, ou marquez-le « inactif » en attendant.",
        "surconsommation prolongée": "Un niveau durablement supérieur à l'habitude évoque un équipement resté en marche, une consigne de température inadaptée ou une dérive d'usage. Vérifiez les équipements actifs ce jour-là.",
    }
    return "local", ctx + texts.get(k, "Comportement inhabituel : vérifiez les équipements raccordés à ce compteur.")
