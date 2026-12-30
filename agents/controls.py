"""Reproducible research controls on the independent diagram. Never imported by the site."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import random
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/"tests")]
from reference import Game, State, Turn, NEAR, TRIPLES

MATCH=(50,3)
CONTROLS=("random","capture","craft","safe","strong","pressure","private")
PROVED={"safe","strong","pressure","private"}


@dataclass(frozen=True)
class Budget:
    probes: int=20000
    seconds: float=15.0


@dataclass(frozen=True)
class Decision:
    move: Turn
    ties: tuple[Turn,...]
    probes: int
    elapsed: float


def features(state,side):
    own=state.board.count(side)
    mobility=sum(state.board[j]=="." for i,c in enumerate(state.board)
                 if c==side for j in NEAR[i])
    if not state.reserve(side) and own==3:
        mobility=6
    potential=mills=0
    for line in TRIPLES:
        a,b,c=(state.board[i] for i in line)
        n=(a==side)+(b==side)+(c==side)
        if n==3:
            mills+=1
        elif n==2 and "." in (a,b,c):
            potential+=1
    return state.total(side)*130 + mills*12 + potential*17 + mobility*4


def craft(p,t):
    c=p.after(t)
    return 100000 if c.status() else features(c,p.player)-features(c,p.enemy)


def exact(db,p,turns):
    e=db.evaluate(p.key())
    actions={a["code"]:a for a in e["actions"]}
    if (e["status"]!="ok" or len(actions)!=len(turns) or
        actions.keys()!={t.code() for t in turns} or not turns):
        raise ValueError(f"Incomplete exact support at {p.text()}")
    root=e["root"]["wdl"]
    if root!=max(a["wdl"] for a in actions.values()):
        raise ValueError("Invalid parent perspective")
    for a in actions.values():
        if (a["wdl_optimal"]!=(a["wdl"]==root) or
            a["distance_optimal"]!=(a["wdl"]==root and a["dtm"]==e["root"]["dtm"])):
            raise ValueError("Incomplete tie set")
    return root,actions


class Control:
    def __init__(self,name,seed,db=None,private=None,budget=Budget()):
        if name not in CONTROLS:
            raise ValueError(name)
        self.name,self.seed=name,seed
        self.rng=random.Random(seed)
        self.db,self.private,self.budget=db,private,budget

    def choose(self,g:Game):
        start=time.perf_counter()
        turns=g.state.turns()
        if g.status(turns):
            raise ValueError("Game over")
        n=0

        def charge(count):
            nonlocal n
            n+=count
            if n>self.budget.probes or time.perf_counter()-start>self.budget.seconds:
                raise TimeoutError(f"{self.name} exceeded its decision budget")

        ties=turns
        if self.name=="capture":
            ties=[t for t in turns if t.victim is not None] or turns
        elif self.name=="craft":
            scores={t:craft(g.state,t) for t in turns}
            best=max(scores.values())
            ties=[t for t in turns if scores[t]==best]
        elif self.name in PROVED:
            charge(1+len(turns))
            root,a=exact(self.db,g.state,turns)
            key="wdl_optimal" if self.name=="safe" else "distance_optimal"
            ties=[t for t in turns if a[t.code()][key]]
            if self.name=="private":
                # Only private functional comparisons. Never retain move records or use for tuning.
                charge(1+len(turns))
                status,v,choices=self.private.rank(g.state.key())
                preferred={x.move for x in choices if x.ultra==0}
                if (status!="ok" or root!=v.wdl or {x.move for x in choices}!=a.keys()
                    or not preferred.issubset({t.code() for t in ties})):
                    raise ValueError("Incompatible reference")
                ties=[t for t in ties if t.code() in preferred]
            elif self.name=="pressure" and root==0 and len(ties)>1:
                scores={}
                for t in ties:
                    child=g.next(t)
                    replies=child.state.turns()
                    if child.status(replies):
                        scores[t]=(0,0,0)
                        continue
                    charge(1+len(replies))
                    reply_root,b=exact(self.db,child.state,replies)
                    if reply_root!=0:
                        raise ValueError("Draw changed across edge")
                    unsafe=[x for x in b.values() if x["wdl"]==-1]
                    fast=sum(x["dtm"]<=4 for x in unsafe)
                    # Uniform legal replies, then immediate tactical errors and scarcity.
                    scores[t]=(len(unsafe)/len(b),fast/len(b),len(unsafe)-len(b))
                best=max(scores.values())
                ties=[t for t in ties if scores[t]==best]
        if not ties:
            raise ValueError("Empty optimal set")
        charge(0)
        return Decision(self.rng.choice(ties),tuple(ties),n,time.perf_counter()-start)


def match(white,black,prefix=(),cap=600,initial=State(),trace=None):
    """The cap censors a game. It never awards a draw. Histories include the entire prefix."""
    g=Game(initial,MATCH)
    agents=(white,black)
    private=any(a.name=="private" for a in agents)
    if trace is not None and private:
        raise ValueError("Restricted comparison is aggregate-only")
    codes=[]
    for code in prefix:
        move=next((m for m in g.state.turns() if m.code()==code),None)
        if move is None:
            raise ValueError("Illegal prefix")
        g=g.play(move)
        codes.append(code)
    times=[0.,0.]
    probes=[0,0]
    while not (end:=g.status()) and len(codes)<cap:
        i=int(g.state.player=="b")
        d=agents[i].choose(g)
        g=g.play(d.move)
        codes.append(d.move.code())
        times[i]+=d.elapsed
        probes[i]+=d.probes
    if trace is not None:
        trace.update(start=initial.text(),limits=MATCH,agents=[(a.name,a.seed) for a in agents],
                     prefix=len(prefix),moves=codes,end=end,last=g.state.text())
    return dict(result=(g.state.enemy if end in (1,2) else "draw" if end else "censored"),
                end=end,plies=len(codes),seconds=times,probes=probes)


def replay(row):
    g=Game(State.parse(row["start"]),tuple(row["limits"]))
    for code in row["moves"]:
        t=next((m for m in g.state.turns() if m.code()==code),None)
        if t is None:
            raise ValueError("Corrupt replay")
        g=g.play(t)
    if g.status()!=row["end"] or g.state.text()!=row["last"]:
        raise ValueError("Replay diverged")
    return g
