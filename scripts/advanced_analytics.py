"""Generate public calendar graphics and custom milestones from actual GitHub data."""
from datetime import datetime, timezone, date
from pathlib import Path
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape
from urllib.parse import quote
import json, math, os, random
from update_stats import get

ASSETS = Path("assets")
def text(x,y,s,size=16,fill="#e9dafa",weight=400,anchor="start"):
    return f'<text x="{x}" y="{y}" font-family="Arial, Helvetica, sans-serif" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(str(s))}</text>'

def panel(title,body,w=900,h=320,caption=""):
    r=random.Random(25)
    stars="".join(f'<circle cx="{r.randint(8,w-8)}" cy="{r.randint(8,h-8)}" r="{r.choice([.5,.8,1])}" opacity="{r.uniform(.1,.4):.2f}" fill="#e1bdff"/>' for _ in range(85))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#0b061a"/><stop offset=".55" stop-color="#20103a"/><stop offset="1" stop-color="#0b061a"/></linearGradient></defs>'
            f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="16" fill="url(#bg)" stroke="#7950af"/>'+stars+text(23,34,title,22,"#fff",700)+body+(text(23,h-14,caption,12,"#c2acd8") if caption else "")+"</svg>")

def pending(title):
    return panel(title,text(450,105,"Awaiting first GitHub Actions run",21,"#e8d3ff",700,"middle")+text(450,139,"Run Update profile analytics to generate real data.",15,"#c2acd8",400,"middle"),h=180)

def calendar(login):
    token=os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("GITHUB_TOKEN is required for the GitHub contribution calendar.")
    query='''query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}'''
    payload=json.dumps({"query":query,"variables":{"login":login}}).encode()
    req=Request("https://api.github.com/graphql",data=payload,headers={"Authorization":"Bearer "+token,"Content-Type":"application/json","User-Agent":"profile-analytics-updater"})
    with urlopen(req,timeout=30) as result:
        data=json.load(result)
    if data.get("errors"):
        raise RuntimeError("GitHub calendar GraphQL request failed: "+str(data["errors"]))
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]

def city(weeks,stamp):
    weeks=weeks[-26:]
    counts=[d["contributionCount"] for w in weeks for d in w["contributionDays"]]
    maximum=max(counts,default=0)
    total=sum(counts)
    body=text(23,59,f"{total:,} contributions in the displayed 26 calendar weeks",15,"#d3b4ff")
    for j in range(7):
        # back-to-front rendering keeps the roofs legible
        for i,w in enumerate(weeks):
            day=next((d for d in w["contributionDays"] if d["weekday"]==j),None)
            if day is None: continue
            n=day["contributionCount"]; x=64+i*28+(6-j)*11; y=196+j*13-i*.85
            height=3+(105*math.log1p(n)/math.log1p(maximum) if maximum else 0)
            l=x-10;r=x+10; top=y-height
            tooltip=escape(day["date"]+f" • {n} contributions")
            topcolor="#c497ff" if n else "#34214f"
            left="#7846cc" if n else "#201431";right="#a36afa" if n else "#2b1c40"
            body+=f'<g><title>{tooltip}</title><path d="M{l:.1f} {top:.1f}L{x:.1f} {top+5:.1f}L{x:.1f} {y+5:.1f}L{l:.1f} {y:.1f}Z" fill="{left}"/><path d="M{x:.1f} {top+5:.1f}L{r:.1f} {top:.1f}L{r:.1f} {y:.1f}L{x:.1f} {y+5:.1f}Z" fill="{right}"/><path d="M{l:.1f} {top:.1f}L{x:.1f} {top-5:.1f}L{r:.1f} {top:.1f}L{x:.1f} {top+5:.1f}Z" fill="{topcolor}"/></g>'
    return panel("3D contribution city",body,h=340,caption=f"Visible GitHub calendar · logarithmic building height · updated {stamp} UTC")

def activity(days,stamp):
    days=days[-30:];values=[int(d["contributionCount"]) for d in days]
    top=max(max(values,default=0),1)
    x0,y0,w,h=65,226,795,151
    pts=[(x0+i*w/max(len(days)-1,1),y0-v/top*h) for i,v in enumerate(values)]
    b=text(24,58,f"{sum(values):,} contributions · last {len(days)} calendar days",15,"#d3b4ff")
    for v in sorted(set([0,top//2,top])):
        yy=y0-v/top*h
        b+=f'<path d="M{x0} {yy}H{x0+w}" stroke="#50366e" stroke-dasharray="3 5"/>'+text(x0-10,yy+4,v,12,"#c2acd8",anchor="end")
    if pts:
        coords=" ".join(f"{x:.2f},{y:.2f}" for x,y in pts)
        b+=f'<polygon points="{pts[0][0]},{y0} {coords} {pts[-1][0]},{y0}" fill="#884fea" opacity=".18"/><polyline points="{coords}" stroke="#c18aff" stroke-width="3" fill="none" stroke-linejoin="round"/>'
        for i,(x,y) in enumerate(pts):
            b+=f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3" fill="#e6c3ff"><title>{escape(days[i]["date"])}: {values[i]}</title></circle>'
        for i in sorted(set([0,len(days)//3,2*len(days)//3,len(days)-1])):
            x=pts[i][0];label=date.fromisoformat(days[i]["date"]).strftime("%d %b");b+=text(x,250,label,12,"#c2acd8",anchor="middle")
    return panel("GitHub activity · daily contributions",b,h=284,caption=f"Visible GitHub calendar · refreshed by Actions · {stamp} UTC")

def trophies(user,repos,total,stamp):
    vals=[("Launch",user["public_repos"],1,"public repositories"),("Builder",user["public_repos"],5,"public repositories"),("Star collector",sum(r["stargazers_count"] for r in repos if not r["private"]),1,"public repo stars"),("Contributor",total,10,"calendar contributions")]
    b=""
    for i,(name,value,target,unit) in enumerate(vals):
        x=18+i*217;earned=value>=target;col="#c58aff" if earned else "#6c5889"
        b+=f'<rect x="{x}" y="53" width="209" height="141" rx="12" fill="#1c1236" stroke="{col}"/><path d="M{x+87} 71h35v18q0 15-17.5 15T{x+87} 89Z M{x+87} 74h-10v7q0 10 10 10 M{x+122} 74h10v7q0 10-10 10 M{x+104.5} 104v10 M{x+94} 114h21" stroke="{col}" stroke-width="2" fill="none"/>'+text(x+104.5,137,name,17,"#f4e5ff",700,"middle")+text(x+104.5,158,f"{value:,} / {target:,} {unit}",12,"#cbb3df",400,"middle")+text(x+104.5,180,"UNLOCKED" if earned else "IN PROGRESS",11,col,700,"middle")
    return panel("GitHub milestones · custom trophies",b,h=226,caption=f"Custom targets, not official GitHub achievements · updated {stamp} UTC")

def rover(weeks,stamp):
    weeks=weeks[-26:];b="";centers=[]
    counts=[d["contributionCount"] for w in weeks for d in w["contributionDays"]];maxcount=max(counts,default=0)
    for i,w in enumerate(weeks):
        for d in w["contributionDays"]:
            j=d["weekday"];x=47+i*31;y=65+j*22;n=d["contributionCount"]
            level=0 if n==0 else min(4,1+int(3*n/max(maxcount,1)))
            pal=["#25183a","#4b286f","#7540aa","#a568e6","#e0b0ff"]
            b+=f'<rect x="{x}" y="{y}" width="25" height="16" rx="4" fill="{pal[level]}"><title>{escape(d["date"])}: {n}</title></rect>'
            centers.append((i,j,x+12.5,y+8))
    route=sorted(centers,key=lambda p:(p[1],p[0] if p[1]%2==0 else -p[0]))
    if route:
        sx,sy=route[0][2:];path="M0 0 "+" ".join(f"L{x-sx} {y-sy}" for _,_,x,y in route[1:])
        b+=f'<g transform="translate({sx} {sy})"><g><rect x="-12" y="-7" width="24" height="14" rx="7" fill="#efbcff" stroke="#fef2ff"/><circle cx="5" cy="0" r="4" fill="#42236c"/><path d="M-14 -4L-24 0L-14 4" fill="#a56af0"/><animateMotion path="{path}" dur="24s" repeatCount="indefinite" rotate="auto" additive="replace"/></g></g>'
    return panel("Star rover · contribution arcade",b,h=254,caption=f"Original animated rover on actual calendar cells · updated {stamp} UTC")

def main():
    username=os.environ.get("PROFILE_USER","chaudharyabhay516-png")
    slug=quote(username,safe="")
    cal=calendar(username);weeks=cal["weeks"];days=[d for w in weeks for d in w["contributionDays"]]
    stamp=datetime.now(timezone.utc).strftime("%Y-%m-%d")
    user=get(f"/users/{slug}")
    repos=[];page=1
    while True:
        batch=get(f"/users/{slug}/repos?type=owner&per_page=100&page={page}");repos.extend(batch)
        if len(batch)<100:break
        page+=1
    results={"city.svg":city(weeks,stamp),"activity.svg":activity(days,stamp),"trophies.svg":trophies(user,repos,cal["totalContributions"],stamp),"rover.svg":rover(weeks,stamp)}
    for name,svg in results.items(): (ASSETS/name).write_text(svg,encoding="utf-8")

if __name__=="__main__":
    main()
