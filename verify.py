"""Stop a broken build from going live, and say whether anything changed."""
import json,os,hashlib,glob,sys
P="public/";n=0;tot=0
for h in ("india","global","usa","pakistan"):
    m=json.load(open(P+h+"/manifest.json"));assert len(m["catalogs"])>=2,h
    for c in m["catalogs"]:
        x=c["extra"][0];B="%s%s/catalog/%s/%s"%(P,h,c["type"],c["id"])
        for p in ([] if x.get("isRequired") else [B+".json"])+[B+"/genre=%s.json"%o for o in x["options"]]:
            M=json.load(open(p))["metas"];assert M,p
            for k in M: assert k["id"].startswith("tt") and k["name"] and k["poster"].startswith("http"),k
            n+=1;tot+=len(M)
g={c["id"] for c in json.load(open(P+"global/manifest.json"))["catalogs"]}
assert {"netflix-top","prime-top","disney-top","all-top"}<=g,"a main app is missing"
H=hashlib.sha256()
for f in sorted(glob.glob(P+"**/*",recursive=True)):
    if os.path.isfile(f): H.update(f.encode());H.update(open(f,"rb").read())
old=open("state/live.sha").read() if os.path.exists("state/live.sha") else "";new=H.hexdigest()
if os.environ.get("GITHUB_OUTPUT"): open(os.environ["GITHUB_OUTPUT"],"a").write("changed=%s\n"%("true" if new!=old else "false"))
open("state/next.sha","w").write(new);print("verified",n,"lists,",tot,"titles on first pages | changed since last publish:",new!=old)
