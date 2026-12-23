"""Draws assets/stats.svg and assets/graph.svg from the GitHub API."""
import json, os, urllib.request
from datetime import date, datetime, timedelta, timezone

LOGIN = os.environ["GH_LOGIN"]
TODAY = datetime.now(timezone.utc).date()

def gql(query, **v):
    req = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": query, "variables": v}).encode(),
        {"Authorization": "Bearer " + os.environ["GH_TOKEN"]})
    out = json.load(urllib.request.urlopen(req, timeout=30))
    if "errors" in out: raise SystemExit(out["errors"])
    return out["data"]["user"]

u = gql("""query($l:String!){user(login:$l){
 pullRequests{totalCount} issues{totalCount}
 repositoriesContributedTo(contributionTypes:[COMMIT,PULL_REQUEST,ISSUE]){totalCount}
 repositories(first:100,ownerAffiliations:OWNER,orderBy:{field:STARGAZERS,direction:DESC}){nodes{stargazerCount}}
 contributionsCollection{contributionYears}}}""", l=LOGIN)

days, commits = {}, 0
for y in u["contributionsCollection"]["contributionYears"]:
    c = gql("""query($l:String!,$a:DateTime!,$b:DateTime!){user(login:$l){contributionsCollection(from:$a,to:$b){
      totalCommitContributions contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}""",
      l=LOGIN, a=f"{y}-01-01T00:00:00Z", b=f"{y}-12-31T23:59:59Z")["contributionsCollection"]
    if y == TODAY.year: commits = c["totalCommitContributions"]
    for w in c["contributionCalendar"]["weeks"]:
        for d in w["contributionDays"]:
            day = date.fromisoformat(d["date"])
            if day <= TODAY: days[day] = d["contributionCount"]

total = sum(days.values())
longest = run = 0
for d in sorted(days):
    run = run + 1 if days[d] else 0
    longest = max(longest, run)
current, d = 0, TODAY if days.get(TODAY) else TODAY - timedelta(1)
while days.get(d):
    current, d = current + 1, d - timedelta(1)

def text(x, y, s, size=13, anchor="start", bold=400):
    return f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{bold}">{s}</text>'

def save(name, h, body):
    open(f"assets/{name}.svg", "w").write(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {h}" font-family="Segoe UI,Helvetica,Arial,sans-serif" fill="#fff">{body}</svg>')

box = lambda x, w, h: f'<rect x="{x}" y="1" width="{w}" height="{h}" fill="#000" stroke="#555"/>'
s = box(1, 446, 198) + box(453, 446, 198) + text(24, 36, f"{LOGIN}’s GitHub stats", 17, bold=700)
rows = [("Total stars earned", sum(r["stargazerCount"] for r in u["repositories"]["nodes"])),
        (f"Total commits ({TODAY.year})", commits), ("Total PRs", u["pullRequests"]["totalCount"]),
        ("Total issues", u["issues"]["totalCount"]), ("Contributed to", u["repositoriesContributedTo"]["totalCount"])]
for i, (k, v) in enumerate(rows):
    s += text(24, 70 + i * 27, "▪ " + k, bold=600) + text(415, 70 + i * 27, v, anchor="end", bold=700)
for x, n, label in [(527, total, "Total contributions"), (676, current, "Current streak"), (825, longest, "Longest streak")]:
    s += text(x, 100, n, 30, "middle", 700) + text(x, 160, label, 13, "middle", 600)
s += '<circle cx="676" cy="90" r="40" fill="none" stroke="#fff" stroke-width="4"/><path d="M601 30V170M751 30V170" stroke="#777"/>'
save("stats", 200, s)

last = [TODAY - timedelta(30 - i) for i in range(31)]
top = max([days.get(d, 0) for d in last] + [4])
pts = [(60 + i * 27, 235 - days.get(d, 0) / top * 170) for i, d in enumerate(last)]
line = f"M{pts[0][0]} {pts[0][1]}" + "".join(
    f"C{a+13.5} {b} {x-13.5} {y} {x} {y}" for (a, b), (x, y) in zip(pts, pts[1:]))
g = box(1, 898, 288) + text(450, 30, f"{LOGIN}’s contribution graph", 16, "middle", 700)
for n in sorted({0, top // 2, top}):
    y = 235 - n / top * 170
    g += f'<path d="M60 {y}H870" stroke="#2a2a2a"/>' + text(45, y + 4, n, 11, "end")
g += f'<path d="{line}V235H60Z" fill="#fff" opacity=".08"/><path d="{line}" fill="none" stroke="#fff" stroke-width="2"/>'
for d, (x, y) in zip(last, pts):
    g += f'<circle cx="{x}" cy="{y}" r="3"/>' + text(x, 256, d.day, 11, "middle")
save("graph", 290, g + text(450, 278, "Days", 11, "middle"))
