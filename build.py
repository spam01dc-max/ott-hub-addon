"""Build the static addons in public/ from state/."""
from common import *
import shutil,html
P="public/";shutil.rmtree(P,ignore_errors=True);today=time.strftime("%Y-%m-%d")
CHT=load("charts.json",{});LIB=load("library.json",{});N10=load("netflix10.json",{"lists":{}});PK=load("pakistan.json",{"shows":{}})
G={"act":"Action","cmy":"Comedy","drm":"Drama","trl":"Thriller","crm":"Crime","rma":"Romance","hrr":"Horror","scf":"Sci-Fi","fnt":"Fantasy","ani":"Animation","fml":"Family","doc":"Documentary","rly":"Reality"}
def meta(x,t,note=""):
    m={"id":x["i"],"type":t,"name":x["n"],"poster":x.get("P") or "https://images.justwatch.com"+x["p"].replace("{profile}","s332").replace("{format}","jpg")}
    if x.get("y"): m["releaseInfo"]=str(x["y"])
    s=(note+"\n\n" if note else "")+(x.get("s") or "")
    if s.strip(): m["description"]=s.strip()
    if x.get("r"): m["imdbRating"]=str(x["r"])
    return m
def out(path,o): os.makedirs(os.path.dirname(P+path),exist_ok=True);json.dump(o,open(P+path,"w"),ensure_ascii=False,separators=(",",":"))
def pages(hub,t,cid,M,genre=None):
    """Page of 100. Extra props go in the file name, the way Stremio asks for them."""
    for k in range(0,max(len(M),1),100):
        e="&".join(["genre=%s"%genre]*bool(genre)+["skip=%d"%k]*bool(k))
        out("%s/catalog/%s/%s%s.json"%(hub,t,cid,"/"+e if e else ""),{"metas":M[k:k+100],"cacheMaxAge":3600})
    if len(M)%100==0 and M: out("%s/catalog/%s/%s/%s.json"%(hub,t,cid,"&".join(["genre=%s"%genre]*bool(genre)+["skip=%d"%len(M)])),{"metas":[]})
def new(L): return sorted([x for x in L if x["d"] and x["d"]<=today],key=lambda x:x["d"],reverse=True)
stats=[]
def cat(hub,cats,t,cid,name,lists,home,paged=True):
    """lists: ordered {option: metas}. The first option is also the default when nothing is picked."""
    lists={o:M for o,M in lists.items() if len(M)>=5}
    if not lists: return
    ex={"name":"genre","options":list(lists)}
    if not home: ex["isRequired"]=True
    else: pages(hub,t,cid,next(iter(lists.values())))
    for o,M in lists.items(): pages(hub,t,cid,M,o)
    cats.append({"type":t,"id":cid,"name":name,"extra":[ex]+([{"name":"skip"}] if paged else [])});stats.append((hub,name,t,home,{o:len(M) for o,M in lists.items()}))
A={a[0]:a for a in APPS}
def app(hub,cats,key,home):
    _,nm,_n,cs,_h=A[key]
    for t,_o in TYPES:
        cat(hub,cats,t,key+"-top",nm+": Trending",{NAME[c]:[meta(x,t) for x in CHT.get("%s/%s/%s"%(key,c,t),[])] for c in cs},home,False)
    for t,_o in TYPES:
        if len(cs)>1: cat(hub,cats,t,key+"-all",nm+": All",{NAME[c]:[meta(x,t) for x in LIB.get("%s/%s/%s"%(key,c,t),[])] for c in cs},0)
        else:
            L=LIB.get("%s/%s/%s"%(key,cs[0],t),[]);O={"Popular":L,"New":new(L)}
            for g,l in G.items():
                q=[x for x in L if g in x["g"]]
                if len(q)>=8: O[l]=q
            cat(hub,cats,t,key+"-all",nm+": All",{o:[meta(x,t) for x in M] for o,M in O.items()},0)
HUBS=[]
def hub(h,name,desc,cats,extra=None):
    m={"id":"community.ott-hub."+h,"version":"1.0.0","name":name,"description":desc,"resources":["catalog"]+(extra or []),"types":sorted({c["type"] for c in cats}),"idPrefixes":["tt"],"catalogs":cats}
    out(h+"/manifest.json",m);n=len(json.dumps(m,separators=(",",":")));HUBS.append((h,name,desc,n));assert n<8192,(h,n)
c=[]
for k in ("jiohotstar","sonyliv","zee5"): app("india",c,k,1)
for k in ("mxplayer","lionsgate","shemaroo","hungama"): app("india",c,k,0)
hub("india","OTT Hub: India","JioHotstar, SonyLIV, ZEE5, MX Player, Lionsgate Play, ShemarooMe and Hungama. Trending rows plus full lists by genre.",c)
c=[]
for t,_ in TYPES: cat("global",c,t,"all-top","Trending: all apps",{n:[meta(x,t) for x in CHT.get("all/%s/%s"%(k,t),[])] for n,k in COUNTRIES},1,False)
for t,_ in TYPES: cat("global",c,t,"netflix-10","Netflix: Official Top 10",{n:[meta(x,t,"Number %d on Netflix's official weekly Top 10 in %s, week to %s."%(x["w"],n,N10.get("week"))) for x in N10["lists"].get("%s/%s"%(k,t),[])] for n,k in COUNTRIES},1,False)
for k in ("netflix","prime","disney","hbomax","paramount","appletv"): app("global",c,k,1)
hub("global","OTT Hub: Global","Netflix, Prime Video, Disney+, HBO Max, Paramount+ and Apple TV. Pick a country to see what is trending there.",c)
c=[]
for k in ("hulu","peacock"): app("usa",c,k,1)
for k in ("amcplus","starz","mgmplus","discovery","britbox","tubi","pluto","crunchyroll","mubi"): app("usa",c,k,0)
hub("usa","OTT Hub: USA and more","Hulu, Peacock, AMC+, Starz, MGM+, Discovery+, BritBox, Tubi, Pluto TV, Crunchyroll and MUBI.",c)
c=[];S=list(PK["shows"].values())
f=lambda x:meta(x,"series","Channel: "+", ".join(x["ch"]) if x["ch"] else "")
lab={"ARY Digital":"ARY Digital","Hum TV":"Hum TV","Geo TV":"Geo TV","Green Entertainment":"Green Entertainment","PTV":"PTV","A-Plus":"A-Plus","Urdu 1":"Urdu 1"}
byd=sorted(S,key=lambda x:(x["d"] or x["y"] or "0"),reverse=True)
year=lambda x:(x["d"] or x["y"] or "")[:4]
rec=sorted([x for x in S if x["d"]<=today],key=lambda x:(year(x),x["d"]),reverse=True)
def chan(L): return dict([("All",[f(x) for x in L])]+[(v,[f(x) for x in L if k in x["ch"]]) for k,v in lab.items()])
cat("pakistan",c,"series","pk-new","Pakistani Dramas: Latest",chan(rec),1)
cat("pakistan",c,"series","pk-top","Pakistani Dramas: Popular",chan(sorted(S,key=lambda x:(x["k"],-float(x["r"] or 0)))),1)
hub("pakistan","OTT Hub: Pakistani Dramas","Dramas from ARY Digital, Hum TV, Geo TV, Green Entertainment, PTV and more.",c,[{"name":"meta","types":["series"],"idPrefixes":["tt"]}])
n=0
for x in S:
    if not x.get("c"): m=f(x);m["videos"]=[];out("pakistan/meta/series/%s.json"%x["i"],{"meta":m});n+=1
base="https://"+os.environ.get("HUB_HOST","spam01dc-max.github.io/ott-hub-addon")
cards="".join('<section><h2>%s</h2><p>%s</p><a href="https://web.stremio.com/#/addons?addon=%s">Install</a> <a class="b" href="stremio://%s">Open in Stremio app</a><input readonly onclick="this.select()" value="%s"></section>'%(html.escape(nm),html.escape(d),urllib.parse.quote("%s/%s/manifest.json"%(base,h),safe=""),"%s/%s/manifest.json"%(base[8:],h),"%s/%s/manifest.json"%(base,h)) for h,nm,d,_ in HUBS)
open(P+"index.html","w").write('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>OTT Hub for Stremio</title><style>body{font:17px system-ui;max-width:640px;margin:0 auto;padding:28px 18px;background:#13111c;color:#f4f2fa}section{background:#211d31;border-radius:14px;padding:18px;margin:16px 0}h2{margin:0 0 6px}p{color:#c9c3dc}a{display:inline-block;background:#7b5bf5;color:#fff;padding:11px 18px;border-radius:9px;text-decoration:none;margin:4px 4px 12px 0}.b{background:#3a3455}input{width:100%;box-sizing:border-box;padding:9px;border-radius:8px;border:0;background:#13111c;color:#c9c3dc}</style><h1>OTT Hub for Stremio</h1><p>Install these in order. Log in to Stremio first with the account your TV uses. These are lists only and host no video. Data: JustWatch, Netflix Top 10, Wikipedia, Wikidata, Cinemeta, IMDb.</p>'+cards)
print("hubs",[(h,n) for h,_,_,n in HUBS],"own detail pages",n);print("catalogs",len(stats),"home rows",sum(1 for s in stats if s[3]))
for s in stats: print(s[0],"|",s[1],s[2],"HOME" if s[3] else "",dict(list(s[4].items())[:7]))
