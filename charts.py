"""Hourly: daily top charts per app and country. Only refetches a country when its chart changed."""
from common import *
import sys
Q="query X($c:Country!,$f:StreamingChartsFilter,$n:Int!){streamingCharts(country:$c,first:$n,filter:$f){edges{streamingChartInfo{rank updatedAt} node{objectType "+C+"}}}}"
ch=load("charts.json",{});st=load("stamps.json",{});pk=load("packages.json",{});day=time.strftime("%Y-%m-%d");changed=0
if pk.get("_day")!=day:
    try: pk={"_day":day,**{c:{p["clearName"]:p["shortName"] for p in gql("query X($c:Country!){packages(country:$c,platform:WEB){clearName shortName}}",{"c":c})["packages"]} for c in ALL}};save("packages.json",pk)
    except Exception as e: print("packages",e)
for c in ALL:
    f={"category":"DAILY_POPULARITY_SAME_CONTENT_TYPE"}
    try:
        e=gql(Q,{"c":c,"n":1,"f":dict(f,objectType="MOVIE")})["streamingCharts"]["edges"];now=e[0]["streamingChartInfo"]["updatedAt"] if e else ""
        if now and now==st.get(c) and "--all" not in sys.argv: continue
        ok=True
        for t,o in TYPES:
            for key,names in [("all",None)]+[(a[0],a[2]) for a in APPS if c in a[3]]:
                sh=[pk[c][n] for n in names if n in pk[c]] if names else None
                if names and not sh: continue
                try:
                    E=gql(Q,{"c":c,"n":100,"f":dict(f,objectType=o,**({"packages":sh} if sh else {}))})["streamingCharts"]["edges"]
                    L=[x for x in (slim(e["node"]) for e in E) if x]
                    if L: ch["%s/%s/%s"%(key,c,t)]=L
                except Exception as e: ok=False;print("chart",key,c,t,str(e)[:80])
        if ok: st[c]=now
        changed+=1;print(c,"charts",now,flush=True)
    except Exception as e: print("country",c,str(e)[:90],flush=True)
save("charts.json",ch);save("stamps.json",st);print("countries changed",changed,"| charts",len(ch))
