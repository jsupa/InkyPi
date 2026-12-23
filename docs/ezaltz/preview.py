"""Generate an offline preview from synthetic sales. No credentials or live data."""
import base64
import json
from pathlib import Path

here = Path(__file__).resolve().parent
plugin = here.parents[1] / "src/plugins/ezaltz"
monthly = [1600, 900, 2450, 1860, 1100, 620, 1520, 2000, 1350, 2400, 2500, 1600,
           1800, 2100, 1750, 1400, 2100, 2875, 1200, 2350, 2650, 1200, 1950]
week = monthly[-3:]
report = {
    "time": "2026-12-23T12:30:00+00:00",
    "clock": "13:30 CET",
    "cutoff": "Wed 13:30 CET",
    "day": [week[-1], week[-2]],
    "week": [sum(week), sum(monthly[-10:-3])],
    "same": 4750,
    "daily": week,
    "month": [sum(monthly), 402, 8100],
    "prior": 36520,
    "monthDaily": monthly,
    "channels": [["Reborn", 1500, 4350], ["Instant", 450, 1450]],
    "types": [["Custom", 208, 820], ["iCloud", 36, 90], ["Other", 0, 0]],
    "activity": [["Orders", 14, 11], ["Accounts sold", 244, 202], ["Signups", 8, 15]],
}
html = (plugin / "render/dashboard.html").read_text()
html = html.replace("{{ logo }}", base64.b64encode((plugin / "icon.png").read_bytes()).decode())
(here / "index.html").write_text(html.replace("{{ report | tojson }}", json.dumps(report)))
