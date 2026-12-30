"""Check the exact browser action set, transitions and history against M1."""
import json
import random
import subprocess
from differential import Native, synthetic, ROOT
from reference import Game

def run(seed=148139):
    rng=random.Random(seed)
    api=Native()
    states=[]
    games=[]
    for i in range(6000):
        s=synthetic(rng,i)
        n=api.inspect(s.key())
        assert n>=0
        states.append([s.text(),format(s.key(),"x"),api.status.value,
                       [[api.codes[j],format(api.keys[j],"x")] for j in range(n)]])
    for i in range(160):
        g=Game(limits=(50,3))
        start=g.state
        moves=[]
        expected=[]
        while True:
            actions=g.state.turns()
            row=(g.state.key(),g.status(actions),g.quiet,g.occurrences())
            expected.append(row)
            if row[1]:
                break
            turn=rng.choice(actions)
            moves.append(turn.code())
            g=g.next(turn)
        api.compare_game(start,g.limits,moves,expected)
        games.append([start.text(),moves,[[format(k,"x"),*v] for k,*v in expected]])
    subprocess.run(["node","tests/web_rules.mjs","--compare"],input=json.dumps(dict(states=states,games=games)),
                   cwd=ROOT,check=True,text=True,timeout=50)

if __name__=="__main__":
    run()
