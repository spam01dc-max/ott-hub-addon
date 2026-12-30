"""Hourly: daily top charts per app and country. Only asks for charts that changed, a share at a time, India and USA first."""
from common import *
Q="query X($c:Country!,$f:StreamingChartsFilter,$n:Int!){streamingCharts(country:$c,first:$n,filter:$f){edges{streamingChartInfo{rank updatedAt} node{objectType "+C+"}}}}"
ch=load("charts.json",{});st=load("stamps.json",{});pk=load("packages.json",{});day=time.strftime("%Y-%m-%d");n=0
f={"category":"DAILY_POPULARITY_SAME_CONTENT_TYPE"}
try:
    if pk.get("_day","")[:7]!=day[:7]:   # app codes rarely change, so once a month is enough
        pk={"_day":day,**{c:{p["clearName"]:p["shortName"] for p in gql("query X($c:Country!){packages(country:$c,platform:WEB){clearName shortName}}",{"c":c})["packages"]} for c in ALL}};save("packages.json",pk)
    for c in ALL:
        e=gql(Q,{"c":c,"n":1,"f":dict(f,objectType="MOVIE")})["streamingCharts"]["edges"];now=e[0]["streamingChartInfo"]["updatedAt"] if e else ""
        for t,o in TYPES:
            for key,names in [("all",None)]+[(a[0],a[2]) for a in APPS if c in a[3]]:
                k="%s/%s/%s"%(key,c,t);sh=[pk.get(c,{}).get(x) for x in names if pk.get(c,{}).get(x)] if names else None
                if not now or st.get(k,st.get(c))==now or (names and not sh): continue
                try: E=gql(Q,{"c":c,"n":100,"f":dict(f,objectType=o,**({"packages":sh} if sh else {}))})["streamingCharts"]["edges"]
                except Slow: raise
                except Exception as x: print("chart",k,str(x)[:80]);continue
                L=[x for x in (slim(e["node"]) for e in E) if x]
                if L: ch[k]=L
                st[k]=now;n+=1
except Slow as e: print("charts, stopping early:",e)
save("charts.json",ch);save("stamps.json",st);print("charts refreshed",n,"of",len(ch))
