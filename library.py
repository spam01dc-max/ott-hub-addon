"""Daily: the popular library of each app and country (500 titles for the default country, India and USA, 200 elsewhere)."""
from common import *
Q="query X($c:Country!,$a:String,$f:TitleFilter){popularTitles(country:$c,first:100,after:$a,sortBy:POPULAR,filter:$f){pageInfo{endCursor hasNextPage} edges{node{"+C+"}}}}"
lib=load("library.json",{});pk=load("packages.json",{});day=time.strftime("%Y-%m-%d");done=load("library_day.json",{});n=0
for key,_,names,cs,_h in APPS:
    for c in cs:
        sh=[pk.get(c,{}).get(x) for x in names if pk.get(c,{}).get(x)]
        if not sh: continue
        for t,o in TYPES:
            k="%s/%s/%s"%(key,c,t)
            if done.get(k)==day: continue
            a=None;L={}
            try:
                for _p in range(5 if c in(cs[0],"IN","US") else 2):
                    d=gql(Q,{"c":c,"a":a,"f":{"objectTypes":[o],"packages":sh}})["popularTitles"]
                    for e in d["edges"]:
                        x=slim(e["node"])
                        if x: L.setdefault(x["i"],x)
                    a=d["pageInfo"]["endCursor"]
                    if not d["pageInfo"]["hasNextPage"]: break
                if L: lib[k]=list(L.values())
                done[k]=day;n+=1
            except Exception as e: print("library",k,str(e)[:90],flush=True)
    save("library.json",lib);save("library_day.json",done);print(key,"ok",flush=True)
print("library lists refreshed",n,"| lists",len(lib),"| titles",sum(map(len,lib.values())))
