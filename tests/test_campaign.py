"""Reconcile published M3–M15 totals from repository receipts alone.

No account, network, teacher, native toolchain, browser or private play logs.
This test checks internal consistency. Reproducing the experiments is separate.
"""
import base64
import collections
import hashlib
import json
import math
from pathlib import Path
import re
import unittest

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"docs/research/campaign"


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def evidence(name):
    return load(DATA/(name+".json"))


def digest(b):
    return hashlib.sha256(b).hexdigest()


class Campaign(unittest.TestCase):
    def test_selected_model(self):
        choice=evidence("e15")["conclusion"]
        approved=load(ROOT/"configs/release-model.json")
        fixed=load(ROOT/"configs/contenders.json")
        self.assertIs(approved["approved"],True)
        self.assertEqual(choice["selected"],approved["candidate"])
        self.assertEqual(approved["evidence"],choice["games"])
        self.assertEqual(approved["notice"],digest((ROOT/"docs/EGWY7_LICENSE.txt").read_bytes()))
        src=(ROOT/"website/parameters.mjs").read_text("utf8")
        raw=base64.b64decode(re.fullmatch(r"export const weights='([\w+/=]+)';\n",src)[1],validate=True)
        self.assertEqual(len(raw),approved["bytes"])
        self.assertEqual(approved["parameters"],(44+1)*12+(12+1)*3)
        self.assertEqual(digest(raw),approved["sha256"])
        self.assertEqual(digest(raw),fixed["hashes"]["g12"])
        fit=evidence("retrain")["retrained"]
        self.assertTrue(fit["curveMatched"])
        self.assertEqual(digest(raw),fit["sha256"]["8"])

    def test_selection_and_separation(self):
        original=evidence("e14")
        apart=evidence("separation")["apart-results"]
        games=evidence("e15")
        candidates=games["final-panel"]["agents"]
        self.assertEqual(sum(apart["wdl"].values()),1200)
        best=max(p["groups"]["all"]["score"] for p in candidates.values())
        eligible={}
        for name,p in candidates.items():
            first=original["blind-"+name+"-scores"]["metrics"]
            second=apart["results"][name]["all"]
            self.assertEqual(first["all"]["n"],3600)
            for groups in (("Fly","Place","Slide"),("witness","setup"),("win","draw","loss"),("white","black")):
                for key in ("harm","progress","n"):
                    self.assertEqual(first["all"][key],sum(first[g][key] for g in groups))
            self.assertEqual(second["n"],1200)
            for row in (first["all"],second):
                self.assertEqual(row["harm"],sum(row[k] for k in ("winDraw","winLoss","drawLoss")))
                self.assertLessEqual(row["progress"],row["n"]-row["harm"])
            if best-p["groups"]["all"]["score"]<=.02:
                eligible[name]=(first["all"]["harm"],first["all"]["winLoss"])
        self.assertEqual(set(eligible),set(games["conclusion"]["shortlist"]))
        self.assertEqual(min(eligible,key=eligible.get),games["conclusion"]["selected"])

    def check_panel(self,p,original=None):
        g=p["groups"]
        for field in ("won","drawn","lost","harm","moves","games","acquiredWin","wonFromWin","drawTurns","lostDraw"):
            self.assertEqual(g["all"][field],g["white"][field]+g["black"][field])
        q=g["all"]
        self.assertEqual(q["censored"],0)
        self.assertEqual(q["games"],q["won"]+q["drawn"]+q["lost"])
        if original is None:
            spec=p["spec"]
        else:
            spec=original["spec"]
            self.assertEqual(original["sha256"],p["source"])
            self.assertEqual(q["games"],2*(p["retainedPairs"]+len(p["changes"])))
            for key in ("won","drawn","lost"):
                self.assertEqual(q[key],original["groups"]["all"][key])
        self.assertEqual(q["games"],2*spec["count"]*len(spec["opponents"]))
        self.assertEqual(q["score"],(q["won"]+.5*q["drawn"])/q["games"])
        self.assertEqual(q["harm"],q["conceded"]+q["lostDraw"])
        self.assertEqual(q["harm"],q["placingHarm"]+q["movingHarm"])
        self.assertAlmostEqual(q["score"],p["scoreCI"][0])
        return q

    def test_paired_results(self):
        before=evidence("e15")["final-panel"]["agents"]
        self.assertEqual(sum(self.check_panel(p)["games"] for p in before.values()),768)
        fixed=evidence("qualification-five")["recheck-five"]
        main=self.check_panel(fixed["g12"],before["g12-trap"])
        self.assertEqual([main[k] for k in ("won","drawn","lost","harm","moves")],[171,20,1,66,3995])
        total=collections.Counter()
        prior=evidence("confirm")["confirm-summary"]["opponents"]
        for k in ("classic-reduce","linear-trap","a12-trap"):
            q=self.check_panel(fixed[k],prior[k])
            total.update(q)
        self.assertEqual([total[k] for k in ("won","drawn","lost","harm","moves")],[61,114,17,86,5817])
        self.assertAlmostEqual((total["won"]+.5*total["drawn"])/total["games"],fixed["pooled"][0])
        comparison=evidence("preference")["preference"]
        p={k:self.check_panel(row) for k,row in comparison["panels"].items()}
        self.assertAlmostEqual(p["on"]["score"]-p["off"]["score"],comparison["difference"][0])
        self.assertEqual(sum(r["games"] for r in p.values()),192)

    def test_certificates(self):
        native=evidence("native-five")["closed-6"]
        stream=evidence("emitted")["emitted-6"]
        def sectors(job):
            return {r["sector"]:r for r in native[job]["report"] if "sector" in r}
        solved=sectors("solver")
        checked=sectors("checker")
        self.assertEqual(set(solved),{str(a)+str(b) for a in range(3,6) for b in range(3,6)})
        self.assertEqual(set(solved),set(checked))
        for key,row in solved.items():
            a,b=map(int,key)
            n=row["classes"]
            self.assertEqual(n,row["win"]+row["draw"]+row["loss"])
            self.assertEqual(n,checked[key]["classes"])
            self.assertEqual(row["turns"],checked[key]["turns"])
            self.assertEqual(checked[key]["literal"],2*math.comb(24,a)*math.comb(24-a,b))
            self.assertEqual(checked[key]["checks"],n*32)
            for file in native["files"][key].values():
                self.assertEqual(file["bytes"],n)
        for field,out in (("classes","roots"),("turns","edges"),("blocked","terminals")):
            self.assertEqual(sum(r[field] for r in solved.values()),stream[out])
        self.assertEqual(stream["total"],9*stream["roots"]+3*stream["edges"])
        for name,count in (("rank",206246),("outcome",157124),("pick",433516),("reduced",170469)):
            self.assertEqual(sum(group[name]["br9"] for group in native["files"].values()),count)
        phases=evidence("browser-five")["reset-bound"]["results"]
        self.assertEqual(set(phases),set(solved)-{"33"})
        self.assertEqual(max(x["maxBeforeReset"] for x in phases.values()),43)
        self.assertEqual(max(r["longWin"] for r in solved.values()),57)

    def test_public_measurements(self):
        live=evidence("public-five")
        m=live["manifest"]
        rebuilt=evidence("reproduction")
        stream=evidence("emitted")["emitted-6"]
        self.assertEqual(m["commit"],stream["commit"])
        self.assertEqual(m["commit"],rebuilt["commit"])
        self.assertEqual(rebuilt["verified"],len(m["files"]))
        names=m["names"]
        for mod in ("worker","rules"):
            self.assertEqual(stream[mod],m["files"][names[mod+".mjs"]]["sha256"])
        for field in ("bytes","gzip","br"):
            self.assertEqual(m["site"][field],sum(x[field] for x in m["files"].values()))
            self.assertEqual(m["agent"][field],sum(m["files"][names[n]][field] for n in ("worker.mjs","rules.mjs")))
        repeat=evidence("recheck-public")
        for field in ("version","commit"):
            self.assertEqual(m[field],repeat[field])
        for key in ("chrome","firefox"):
            follow=repeat["browsers"][key]
            self.assertEqual(follow["games"],live["browsers"][key]["games"])
            self.assertEqual(follow["errors"],[])
            self.assertTrue(follow["germanLocaleAndReload"])
            self.assertEqual(follow["player"]["offlineRequests"],0)
            self.assertEqual(follow["player"]["equalSearches"],43)
            bodies=follow["responseBodies"]
            self.assertEqual(set(bodies),set(m["files"])-{"_headers"})
            self.assertEqual(sum(v[0] for v in bodies.values()),follow["totals"]["all"]["encoded"])
            self.assertEqual(sum(bodies[names[k]][0] for k in ("worker.mjs","rules.mjs")),11963)
        for key in ("chrome","firefox"):
            browser=live["browsers"][key]
            self.assertFalse(browser["errors"])
            self.assertTrue(browser["germanLocaleAndReload"])
            self.assertEqual(browser["totals"]["all"]["raw"],m["site"]["bytes"]-m["files"]["_headers"]["bytes"])
            self.assertEqual(browser["totals"]["agent"]["raw"],m["agent"]["bytes"])
            self.assertEqual([g["plies"] for g in browser["games"]],[52,57,18])
            player=browser["player"]
            self.assertEqual([player[k] for k in ("boards","equalMoves","equalSearches")],[43,43,43])
            self.assertEqual(player["offlineRequests"],0)

    def test_resource_ledger(self):
        ledger=evidence("resources")
        self.assertEqual(round(sum(ledger["cpuSeconds"].values()),3),ledger["selectedSeconds"])
        self.assertEqual(sum(x["bytes"] for x in ledger["projectScratch"].values()),ledger["projectScratchBytes"])
        self.assertGreater(ledger["sampledFreeMinimum"],50<<30)
        self.assertLessEqual(ledger["sampledFreeMinimum"],ledger["free"])
        self.assertEqual(ledger["maxProcess"][0],evidence("native-five")["closed-6"]["solver"]["peakBytes"])


if __name__=="__main__":
    unittest.main()
