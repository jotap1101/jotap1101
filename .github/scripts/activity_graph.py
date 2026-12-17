#!/usr/bin/env python3
"""Builds dark/light SVG area charts of daily contributions (last 31 days).

Usage: activity_graph.py <username> <out_dark.svg> <out_light.svg>
Env:   GITHUB_TOKEN (public contribution data is enough)
"""
import datetime as dt
import json
import os
import sys
import urllib.request

PALETTES = {
    "dark": dict(bg="0d1117", grid="30363d", title="e6edf3", text="8b949e", accent="58a6ff"),
    "light": dict(bg="ffffff", grid="d0d7de", title="1f2328", text="656d76", accent="0969da"),
}
W, H = 810, 195
ML, MR, MT, MB = 44, 24, 52, 32
QUERY = """query($login:String!,$from:DateTime!,$to:DateTime!){
  user(login:$login){contributionsCollection(from:$from,to:$to){
    contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""


def fetch(login: str, days: int = 31) -> list[tuple[str, int]]:
    to = dt.datetime.now(dt.timezone.utc)
    frm = to - dt.timedelta(days=days)
    body = json.dumps({"query": QUERY, "variables": {
        "login": login, "from": frm.isoformat(), "to": to.isoformat()}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql", data=body,
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}",
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    cal = {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}
    cutoff = (to - dt.timedelta(days=days - 1)).date().isoformat()
    return sorted((k, v) for k, v in cal.items() if k >= cutoff)


def render(series: list[tuple[str, int]], mode: str) -> str:
    p = PALETTES[mode]
    n = len(series)
    peak = max(max(v for _, v in series), 1)
    ymax = peak + (-peak % 4 or 0) if peak % 4 else peak
    pw, ph = W - ML - MR, H - MT - MB
    x = lambda i: ML + (pw * i / max(n - 1, 1))
    y = lambda v: MT + ph - ph * v / ymax
    pts = [(x(i), y(v)) for i, (_, v) in enumerate(series)]
    line = " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
    area = f"{ML},{MT + ph} {line} {ML + pw},{MT + ph}"
    font = "font-family=\"'Segoe UI',Ubuntu,'Helvetica Neue',Arial,sans-serif\""
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
           f'aria-label="Contribuições nos últimos {n} dias">',
           f'<rect width="{W}" height="{H}" fill="#{p["bg"]}"/>',
           f'<text x="{ML}" y="28" {font} font-size="16" font-weight="600" fill="#{p["title"]}">'
           f'Contribuições · últimos {n} dias</text>']
    for k in range(5):
        v = ymax * k / 4
        gy = y(v)
        out.append(f'<line x1="{ML}" x2="{ML + pw}" y1="{gy:.1f}" y2="{gy:.1f}" stroke="#{p["grid"]}" stroke-width="1"/>')
        out.append(f'<text x="{ML - 8}" y="{gy + 4:.1f}" text-anchor="end" {font} font-size="11" fill="#{p["text"]}">{v:g}</text>')
    for i, (d, _) in enumerate(series):
        if i % 5 == 0 or i == n - 1:
            label = f"{d[8:10]}/{d[5:7]}"
            out.append(f'<text x="{x(i):.1f}" y="{H - 10}" text-anchor="middle" {font} font-size="11" fill="#{p["text"]}">{label}</text>')
    out.append(f'<polygon points="{area}" fill="#{p["accent"]}" fill-opacity="0.15"/>')
    out.append(f'<polyline points="{line}" fill="none" stroke="#{p["accent"]}" stroke-width="2" stroke-linejoin="round"/>')
    for a, b in pts:
        out.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="2.5" fill="#{p["accent"]}"/>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    user, out_dark, out_light = sys.argv[1:4]
    series = fetch(user)
    for path, mode in ((out_dark, "dark"), (out_light, "light")):
        with open(path, "w", encoding="utf-8") as f:
            f.write(render(series, mode))
    print(f"{len(series)} days, max {max(v for _, v in series)}")
