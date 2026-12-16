"""Draw the last 31 days of GitHub contributions as dark and light SVGs."""
import datetime as dt
import json
import os
import pathlib
import urllib.request

QUERY = """query($login:String!,$from:DateTime!,$to:DateTime!){
  user(login:$login){contributionsCollection(from:$from,to:$to){
    contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""

THEMES = {
    "dark": {"bg": "#0D1117", "text": "#A78BFA", "line": "#7C3AED", "point": "#FFFFFF", "grid": "#30363D"},
    "light": {"bg": "#FFFFFF", "text": "#5B21B6", "line": "#7C3AED", "point": "#4C1D95", "grid": "#D0D7DE"},
}


def fetch(login, token, start, end):
    body = {"query": QUERY, "variables": {
        "login": login, "from": f"{start}T00:00:00Z", "to": f"{end}T23:59:59Z"}}
    request = urllib.request.Request(
        "https://api.github.com/graphql", data=json.dumps(body).encode(),
        headers={"Authorization": f"bearer {token}"})
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise SystemExit(f"GraphQL error: {payload['errors']}")
    weeks = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(d["date"], d["contributionCount"]) for w in weeks for d in w["contributionDays"]
            if str(start) <= d["date"] <= str(end)]


def render(days, c):
    width, height, left, right, top, bottom = 900, 320, 60, 30, 60, 50
    plot_w, plot_h = width - left - right, height - top - bottom
    peak = max(4, max(n for _, n in days))
    peak += -peak % 4  # round up so the four grid labels are whole numbers
    xs = [left + i * plot_w / max(1, len(days) - 1) for i in range(len(days))]
    ys = [top + plot_h - n / peak * plot_h for _, n in days]
    points = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    base = top + plot_h
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="Segoe UI, Ubuntu, sans-serif">',
        f'<rect width="{width}" height="{height}" rx="6" fill="{c["bg"]}"/>',
        f'<text x="{width / 2}" y="32" fill="{c["text"]}" font-size="20" font-weight="600" text-anchor="middle">Contribution Activity</text>',
    ]
    for step in range(5):
        y = base - step * plot_h / 4
        out.append(f'<line x1="{left}" x2="{width - right}" y1="{y:.1f}" y2="{y:.1f}" stroke="{c["grid"]}"/>')
        out.append(f'<text x="{left - 10}" y="{y + 4:.1f}" fill="{c["text"]}" font-size="12" text-anchor="end">{peak * step // 4}</text>')
    out.append(f'<polygon points="{left},{base} {points} {xs[-1]:.1f},{base}" fill="{c["line"]}" opacity="0.2"/>')
    out.append(f'<polyline points="{points}" fill="none" stroke="{c["line"]}" stroke-width="3" stroke-linejoin="round"/>')
    for (date, count), x, y in zip(days, xs, ys):
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{c["point"]}"><title>{date}: {count}</title></circle>')
        out.append(f'<text x="{x:.1f}" y="{base + 20}" fill="{c["text"]}" font-size="11" text-anchor="middle">{int(date[-2:])}</text>')
    out.append(f'<text x="{width / 2}" y="{height - 8}" fill="{c["text"]}" font-size="12" text-anchor="middle">{days[0][0]} to {days[-1][0]}</text>')
    out.append("</svg>")
    return "\n".join(out)


def main():
    end = dt.datetime.now(dt.timezone.utc).date()
    start = end - dt.timedelta(days=30)
    days = fetch(os.environ["GH_LOGIN"], os.environ["GH_TOKEN"], start, end)
    folder = pathlib.Path("profile")
    folder.mkdir(exist_ok=True)
    for name, colors in THEMES.items():
        (folder / f"activity-graph-{name}.svg").write_text(render(days, colors), encoding="utf-8")


if __name__ == "__main__":
    main()
