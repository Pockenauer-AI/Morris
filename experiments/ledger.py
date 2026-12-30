"""Selected disjoint CPU counters and storage census. Never scans teacher trees."""
from common import OUT,ROOT,save
from compare import read
import psutil
import shutil
import datetime
import argparse
import json


def node_peak(name,row):
    # access.mjs reports the same process.resourceUsage().maxRSS under rssKiB.
    field="rssKiB" if name=="access-tiers" else "peakRssKiB"
    if not isinstance(row.get(field),int) or row[field]<=0:
        raise ValueError(f"{name} missing positive Node peak {field}")
    return row[field]*1024


def total_files(root):
    counts=[0,0]
    def visit(p):
        if p.is_symlink() or p.is_junction():
            raise ValueError("Unexpected link under scratch subdirectory")
        if p.is_dir():
            for child in p.iterdir():
                visit(child)
        else:
            counts[0]+=1
            counts[1]+=p.stat().st_size
    visit(root)
    return dict(count=counts[0],bytes=counts[1])


def project_totals():
    b=ROOT/"build"
    scratch={}
    for name in ("browsers","site","hosting","weblab","preview","public"):
        if (b/name).exists():
            scratch[name]=total_files(b/name)
    copies=[total_files(p) for p in b.glob("repro-e8dcaf52-*")]
    scratch["reproduction"]={k:sum(item[k] for item in copies) for k in ("bytes","count")}
    return dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),items=scratch)


def main():
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--project-only",action="store_true",help="Save project-only totals under the build identity")
    mode.add_argument("--with-project",action="store_true",help="Join saved project totals to the external census")
    args=parser.parse_args()
    partial=ROOT/"build"/"ledger-local.json"
    if args.project_only:
        save(partial,project_totals())
        return
    local=json.loads(partial.read_text("utf8")) if args.with_project else project_totals()
    scratch=local["items"]
    assert all(isinstance(s["bytes"],int) and s["bytes"]>=0 and s["count"]>=0 for s in scratch.values())
    timings={}
    ram=[]
    disk=[]
    observed=[]
    names=set()
    def add(key,cpu,rss=0):
        assert key not in timings and cpu>=0
        timings[key]=round(cpu,4)
        ram.append((rss,key))

    def watched(k):
        assert k not in names
        names.add(k)
        r=read(k)
        w=r["run"]
        disk.append(w["minimum_sampled"]["free"])
        observed.append(w["minimum_sampled"]["available"])
        add("python-"+k,w["cpu"],w["peak_bytes"])
        return r

    def matches(name,groups):
        items=[t for v in groups.values() for t in v["timing"]]
        add("node-"+name,sum(t["cpuSeconds"] for t in items),max(node_peak(name,t) for t in items))

    for k in ("f1","policy-labels","dev-labels","final-labels","active","value","distribution","policy",
              "pressure-dev","refine","practice","retrained","neighbors","apart-selection","access-tiers",
              "preference-openings-summary"):
        watched(k)
    for k in ("screen-panel","duel-panel","league-panel","final-panel"):
        matches(k,watched(k)["agents"])
    matches("confirmation",watched("confirm-summary")["opponents"])
    matches("bridge",watched("bridge")["stats"])
    matches("preference",watched("preference")["panels"])
    for k,r in watched("apart-results")["timing"].items():
        add("node-apart-"+k,r["cpuSeconds"],node_peak(k,r))
    for k in ("a12-trap","g12-trap","linear-trap","classic-reduce"):
        r=read("blind-"+k+"-scores")
        add("node-blind-"+k,r["cpu"],node_peak(k,r))
    for k in ("fortress","fortress-five","challenges"):
        r=watched(k)
        add("node-"+k,r["playerCpu"],node_peak(k,r))
    for k in ("prefix-1","prefix-2"):
        r=watched(k)["nodes"]
        add("node-"+k,r["cpuSeconds"],node_peak(k,r))
    for i in (1,2,3,4,6):
        r=watched(f"closed-{i}")
        for task in ("solver","checker"):
            add(f"native-{i}-{task}",r[task]["observedCpu"],r[task]["peakBytes"])
    for i in range(2,7):
        watched(f"opening-{i}")
        watched(f"verified-{i}")
    for k in ("practice-play","coverage-five","edge-five","retained-five","reset-bound","access-tiers",
              *(f"five-{n}" for n in (35,53,45,54,55)),*(f"opening-js-{n}" for n in range(2,7))):
        r=read(k)
        add("node-"+k,r["cpuSeconds"],node_peak(k,r))
    for i in (1,6):
        r=watched(f"emitted-{i}")
        add(f"native-stream-{i}",r["sampledCpu"][0],r["peakBytes"][0])
        add(f"node-stream-{i}",r["cpuSeconds"],node_peak("stream",r))
    ext=total_files(OUT)
    available=psutil.virtual_memory().available
    free=shutil.disk_usage(ROOT).free
    assert min(free,min(disk))>50<<30
    now=datetime.datetime.now(datetime.timezone.utc).isoformat()
    budget=dict(utc=now,cpuSeconds=timings,selectedSeconds=round(sum(timings.values()),3),
        maxProcess=max(ram),sampledFreeMinimum=min(free,min(disk)),sampledAvailableMinimum=min(available,min(observed)),
        free=free,available=available,totalPhysical=psutil.virtual_memory().total,
        campaign=ext,projectUTC=local["utc"],projectScratch=scratch,projectScratchBytes=sum(d["bytes"] for d in scratch.values()))
    save(ROOT/"docs/research/campaign/resources.json",budget)
    print({k:v for k,v in budget.items() if k not in ("cpuSeconds","projectScratch")})


if __name__=="__main__":
    main()
