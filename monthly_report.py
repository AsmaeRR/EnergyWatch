"""Rapport mensuel PDF par bâtiment : génération, stockage Cassandra, notification, e-mail (SMTP optionnel)."""
import calendar
import os
import smtplib
import threading
import time
from datetime import date, datetime, timezone
from email.message import EmailMessage
from io import BytesIO

import pandas as pd
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import analysis
import db
import notifications

MONTHS = {"fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
                 "octobre", "novembre", "décembre"],
          "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September",
                 "October", "November", "December"]}
L = {"fr": dict(rep="Rapport mensuel", tot="Consommation totale", avg="Moyenne par jour", m2="kWh/m2/jour",
                cost="Coût estimé", co2="CO2 estimé", vs="vs parc", daily="Consommation journalière (kWh)",
                meters="Détail par compteur", meter="Compteur", total="Total (kWh)", mavg="Moy./jour (kWh)",
                share="Part", an="Anomalies du mois", none="Aucune anomalie détectée ce mois-ci.", day="Jour",
                kind="Type", score="Score", status="Statut", rec="Recommandations en cours", norec="Aucune recommandation en cours.",
                prio="Priorité", title="Titre", gen="Généré automatiquement le", cur="MAD"),
     "en": dict(rep="Monthly report", tot="Total consumption", avg="Daily average", m2="kWh/m2/day",
                cost="Estimated cost", co2="Estimated CO2", vs="vs portfolio", daily="Daily consumption (kWh)",
                meters="Breakdown by meter", meter="Meter", total="Total (kWh)", mavg="Avg/day (kWh)",
                share="Share", an="Anomalies of the month", none="No anomaly detected this month.", day="Day",
                kind="Type", score="Score", status="Status", rec="Open recommendations", norec="No open recommendation.",
                prio="Priority", title="Title", gen="Automatically generated on", cur="MAD")}
TEAL, INK = colors.HexColor("#0F766E"), colors.HexColor("#0F2A2E")


def month_bounds(month):
    y, m = map(int, month.split("-"))
    return date(y, m, 1), date(y, m, calendar.monthrange(y, m)[1])


def previous_month(today=None):
    t = today or analysis.today_utc()
    y, m = (t.year, t.month - 1) if t.month > 1 else (t.year - 1, 12)
    return f"{y:04d}-{m:02d}"


def collect(building_id, month):
    start, end = month_bounds(month)
    allb = analysis.building_daily(None)
    allb = allb[(allb["day"] >= start) & (allb["day"] <= end)]
    bd = allb[allb["building_id"] == building_id]
    if bd.empty:
        return None
    blds = analysis.list_buildings().set_index("building_id")
    per = {}
    for b, g in allb.groupby("building_id"):
        per[b] = g["kwh"].sum() / g["day"].nunique() / blds.loc[b, "surface_m2"]
    an = analysis.anomalies_raw([building_id])
    an = an[(an["day"] >= start) & (an["day"] <= end)] if not an.empty else an
    s = db.get_session()
    recs = [r for r in s.execute(db.prepare(
        "SELECT title, priority, status FROM recommendations_by_building WHERE building_id=? LIMIT 30"),
        (building_id,)) if r.status in ("proposée", "validée")][:6]
    return {"building": blds.loc[building_id].to_dict() | {"building_id": building_id}, "month": month,
            "daily": bd, "m2": per[building_id], "portfolio_m2": sum(per.values()) / len(per),
            "anomalies": an, "recos": recs}


def build_pdf(d, lang="fr", tariff=1.2, co2=0.6):
    T = L[lang]
    ss = getSampleStyleSheet()
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=INK)
    small = ParagraphStyle("sm", parent=ss["BodyText"], fontSize=8.5, leading=11)
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                            topMargin=1.6 * cm, bottomMargin=1.6 * cm)
    b, df = d["building"], d["daily"]
    y, m = map(int, d["month"].split("-"))
    total = float(df["kwh"].sum())
    ndays = df["day"].nunique()
    story = [Paragraph("Energy Watch", ParagraphStyle("t", parent=ss["Title"], textColor=TEAL, alignment=0)),
             Paragraph(f"{T['rep']} – {MONTHS[lang][m - 1]} {y}", h2),
             Paragraph(f"{b['name']} ({b['building_id']}) – {b['city']} – {b['surface_m2']} m2", ss["Normal"]),
             Spacer(1, .4 * cm)]
    vs = (d["m2"] / d["portfolio_m2"] - 1) * 100
    kpi = [[T["tot"], T["avg"], T["m2"], T["cost"], T["co2"]],
           [f"{total:,.0f} kWh", f"{total / ndays:,.0f} kWh", f"{d['m2']:.3f}\n({vs:+.0f} % {T['vs']})",
            f"{total * tariff:,.0f} {T['cur']}", f"{total * co2:,.0f} kg"]]
    k = Table(kpi, colWidths=[3.3 * cm, 3.1 * cm, 3.6 * cm, 3.3 * cm, 3.1 * cm])
    k.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), TEAL), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                           ("FONTSIZE", (0, 0), (-1, -1), 8.5), ("BOX", (0, 0), (-1, -1), .5, colors.grey),
                           ("INNERGRID", (0, 0), (-1, -1), .25, colors.lightgrey), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    story += [k, Spacer(1, .5 * cm), Paragraph(T["daily"], h2)]
    perday = df.groupby("day")["kwh"].sum().sort_index()
    dr = Drawing(480, 170)
    bc = VerticalBarChart()
    bc.x, bc.y, bc.width, bc.height = 40, 25, 430, 125
    bc.data = [list(perday.values)]
    bc.categoryAxis.categoryNames = [str(x.day) for x in perday.index]
    bc.bars[0].fillColor = TEAL
    bc.valueAxis.valueMin = 0
    bc.categoryAxis.labels.fontSize = 7
    bc.valueAxis.labels.fontSize = 7
    dr.add(bc)
    story += [dr, Paragraph(T["meters"], h2)]
    pm = df.groupby("meter_id")["kwh"].agg(["sum", "mean"]).sort_values("sum", ascending=False)
    rows = [[T["meter"], T["total"], T["mavg"], T["share"]]] + [
        [i, f"{r['sum']:,.0f}", f"{r['mean']:,.1f}", f"{r['sum'] / total * 100:.0f} %"] for i, r in pm.iterrows()]
    t = Table(rows, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), INK), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                           ("FONTSIZE", (0, 0), (-1, -1), 8.5), ("GRID", (0, 0), (-1, -1), .25, colors.lightgrey),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EEF3F1")])]))
    story += [t, Paragraph(T["an"], h2)]
    an = d["anomalies"]
    if an is None or an.empty:
        story.append(Paragraph(T["none"], ss["Normal"]))
    else:
        rows = [[T["day"], T["meter"], T["kind"], T["score"], T["status"]]] + [
            [str(r.day), r.meter_id, r.kind, f"{r.score:.0f}", r.status] for r in an.itertuples()]
        t = Table(rows, repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), INK), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                               ("FONTSIZE", (0, 0), (-1, -1), 8.5), ("GRID", (0, 0), (-1, -1), .25, colors.lightgrey)]))
        story.append(t)
    story.append(Paragraph(T["rec"], h2))
    if d["recos"]:
        for r in d["recos"]:
            story.append(Paragraph(f"• <b>{r.title}</b> ({T['prio']} : {r.priority})", small))
    else:
        story.append(Paragraph(T["norec"], ss["Normal"]))
    story += [Spacer(1, .6 * cm), Paragraph(f"{T['gen']} {datetime.now():%d/%m/%Y %H:%M}", small)]
    doc.build(story)
    return buf.getvalue()


def manager_emails(building_id):
    s = db.get_session()
    out = []
    for u in s.execute("SELECT username, email, user_role, active FROM users"):
        if u.user_role == "MANAGER" and u.active and u.email:
            if any(r.building_id == building_id for r in s.execute(
                    db.prepare("SELECT building_id FROM manager_buildings WHERE username=?"), (u.username,))):
                out.append(u.email)
    return out


def send_email(to, subject, body, filename, pdf):
    host = os.getenv("SMTP_HOST")
    if not host or not to:
        return []
    msg = EmailMessage()
    msg["From"] = os.getenv("SMTP_FROM", os.getenv("SMTP_USER", "energywatch@localhost"))
    msg["To"], msg["Subject"] = ", ".join(to), subject
    msg.set_content(body)
    msg.add_attachment(pdf, maintype="application", subtype="pdf", filename=filename)
    with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=30) as s:
        s.starttls()
        if os.getenv("SMTP_USER"):
            s.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD", ""))
        s.send_message(msg)
    return to


def generate_and_store(building_id, month, send=True, lang="fr"):
    """Retourne un dict de résultat, ou None s'il n'y a aucune donnée pour ce mois."""
    d = collect(building_id, month)
    if d is None:
        return None
    cfg = analysis.get_settings()
    pdf = build_pdf(d, lang, float(cfg["tariff_mad_kwh"]), float(cfg["co2_kg_kwh"]))
    emailed = []
    note = ""
    if send:
        try:
            emailed = send_email(manager_emails(building_id), f"Energy Watch – {L[lang]['rep']} {month} – {building_id}",
                                 f"Bonjour,\n\nVeuillez trouver le rapport mensuel de {d['building']['name']} ({month}).\n",
                                 f"rapport_{building_id}_{month}.pdf", pdf)
        except Exception as e:
            note = f"envoi e-mail impossible ({type(e).__name__})"
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    db.get_session().execute(db.prepare(
        "INSERT INTO monthly_reports (building_id, month, created_at, pdf, emailed_to) VALUES (?,?,?,?,?)"),
        (building_id, month, now, pdf, ", ".join(emailed)))
    if send:
        notifications.push(notifications.recipients(building_id, ("MANAGER",)),
                           f"Rapport mensuel disponible – {building_id}", f"Le rapport de {month} est disponible dans Rapports.", "info")
    return {"building_id": building_id, "month": month, "size": len(pdf), "emailed_to": emailed, "note": note}


def exists(building_id, month):
    return db.get_session().execute(db.prepare(
        "SELECT month FROM monthly_reports WHERE building_id=? AND month=?"), (building_id, month)).one() is not None


def scheduler_loop():
    """Vérifie toutes les heures : génère le rapport du mois précédent s'il manque."""
    while True:
        try:
            if analysis.get_settings().get("monthly_report_auto", "1") == "1":
                month = previous_month()
                for b in analysis.list_buildings()["building_id"]:
                    if not exists(b, month):
                        generate_and_store(b, month)
        except Exception as e:
            print("Planificateur de rapports :", e)
        try:
            notifications.check_silent_meters()
        except Exception as e:
            print("Vérification des compteurs :", e)
        time.sleep(3600)


def start_scheduler():
    threading.Thread(target=scheduler_loop, daemon=True, name="monthly-reports").start()
