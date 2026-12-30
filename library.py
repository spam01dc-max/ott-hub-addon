"""Hourly: a few of the full lists, oldest first, so every list is renewed about once a day.
500 titles for the default country, India and USA, 200 elsewhere."""
from common import *
Q="query X($c:Country!,$a:String,$f:TitleFilter){popularTitles(country:$c,first:100,after:$a,sortBy:POPULAR,filter:$f){pageInfo{endCursor hasNextPage} edges{node{"+C+"}}}}"
lib=load("library.json",{});pk=load("packages.json",{});done=load("library_day.json",{});n=0
hour=lambda back:time.strftime("%Y-%m-%dT%H",time.gmtime(time.time()-back*3600))
jobs=sorted(((done.get("%s/%s/%s"%(k,c,t),""),k,names,cs,c,t,o) for k,_,names,cs,_h in APPS for c in cs for t,o in TYPES),key=lambda j:j[0])
try:
    for was,key,names,cs,c,t,o in jobs[:14]:
        if was>hour(20): break
        k="%s/%s/%s"%(key,c,t);sh=[pk.get(c,{}).get(x) for x in names if pk.get(c,{}).get(x)]
        if not sh: done[k]=hour(0);continue
        a=None;L={}
        try:
            for _p in range(5 if c in(cs[0],"IN","US") else 2):
                d=gql(Q,{"c":c,"a":a,"f":{"objectTypes":[o],"packages":sh}})["popularTitles"]
                for e in d["edges"]:
                    x=slim(e["node"])
                    if x: L.setdefault(x["i"],x)
                a=d["pageInfo"]["endCursor"]
                if not d["pageInfo"]["hasNextPage"]: break
            if L: lib[k]=list(L.values());n+=1
        except Slow: raise
        except Exception as e: print("library",k,str(e)[:90])
        done[k]=hour(0)
except Slow as e: print("library, stopping early:",e)
save("library.json",lib);save("library_day.json",done);print("library lists refreshed",n,"of",len(lib))
