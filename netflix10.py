"""Daily: Netflix's own weekly Top 10 per country, matched to IMDb ids through JustWatch."""
from common import *
import csv,io
o=load("netflix10.json",{"day":"","lists":{},"ids":{}});day=time.strftime("%Y-%m-%d")
if o["day"]!=day:
    rows=[r for r in csv.DictReader(io.StringIO(fetch("https://www.netflix.com/tudum/top10/data/all-weeks-countries.tsv",timeout=180).decode()),delimiter="\t") if r["country_iso2"] in ALL]
    wk=max(r["week"] for r in rows);rows=[r for r in rows if r["week"]==wk];L={};miss=[];ids=o["ids"];nope=o.get("nope",{});full=True
    for r in sorted(rows,key=lambda r:int(r["weekly_rank"])):
        t="movie" if r["category"].startswith("Film") else "series";k=t+"|"+r["show_title"]
        if not ids.get(k) and LEFT[0]<2: full=False   # this hour's share is used, so the rest continues next hour
        elif not ids.get(k) and nope.get(k)!=wk:
            best=None
            for c in (r["country_iso2"],"US"):
                for e in gql("query X($c:Country!,$f:TitleFilter){popularTitles(country:$c,first:6,filter:$f){edges{node{"+C+" offers(country:$c,platform:WEB){package{clearName}}}}}}",{"c":c,"f":{"searchQuery":r["show_title"],"objectTypes":["MOVIE" if t=="movie" else "SHOW"]}})["popularTitles"]["edges"]:
                    x=slim(e["node"]);nf=any("Netflix" in q["package"]["clearName"] for q in e["node"]["offers"])
                    T,U=r["show_title"],e["node"]["content"]["title"];a,b=flat(T),flat(U);h=lambda z:flat(z.split(":")[0]);alt=x is None
                    if nf and (a==b or h(T)==b or a==h(U) or b=="wwe"+a or (len(b)>5 and a.startswith(b)) or (len(a)>5 and b.startswith(a))):
                        if alt:
                            c0=e["node"]["content"];z=imdb_find(U,c0["originalReleaseYear"],t=="series")
                            if z and c0["posterUrl"]: c0["externalIds"]={"imdbId":z["id"]};x=slim(e["node"])
                        if x: best=x;break
                if best: break
            if not best:   # last resort: a single exact IMDb match
                z=imdb_find(r["show_title"].replace("Dr. Seuss' ",""),None,t=="series")
                if z and (z.get("i") or {}).get("imageUrl"): best={"i":z["id"],"n":r["show_title"],"y":z.get("y"),"d":"","s":"","P":z["i"]["imageUrl"].split("._V1_")[0]+"._V1_UX342_.jpg","g":[],"r":None}
            if best: ids[k]=best
            else: miss.append(k);nope[k]=wk
        if ids.get(k): L.setdefault("%s/%s"%(r["country_iso2"],t),[]).append(dict(ids[k],w=int(r["weekly_rank"])))
    if not full and wk!=o.get("week"): L,wk=o["lists"],o.get("week")   # do not swap to a half-matched new week
    save("netflix10.json",{"day":day if full else "","week":wk,"lists":L,"ids":ids,"nope":nope});print("week",wk,"rows",len(rows),"matched",sum(map(len,L.values())),"not matched",sorted(set(miss)))
    print([(x["w"],x["n"]) for x in L.get("IN/series",[])],[(x["w"],x["n"]) for x in L.get("US/movie",[])])
