"""New trajectory and setup cohorts, with a one-turn buffer on both sides."""
from common import OUT,ROOT,Watch,SPLIT,orient,family,partition,transform,state_text,save
from reference import State
from differential import Native,U16,U64,INT,UINT
from sample import load,simulate,START
from pairs import digest
from compare import read
from collections import Counter
import random
import json


PLAN=ROOT/"configs/separation.json"
CFG=json.loads(PLAN.read_text())
ORDER=list(CFG["counts"])


def prior(api,watch):
    seen={}
    for name in ("pilot","f1","active","practice"):
        sample=load(name)
        seen.update(zip(sample["family"].tolist(),sample["key"].tolist()))
    for name in ("pilot","policy","dev","related","practice-small","practice","flying","final"):
        for row in read(name+"-roots"):
            k=State.parse(row["pos"]).key()
            seen[family(k)]=k
    count=len(seen)
    logs={}
    lines=0
    archive=set()
    # New studies must not retroactively change the historical exclusion list.
    receipt=ROOT/"docs/research/campaign/separation.json"
    registered=(json.loads(receipt.read_text("utf8"))["apart-selection"]["history"]["logs"]
                if receipt.is_file() else None)
    def remember(moves):
        nonlocal lines
        n=len(moves)
        keys,states=(U64*(n+1))(),(INT*(n+1))()
        clock,occ=(UINT*(n+1))(),(UINT*(n+1))()
        rc=api.replay(START,50,3,(U16*n)(*moves),n,keys,states,clock,occ)
        if rc or any(states[:n]):
            raise ValueError("Invalid previous history")
        archive.update(keys[:n+1])
        lines+=1

    def sources(pattern):
        for log in sorted(OUT.glob(pattern)):
            if registered is not None and log.name not in registered:
                continue
            logs[log.name]=digest(log)
            yield log
    for log in sources("*-games.jsonl"):
        spec=read(log.name[:-len("-games.jsonl")]+"-spec")
        openings=read(spec["split"]+"-openings")
        assert spec["digest"]==digest(OUT/(spec["split"]+"-openings.json"))
        for block in log.read_text().splitlines():
            for game in json.loads(block)["games"]:
                remember(openings[game["opening"]]["prefix"]+game["moves"])
        watch.check()
    for pattern in ("*-games.json","*-replays.json","practice*-lines.json"):
        for log in sources(pattern):
            for game in json.loads(log.read_text()):
                remember(game if isinstance(game,list) else game["moves"])
            watch.check()
    for log in sources("opening-play-*.jsonl"):
        for block in log.read_text().splitlines():
            for game in json.loads(block)["games"]:
                remember(game["moves"])
    for k in archive:
        seen.setdefault(family(k),k)
    if registered is not None and logs.keys()!=registered.keys():
        raise ValueError("Missing prior logs for the recorded separation panel")
    watch.check()
    print("Earlier",count,"plus",lines,"games =",len(seen),"families",flush=True)
    return seen,dict(origins=count,families=len(seen),games=lines,logs=logs)


def synthetic(rng,index,placing):
    if placing:
        t=rng.randrange(15,18)
        side=t%2
        w=(t+1)//2-rng.randrange(3)
        b=t//2-rng.randrange(3)
        h,k=9-(t+1)//2,9-t//2
    else:
        w,b=rng.randrange(6,10),rng.randrange(3,10)
        if rng.randrange(2):
            w,b=b,w
        h=k=0
        side=rng.randrange(2)
    points=rng.sample(range(24),w+b)
    a=sum(1<<j for j in points[:w])
    c=sum(1<<j for j in points[w:])
    return a+(c<<24)+(h<<48)+(k<<52)+(side<<56),-1,index


def eligible(k):
    if k>>48&255:
        return 0<((k>>48&15)+(k>>52&15))<=3
    a,b,_,_=orient(k)
    return max(a.bit_count(),b.bit_count())>5


def candidates(prior,api,watch,seed):
    rng=random.Random(seed)
    buckets={name:[] for name in ORDER}
    recorded=set()
    def check(packet,tag):
        k,game,ply=packet
        f=family(k)
        if f in recorded or f in prior or partition(f)!=CFG['partition']:
            return False
        recorded.add(f)
        buckets[tag].append((k,game,ply,f))
        return True
    for g in range(CFG['games']):
        # Finish the native generator before invoking another operation on the ABI.
        path=[r for r in simulate(rng,api,g) if r[2]>=15 and eligible(r[0])]
        rng.shuffle(path)
        got=[0,0]
        for r in path:
            side=int(r[2]>=18)
            if got[side]<2:
                got[side]+=check(r,ORDER[side])
        if g%500==0:
            watch.check()
    for j in range(CFG["synthetic"]):
        r=synthetic(rng,j,j%2==0)
        if api.inspect(r[0])>0:
            check(r,ORDER[2+j%2])
    for rows in buckets.values():
        rng.shuffle(rows)
    print("Generated",list(map(len,buckets.values())),flush=True)
    return buckets


def select(prior,buckets,api,watch):
    images={}
    for bucket in buckets.values():
        for key,_,_,f in bucket:
            a,b,h,g=orient(key)
            for s in range(16):
                u,v=transform(a,s),transform(b,s)
                for k in [u+(v<<24)+(h<<48)+(g<<52),v+(u<<24)+(g<<48)+(h<<52)+(1<<56)]:
                    assert images.setdefault(k,f)==f
    banned=set()
    checked=0
    for i,k in enumerate(prior.values()):
        n=api.inspect(k)
        assert n>=0
        checked+=n
        for child in api.keys[:n]:
            if child in images:
                banned.add(images[child])
        if i%16384==0:
            watch.check()
    print("Reverse audit",checked,"arcs excluded",len(banned),"candidates",flush=True)
    unique=set()
    adjacent=set()
    games=set()
    accepted=[]
    stats={}
    for name,rows in buckets.items():
        reasons=Counter()
        for k,g,t,f in rows:
            if f in banned:
                reasons["previousParent"]+=1
                continue
            if g>=0 and g in games:
                reasons["game"]+=1
                continue
            n=api.inspect(k)
            assert n>0
            children={family(c) for c in api.keys[:n]}
            if any(c in prior for c in children):
                reasons["previousChild"]+=1
                continue
            if f in adjacent or not children.isdisjoint(unique):
                reasons["adjacent"]+=1
                continue
            assert f not in prior and f not in unique
            unique.add(f)
            adjacent.update(children)
            games.add(g)
            accepted.append(dict(key=k,source=g,ply=t,stratum=name))
            reasons["accepted"]+=1
            if reasons["accepted"]==CFG["counts"][name]:
                break
        stats[name]=dict(candidates=len(rows),**reasons)
        print(name,stats[name],flush=True)
        if reasons["accepted"]<CFG["counts"][name]:
            return None
        watch.check()
    assert unique.isdisjoint(adjacent) and unique.isdisjoint(prior) and len(accepted)==len(unique)
    return accepted,dict(counts=stats,arcs=checked,reverseExcluded=len(banned),images=len(images))


def main():
    watch=Watch(580,40<<20,1450)
    api=Native()
    pool,history=prior(api,watch)
    for seed in range(CFG["seed"],CFG["seed"]+3):
        cohorts=candidates(pool,api,watch,seed)
        result=select(pool,cohorts,api,watch)
        if result is not None:
            break
    if not result:
        raise ValueError("Insufficient independent families")
    accepted,filters=result
    boards=[state_text(r["key"]) for r in accepted]
    assert len(boards)==len(set(boards))==sum(CFG["counts"].values())
    for name,record in [("apart-blind",boards),("apart-source",accepted)]:
        path=OUT/(name+".json")
        if path.exists():
            assert read(name)==record
        else:
            save(path,record)
    info=dict(split=SPLIT,seed=seed,protocol=digest(PLAN),blind=digest(OUT/"apart-blind.json"),
              sources=digest(OUT/"apart-source.json"),generator=digest(ROOT/"experiments/apart.py"),
              history=history,filters=filters,run=watch.record())
    save(OUT/"apart-selection.json",info)
    print("Frozen",len(boards),info["blind"],info["run"])


if __name__=="__main__":
    main()
