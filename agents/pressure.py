"""Independent exact graph control. Only public WDL and distance fields are consulted."""
from dataclasses import dataclass
from math import exp

# Wire v1 lines, used for a bounded fallible opponent model, never for legality.
LINES=tuple((1<<(r+(p-1)%8)) | (1<<(r+p)) | (1<<(r+(p+1)%8))
            for r in (0,8,16) for p in (0,2,4,6))+tuple(0x10101<<p for p in (0,2,4,6))


@dataclass(frozen=True)
class Arc:
    action:int
    key:int
    outcome:int
    turns:int


def role(k):
    w,b=k&0xffffff,(k>>24)&0xffffff
    return (b,w) if k>>56 else (w,b)


def appeal(arc):
    """Reply attractiveness from the player who just acted, without perfect labels."""
    b,a=role(arc.key)
    t=(arc.action>>5)&31
    value=2.2*(arc.action>>10!=31)+.23*(t%2==0)+.16*(8<=t<16)
    for line in LINES:
        x=(a&line).bit_count()
        y=(b&line).bit_count()
        if x==2 and not y:
            value+=.58
        elif y==2 and not x:
            value-=.6
    return value


def likelihood(arcs):
    mass=[exp(appeal(a)) for a in arcs]
    total=sum(mass)
    captures=sum(a.action>>10!=31 for a in arcs)
    n=len(arcs)
    p=[.10/n+.25*((a.action>>10!=31)/captures if captures else 1/n)+.65*m/total
       for a,m in zip(arcs,mass,strict=True)]
    assert abs(sum(p)-1)<1e-10
    return p


class Rank:
    """Rank all exact ties. Truncation affects only the pressure estimate."""
    def __init__(self,db,api,watch,cap=1_000_000):
        self.db=db
        self.api=api
        self.watch=watch
        self.cache={}
        self.priors={}
        self.seen=0
        self.cap=cap

    def fill(self,keys):
        unseen=list(dict.fromkeys(k for k in keys if k not in self.cache))
        for i in range(0,len(unseen),256):
            roots=unseen[i:i+256]
            rows={}
            ids=dict.fromkeys(roots)
            for key in roots:
                n=self.api.inspect(key)
                if n<=0:
                    raise ValueError("Not a live state")
                children=self.api.keys[:n]
                rows[key]=list(zip(self.api.codes[:n],children,strict=True))
                ids.update(dict.fromkeys(children))
            self.seen+=len(ids)
            if self.seen>self.cap:
                raise TimeoutError("Exact action limit")
            raw=self.db.batch(list(ids),"block")
            if any(v.error or (v.dtm<0)!=(v.wdl==0) for v in raw):
                raise ValueError("Missing or corrupt child")
            vals=dict(zip(ids,raw,strict=True))
            for k,edges in rows.items():
                a=tuple(Arc(m,c,-vals[c].wdl,vals[c].dtm+1 if vals[c].dtm>=0 else -1) for m,c in edges)
                best=max(a,key=lambda x:(x.outcome,-x.outcome*x.turns))
                if (best.outcome,best.turns)!=(vals[k].wdl,vals[k].dtm):
                    raise ValueError("Graph backup")
                self.cache[k]=a
            self.watch.check()

    def ties(self,key):
        row=self.cache[key]
        return [a for a in row if a.outcome==0]

    def score(self,k):
        if k not in self.priors:
            replies=self.cache[k]
            if max(a.outcome for a in replies)!=0:
                raise ValueError("Not a drawn child")
            prob=likelihood(replies)
            mistakes=[a.outcome<0 for a in replies]
            hazard=sum(p for p,m in zip(prob,mistakes) if m)
            speed=sum(p/(1+a.turns/20) for p,a in zip(prob,replies) if a.outcome<0)
            safe=sorted(((p,a) for p,a in zip(prob,replies) if a.outcome==0),
                        key=lambda t:-t[0])
            self.priors[k]=(sum(mistakes)/len(replies),hazard,speed,safe)
        return self.priors[k]

    def most(self,arcs):
        return max(arcs,key=lambda a:self.score(a.key)[1:3])

    def order(self,key,method):
        self.fill([key])
        arcs=self.cache[key]
        best=max(arcs,key=lambda a:(a.outcome,-a.outcome*a.turns))
        if best.outcome:
            return [a for a in arcs if (a.outcome,a.turns)==(best.outcome,best.turns)]
        safe=self.ties(key)
        self.fill(a.key for a in safe)
        if method=="fraction":
            return sorted(safe,key=lambda a:(-self.score(a.key)[0],-self.score(a.key)[2]))
        if method=="weighted":
            return sorted(safe,key=lambda a:self.score(a.key)[1:3],reverse=True)
        if method!="second":
            raise ValueError(method)
        branches=[arc.key for a in safe for p,arc in self.score(a.key)[3][:2]]
        self.fill(branches)
        self.fill(c.key for b in branches for c in self.ties(b))
        def two(a):
            _,first,speed,survivors=self.score(a.key)
            follow=0.
            for p,b in survivors[:2]:
                choice=self.most(self.ties(b.key))
                follow+=p*self.score(choice.key)[1]
            return first+follow,speed
        return sorted(safe,key=two,reverse=True)
