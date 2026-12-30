import json,os,time,urllib.request,urllib.parse,re
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36"
BOT="ott-hub-catalog/1.0 (personal, non-commercial)"
S="state/"
COUNTRIES=[("India","IN"),("USA","US"),("UK","GB"),("Pakistan","PK"),("UAE","AE"),("Canada","CA"),("Australia","AU"),("South Korea","KR"),("Japan","JP"),("Turkey","TR"),("Germany","DE"),("France","FR"),("Spain","ES"),("Brazil","BR")]
ALL=[c for _,c in COUNTRIES]; NAME={c:n for n,c in COUNTRIES}
# key, row name, JustWatch app names, countries (first = default), on home screen
APPS=[
("netflix","Netflix",["Netflix"],ALL,1),
("prime","Prime Video",["Amazon Prime Video"],ALL,1),
("jiohotstar","JioHotstar",["JioHotstar"],["IN"],1),
("sonyliv","SonyLIV",["Sony Liv"],["IN"],1),
("zee5","ZEE5",["Zee5"],["IN","PK","AE","AU"],1),
("disney","Disney+",["Disney Plus"],["US","GB","CA","AU","AE","KR","JP","TR","DE","FR","ES","BR"],1),
("hulu","Hulu",["Hulu"],["US"],1),
("hbomax","HBO Max",["HBO Max"],["US","GB","AU","PK","TR","DE","FR","ES","BR"],1),
("paramount","Paramount+",["Paramount Plus","Paramount Plus Premium","Paramount Plus Essential"],["US","GB","CA","AU","DE","FR","BR"],1),
("peacock","Peacock",["Peacock Premium","Peacock Premium Plus"],["US"],1),
("appletv","Apple TV",["Apple TV"],["US","IN","GB","AE","CA","AU","KR","JP","TR","DE","FR","ES","BR"],1),
("mxplayer","MX Player",["MX Player","Amazon MX Player"],["IN"],0),
("lionsgate","Lionsgate Play",["Lionsgate Play"],["IN"],0),
("crunchyroll","Crunchyroll",["Crunchyroll"],["IN","US","GB","CA","AU","AE"],0),
("mubi","MUBI",["MUBI"],["IN","US","GB"],0),
("shemaroo","ShemarooMe",["ShemarooMe"],["IN"],0),
("hungama","Hungama Play",["Hungama Play"],["IN"],0),
("amcplus","AMC+",["AMC+"],["US","CA","AU"],0),
("starz","Starz",["Starz"],["US"],0),
("mgmplus","MGM+",["MGM Plus"],["US"],0),
("discovery","Discovery+",["Discovery +","Discovery+"],["US","GB"],0),
("britbox","BritBox",["BritBox"],["US","CA","AU"],0),
("tubi","Tubi",["Tubi TV"],["US","GB","CA","AU"],0),
("pluto","Pluto TV",["Pluto TV"],["US","GB","CA"],0),
]
TYPES=[("movie","MOVIE"),("series","SHOW")]
def load(n,d):
    try: return json.load(open(S+n))
    except (OSError,ValueError): return d
def save(n,o):
    os.makedirs(S,exist_ok=True); json.dump(o,open(S+n+".tmp","w"),ensure_ascii=False,separators=(",",":")); os.replace(S+n+".tmp",S+n)
def fetch(url,data=None,headers=None,tries=4,timeout=60):
    for k in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(url,data,dict({"User-Agent":UA},**(headers or {}))),timeout=timeout).read()
        except Exception as e:
            err=e
            if getattr(e,"code",0) in (400,404,422): break
            time.sleep(int(getattr(e,"headers",None) and e.headers.get("Retry-After") or 4*(k+1)))
    raise err
class Slow(Exception): "JustWatch asked us to slow down, or this run used its share."
LEFT=[int(os.environ.get("JW_BUDGET","90"))]
def gql(q,v=None):
    """One polite JustWatch call: about one a second, a fixed share per script, and a full stop on the first 429."""
    if LEFT[0]<=0: raise Slow("share used")
    LEFT[0]-=1;time.sleep(1)
    try: d=json.loads(fetch("https://apis.justwatch.com/graphql",json.dumps({"query":q,"variables":v or {}}).encode(),{"Content-Type":"application/json"},tries=1))
    except Exception as e:
        if getattr(e,"code",0)==429: LEFT[0]=0;save("pause.json",{"until":time.time()+3*3600});raise Slow("429")
        raise
    if d.get("errors"): raise RuntimeError(d["errors"][0]["message"])
    return d["data"]
if load("pause.json",{}).get("until",0)>time.time(): LEFT[0]=0
C='content(country:$c,language:"en"){title originalReleaseYear originalReleaseDate shortDescription posterUrl externalIds{imdbId} genres{shortName} scoring{imdbScore}}'
def slim(n):
    c=n["content"];i=(c["externalIds"] or {}).get("imdbId")
    if not i or not i.startswith("tt") or not c["posterUrl"]: return None
    return {"i":i,"n":c["title"],"y":c["originalReleaseYear"],"d":c["originalReleaseDate"] or "","s":(c["shortDescription"] or "")[:280],"p":c["posterUrl"],"g":[g["shortName"] for g in c["genres"]],"r":(c["scoring"] or {}).get("imdbScore")}
norm=lambda s:re.sub(r"[^a-z0-9]","",(s or "").lower().replace("&","and"))
import unicodedata
def flat(s): return norm(unicodedata.normalize("NFKD",s or "").encode("ascii","ignore").decode())
def imdb_find(title,year=None,series=True):
    """IMDb's public search suggestions. Exact title, right kind, and year within one when a year is known."""
    q=re.sub(r"\s+"," ",unicodedata.normalize("NFKD",title).encode("ascii","ignore").decode().lower()).strip()
    if not q: return None
    try: D=json.loads(fetch("https://v3.sg.media-imdb.com/suggestion/x/%s.json"%urllib.parse.quote(q),tries=2,timeout=25)).get("d",[])
    except Exception: return None
    time.sleep(.15)
    M=[x for x in D if x["id"].startswith("tt") and flat(x.get("l"))==flat(title) and ((x.get("qid") in("tvSeries","tvMiniSeries"))==series) and x.get("qid") not in("videoGame","podcastSeries","musicVideo")]
    if year: M=[x for x in M if x.get("y") and abs(x["y"]-int(year))<=1]
    return M[0] if len(M)==1 or (M and year) else None
