"""Weekly full pass (daily for new pages): Pakistani dramas by channel. Wikipedia lists -> Wikidata IMDb ids and dates -> Stremio's Cinemeta."""
from common import *
from concurrent.futures import ThreadPoolExecutor
CH=[("ARY Digital","ARY Digital"),("Hum TV","Hum TV"),("Geo TV","Geo TV"),("Green Entertainment","Green Entertainment"),("Pakistan Television Corporation","PTV"),("Express Entertainment","Express TV"),("Urdu 1","Urdu 1"),("A-Plus TV","A-Plus"),("TVOne Pakistan","TVOne"),("Aaj Entertainment","Aaj")]
day=time.strftime("%Y-%m-%d");pk=load("pakistan.json",{"shows":{},"day":""})
def wp(p): return json.loads(fetch("https://en.wikipedia.org/w/api.php",urllib.parse.urlencode(dict(p,format="json",maxlag=5)).encode(),{"User-Agent":BOT},6))
def main():
    items={}
    for cat,lab in CH:
        c={}
        while True:
            d=wp(dict({"action":"query","generator":"categorymembers","gcmtitle":"Category:%s original programming"%cat,"gcmlimit":500,"gcmtype":"page","prop":"pageprops|description","ppprop":"wikibase_item"},**c))
            for p in d.get("query",{}).get("pages",{}).values():
                q=p.get("pageprops",{}).get("wikibase_item")
                q=q or next((k for k,v in items.items() if v["t"]==p["title"]),None)
                if not q: continue
                v=items.setdefault(q,{"t":p["title"],"ch":[],"y":""})
                if lab not in v["ch"]: v["ch"].append(lab)
                y=re.search(r"(19|20)\d\d",p.get("description","")+" "+(re.findall(r"\(.*?\)",p["title"]) or [""])[0])
                if y: v["y"]=y.group(0)
            if "continue" not in d: break
            c=d["continue"]
        time.sleep(1.5)
    print("wikipedia pages",len(items));Q=sorted(items);W={}
    for i in range(0,len(Q),120):
        q="SELECT ?s ?i ?d WHERE{VALUES ?s{%s} ?s wdt:P345 ?i. OPTIONAL{?s wdt:P580|wdt:P577 ?d}}"%" ".join("wd:"+x for x in Q[i:i+120])
        for b in json.loads(fetch("https://query.wikidata.org/sparql",urllib.parse.urlencode({"query":q,"format":"json"}).encode(),{"User-Agent":BOT,"Accept":"application/sparql-results+json"},5,90))["results"]["bindings"]:
            W.setdefault(b["s"]["value"].rsplit("/",1)[1],{"i":b["i"]["value"],"d":""}); 
            if "d" in b: W[b["s"]["value"].rsplit("/",1)[1]]["d"]=b["d"]["value"][:10]
        time.sleep(1.5)
    print("with IMDb id",len(W));old=pk["shows"]
    n=0;tried=pk.get("tried",{})
    for q,v in items.items():
        if q in W or not v["y"]: continue
        if tried.get(q,"")>time.strftime("%Y-%m-%d",time.gmtime(time.time()-(3 if int(v["y"])>=2025 else 30)*86400)): continue
        if q in pk.get("found",{}): W[q]=pk["found"][q];continue
        x=imdb_find(re.sub(r"\s*\(.*?\)$","",v["t"]),v["y"]);tried[q]=day
        if x: W[q]={"i":x["id"],"d":"","y":v["y"],"P":(x.get("i") or {}).get("imageUrl","")};n+=1
    found=dict(pk.get("found",{}),**{q:v for q,v in W.items() if "y" in v});W.update({q:v for q,v in found.items() if q not in W})
    print("found on IMDb",n)
    # Popularity order from JustWatch, where it knows the show
    rank={}
    try:
      for c in ("PK","IN","GB","US"):
        a=None
        for _ in range(3):
            d=gql("query X($c:Country!,$a:String){popularTitles(country:$c,first:100,after:$a,sortBy:POPULAR,filter:{objectTypes:[SHOW],productionCountries:[\"PK\"]}){pageInfo{endCursor hasNextPage} edges{node{"+C+"}}}}",{"c":c,"a":a})["popularTitles"]
            for e in d["edges"]:
                x=slim(e["node"])
                if x: rank.setdefault(x["i"],(len(rank),x))
            a=d["pageInfo"]["endCursor"]
            if not d["pageInfo"]["hasNextPage"]: break
    except Exception as e: print("popularity, keeping the old order:",e)
    for i,(r,x) in pk.get("rank",{}).items(): rank.setdefault(i,(len(rank),x))
    print("known to JustWatch",len(rank))
    todo={v["i"]:(items[q]["t"],items[q]["ch"],v["d"],items[q]["y"],v.get("P","")) for q,v in W.items() if q in items and v["i"].startswith("tt")}
    for i,(r,x) in rank.items(): x["n"].startswith("7/7") or todo.setdefault(i,(x["n"],[],x["d"],"",""))
    def cm(i):
        try: return i,json.loads(fetch("https://v3-cinemeta.strem.io/meta/series/%s.json"%i,tries=2,timeout=25)).get("meta") or {}
        except Exception: return i,None
    S2={};pics=pk.get("pics",{})
    with ThreadPoolExecutor(6) as ex:
        for i,m in ex.map(cm,todo):
            t,chs,d,wy,wp_=todo[i];x=rank.get(i,(9999,None))
            if m is None: 
                if i in old: S2[i]=old[i]
                continue
            poster=("https://images.justwatch.com"+x[1]["p"].replace("{profile}","s332").replace("{format}","jpg")) if x[1] else (m.get("poster") or wp_)
            nm=re.sub(r"\s*\(.*?\)$","",t)
            if not poster and pics.get(i) is None and (wy or d):
                z=imdb_find(nm,wy or d[:4]);pics[i]=(z.get("i") or {}).get("imageUrl","") if z else ""
            poster=poster or pics.get(i)
            if not poster: continue
            if "media-amazon.com" in poster and "._V1_" in poster: poster=poster.split("._V1_")[0]+"._V1_UX342_.jpg"
            S2[i]={"i":i,"n":x[1]["n"] if x[1] else re.sub(r"\s*\(.*?\)$","",t),"y":(d or wy or m.get("released") or m.get("releaseInfo") or "")[:4],"d":d or (m.get("released") or "")[:10] or wy,"c":bool(m.get("name")),"s":((x[1] or {}).get("s") or m.get("description") or "")[:280],"P":poster,"ch":chs,"k":x[0],"r":m.get("imdbRating"),"v":len(m.get("videos") or [])}
    if len(S2)<0.7*len(old): raise SystemExit("Pakistani list shrank, keeping the old one")
    save("pakistan.json",{"shows":S2,"day":day,"found":found,"tried":tried,"pics":pics,"rank":rank})
    import collections
    print("years",sorted(collections.Counter(s["y"] for s in S2.values()).items())[-9:],"no Cinemeta page",sum(not s["c"] for s in S2.values()));print("shows",len(S2),collections.Counter(c for s in S2.values() for c in s["ch"] or ["-"]),"with episodes",sum(s["v"]>0 for s in S2.values()))
    print([(s["n"],s["d"],s["ch"],s["v"]) for s in sorted(S2.values(),key=lambda s:s["d"],reverse=True)[:45]]);print("popular",[(s["n"],s["y"],s["ch"]) for s in sorted(S2.values(),key=lambda s:s["k"])[:20]])
if pk["day"]!=day: main()
