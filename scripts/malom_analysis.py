"""M2B descriptive analysis. Aggregates and short reproducible witnesses only."""
from collections import Counter, defaultdict
from math import sqrt
import random
from statistics import mean
import time
from m2b import DB, SEED, emit, families, matches, resources, require, state, malom, egwy7
from test_malom import START, transform


def rho(x,y):
    mx,my=mean(x),mean(y)
    xx=sum((a-mx)**2 for a in x)
    yy=sum((b-my)**2 for b in y)
    if not xx*yy:
        return None
    return sum((a-mx)*(b-my) for a,b in zip(x,y))/sqrt(xx*yy)


def opening(db,eg):
    status,v,actions=db.rank(START)
    require(status=="ok" and len(actions)==24,"opening")
    rows=[]
    for a in sorted(actions,key=lambda a:a.move):
        point=a.move>>5&31
        k=(1<<point)+(8<<48)+(9<<52)+(1<<56)
        matches(k,a.wdl,-eg.query(k).wdl,"opening")
        orbit=min(transform(1<<point,i) for i in range(16)).bit_length()-1
        rows.append(dict(turn=malom.notation(a.move),orbit=malom.POINTS[orbit],wdl=a.wdl,
                         rank=a.rank,relative=a.relative,second=a.second,group=a.ultra))
    return dict(root=v.record(),placements=rows)


def pressure(db,p,actions):
    # At most two moves sampled per differentiated drawing root, one
    # native best and one inferior. Score only the opponent's next decision.
    moves={m.code():m for m in p.turns()}
    rows=[]
    for a in actions:
        m=moves[a.move]
        q=p.after(m)
        status,v,replies=db.rank(q.key())
        require(status=="ok" and v.wdl==0 and len(replies)>0,"draw replies")
        legal={move.code():move for move in q.turns()}
        safe=[r for r in replies if r.safe]
        loses_fast=sum(r.wdl<0 and r.dtm<=4 for r in replies)
        threats=0
        for r in safe:
            next_state=q.after(legal[r.move])
            threats+=any(t.victim is not None for t in next_state.turns())
        rows.append(dict(move=m.text(),rank=a.rank,group=a.ultra,second=a.second,
                    capture=int(m.victim is not None),replies=len(replies),safe=len(safe),
                    unsafe_share=1-len(safe)/len(replies),fast_loss_share=loses_fast/len(replies),
                    threat_share=threats/len(safe)))
    return rows


def run():
    t=time.monotonic()
    rng=random.Random(SEED)
    groups=families()
    material=[]
    ranks=[]
    dist={}
    total=Counter()
    ties=Counter()
    examples=[]
    pairs=[]
    pool=[]
    with malom.Reader(mib=16) as db, egwy7.Reader(mib=8) as eg:
        first=opening(db,eg)
        for s,rows in sorted(groups.items()):
            if db.query(rows[0][0]).error==3:
                continue
            rng.shuffle(rows)
            count=Counter()
            for k,w in rows[:72]:
                status,v,actions=db.rank(k)
                matches(k,status,"ok","analysis")
                total["roots"]+=1
                if not actions:
                    total["terminal"]+=1
                    continue
                total["changed_from_strong"]+=any((a.strong==0)!=(a.ultra==0) for a in actions)
                if v.wdl:
                    total["decisive"]+=1
                    require(all(a.strong==0 for a in actions if not a.ultra),"unsafe decisive")
                    continue
                safe=[a for a in actions if a.safe]
                best=[a for a in safe if not a.ultra]
                require(len(best)>0 and all(a.safe for a in actions if not a.ultra),"harm")
                total["draw"]+=1
                total["witnessed_draw"]+=w
                total["multiple_safe"]+=len(safe)>1
                total["unique_preferred"]+=len(best)==1
                total["unique_among_multiple"]+=len(safe)>1 and len(best)==1
                total["different_classes"]+=len({a.rank for a in safe})>1
                total["second_breaks_best"]+=len(best)<sum(a.rank==v.rank for a in safe)
                total["different_preferences"]+=len(best)<len(safe)
                ties[len(best)]+=1
                count[v.rank]+=1
                ranks.append(v.rank)
                material.append(s//1000+s//10%10-s//100%10-s%10)
                if len(best)<len(safe):
                    pool.append((k,w,s))
            dist[s]=count
            if len(dist)%40==0:
                resources(ram=384)
                print("sectors",len(dist),total["draw"],flush=True)
        rng.shuffle(pool)
        for k,w,s in pool[:640]:
            status,v,actions=db.rank(k)
            matches(k,status,"ok","pressure")
            good=rng.choice([a for a in actions if not a.ultra])
            lesser=rng.choice([a for a in actions if a.safe and a.ultra])
            pair=pressure(db,state(k),[good,lesser])
            pairs.append(pair)
            a,b=pair
            if a["safe"]<b["safe"] and a["unsafe_share"]>b["unsafe_share"] and a["rank"]>b["rank"]:
                examples.append(dict(position=state(k).text(),replay=w,sector=s,
                    safe=sum(x.safe for x in actions),preferred=sum(x.ultra==0 for x in actions),
                    choices=pair))
    effects={}
    for feature in ["safe","unsafe_share","fast_loss_share","threat_share","capture","replies"]:
        x=[a[feature] for a,b in pairs]
        y=[b[feature] for a,b in pairs]
        effects[feature]=dict(preferred=mean(x),inferior=mean(y),greater=sum(i>j for i,j in zip(x,y)),
            equal=sum(i==j for i,j in zip(x,y)),point_biserial=rho([1]*len(x)+[0]*len(y),x+y),
            rank_correlation=rho([a["rank"] for a,b in pairs]+[b["rank"] for a,b in pairs],x+y))
    examples.sort(key=lambda e:(-e["replay"],e["choices"][0]["safe"],-e["choices"][1]["safe"]))
    chosen=examples[:3]
    for e in examples:
        a,b=e["choices"]
        if b["capture"] and not a["capture"] and e not in chosen:
            chosen.append(e)
            if len(chosen)>=6:
                break
    emit("analysis",dict(seed=SEED,seconds=time.monotonic()-t,opening=first,**total,ties=ties,
        rank_hist=Counter(ranks),material_r=rho(material,ranks),distribution=dist,pair_count=len(pairs),
        effects=effects,examples=chosen))


if __name__=="__main__":
    run()
