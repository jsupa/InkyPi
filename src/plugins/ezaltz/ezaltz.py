import base64
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

from ..base_plugin.base_plugin import BasePlugin


class Ezaltz(BasePlugin):
    def generate_image(self, settings, device_config):
        token = Path("/etc/inkypi/ezaltz.token").read_text().strip()
        if not token:
            raise RuntimeError("Display token is missing")
        response = requests.get(
            "https://api.ezaltz.com/stats/sales",
            headers={"Authorization": f"Bearer {token}"},
            timeout=20,
            allow_redirects=False,
        )
        response.raise_for_status()
        report = response.json()
        data = display_data(report)
        dimensions = device_config.get_resolution()
        if device_config.get_config("orientation") == "vertical":
            dimensions = dimensions[::-1]
        logo = base64.b64encode(Path(self.get_plugin_dir("icon.png")).read_bytes()).decode()
        return self.render_image(dimensions, "dashboard.html", template_params={"report": data, "logo": logo})


def display_data(report):
    """Use seven complete UTC days before Monday, then Monday through today."""
    stamp = datetime.fromisoformat(report["asOf"].replace("Z", "+00:00")).astimezone(timezone.utc)
    today = stamp.date()
    start = today - timedelta(days=today.weekday() + 7)
    dates = [(start + timedelta(days=i)).isoformat() for i in range(8 + today.weekday())]
    if report["timeZone"] != "UTC" or [row["date"] for row in report["daily"]] != dates:
        raise ValueError("Incomplete sales calendar")

    month = report["monthToDate"]
    month_dates = [today.replace(day=i).isoformat() for i in range(1, today.day + 1)]
    if [row["date"] for row in report["monthDaily"]] != month_dates:
        raise ValueError("Incomplete month")

    def cents(value):
        return round(value * 100)

    month_daily = [cents(row["revenueUsd"]) for row in report["monthDaily"]]
    if sum(month_daily) != cents(month["revenueUsd"]):
        raise ValueError("Inconsistent monthly revenue")

    # The API totals include all sources. Only the channel table is limited to two.
    periods = ("today", "weekToDate")
    channels = {
        name: [cents(report["bySource"][name.lower()][p]["revenueUsd"]["current"]) for p in periods]
        for name in ("Reborn", "Instant")
    }
    products = report["byProduct"]
    account_types = {}
    for label, keys in (
        ("Custom", ("reborn:steam-custom", "instant:custom")),
        ("iCloud", ("reborn:steam-icloud", "reborn:steam-icloud-mobile", "instant:icloud-mobile")),
    ):
        account_types[label] = [
            sum(products[key][p]["accountsSold"]["current"] for key in keys) for p in periods
        ]
    other = [
        report[p]["accountsSold"]["current"] - sum(counts[i] for counts in account_types.values())
        for i, p in enumerate(periods)
    ]
    if min(other) < 0:
        raise ValueError("Inconsistent account counts")
    account_types["Other"] = other
    registrations = report["registrations"]
    zone = ZoneInfo("Europe/Bratislava")
    return {
        "time": stamp.isoformat(),
        "clock": stamp.astimezone(zone).strftime("%H:%M %Z"),
        "cutoff": (stamp - timedelta(days=7)).astimezone(zone).strftime("%a %H:%M %Z"),
        "day": [cents(report["today"]["revenueUsd"]["current"]), cents(report["yesterday"]["revenueUsd"])],
        "week": [cents(report["weekToDate"]["revenueUsd"]["current"]), cents(report["lastWeek"]["revenueUsd"])],
        "same": cents(report["weekToDate"]["revenueUsd"]["previous"]),
        "daily": [cents(row["revenueUsd"]) for row in report["daily"][7:]],
        "month": [sum(month_daily), month["orders"], month["accountsSold"]],
        "prior": cents(report["lastMonth"]["revenueUsd"]),
        "monthDaily": month_daily,
        "channels": [[name, *values] for name, values in channels.items()],
        "types": [[name, *values] for name, values in account_types.items()],
        "activity": [
            ["Orders", report["today"]["orders"]["current"], report["yesterday"]["orders"]],
            ["Accounts sold", report["today"]["accountsSold"]["current"], report["yesterday"]["accountsSold"]],
            ["Signups", registrations["current"], registrations["yesterday"]],
        ],
    }
