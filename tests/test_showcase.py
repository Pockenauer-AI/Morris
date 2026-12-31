"""Offline release checks. No browser, trained model files or teacher required."""
from pathlib import Path
import json
import re
import struct
import unittest
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/"docs/assets/readme"
DATA=ROOT/"docs/research/campaign"


def receipt(name):
    return json.loads((DATA/(name+".json")).read_text("utf8"))


class Showcase(unittest.TestCase):
    def test_links(self):
        for p in (ROOT/"README.md",ASSETS/"README.md",ROOT/"docs/LOCAL_RESEARCH.md",
                  ROOT/"docs/milestones/M15_1_REPORT.md"):
            md=p.read_text("utf8")
            self.assertEqual(md.count("```")%2,0)
            for url in re.findall(r"\]\(([^)]+)\)|(?:href|src)=\"([^\"]+)\"",md):
                target=url[0] or url[1]
                if target.startswith("https://"):
                    continue
                path,_,anchor=target.partition("#")
                resolved=(p.parent/path).resolve() if path else p
                self.assertTrue(resolved.is_relative_to(ROOT) and resolved.exists(),target)
                if anchor:
                    heads=re.findall(r"^#+ (.+)$",resolved.read_text("utf8"),re.M)
                    self.assertIn(anchor,[re.sub(r"[^\w -]","",h.lower()).replace(" ","-") for h in heads])
            for img,alt in re.findall(r'<img src="([^"]*)"[^>]*alt="([^"]*)"',md):
                self.assertTrue(img and alt)

    def test_assets(self):
        files=[f for f in ASSETS.iterdir() if f.is_file()]
        self.assertLess(sum(p.stat().st_size for p in files),1_000_000)
        for p in ASSETS.glob("*.svg"):
            root=ET.parse(p).getroot()
            self.assertTrue(root.findtext("{*}title") and root.findtext("{*}desc"))
            for el in root.iter():
                self.assertNotIn(el.tag.split("}")[-1],("script","image","foreignObject"))
                self.assertFalse(any(k.startswith("on") or k.endswith("href") for k in el.attrib))
        png=(ASSETS/"social.png").read_bytes()
        self.assertEqual(struct.unpack(">II",png[16:24]),(1280,640))
        for name in ("master","mobile","research","study"):
            data=(ASSETS/(name+".jpg")).read_bytes()
            self.assertTrue(data.startswith(b"\xff\xd8") and data.endswith(b"\xff\xd9"))
            self.assertNotIn(b"Exif\x00",data)

    def test_showcase_release(self):
        release=receipt("public-showcase")
        previous=receipt("public-five")["manifest"]
        m=release["manifest"]
        self.assertEqual(m["commit"],"a42f6b0ae83baab47c78bd3e6a71ffad83a98322")
        self.assertEqual(m["model"],previous["model"])
        self.assertEqual(m["agent"],previous["agent"])
        for part in ("worker.mjs","rules.mjs"):
            self.assertEqual(m["files"][m["names"][part]],previous["files"][previous["names"][part]])
        self.assertEqual(sum(f["bytes"] for f in m["files"].values()),m["site"]["bytes"])
        self.assertEqual(set(release["browsers"]),{"chrome","firefox"})
        for run in release["browsers"].values():
            self.assertEqual(set(run["verifiedBodyBytes"]),set(m["files"])-{"_headers"})
            self.assertEqual(run["errors"],[])
            self.assertEqual([g["plies"] for g in run["games"]],[52,57,18])
            self.assertEqual(run["player"]["offlineRequests"],0)
            for key in ("boards","equalMoves","equalSearches"):
                self.assertEqual(run["player"][key],43)

    def test_figures(self):
        def figure(name):
            return " ".join(ET.parse(ASSETS/(name+".svg")).getroot().itertext())
        m=receipt("public-five")
        for size in (m["manifest"]["model"]["bytes"],m["manifest"]["agent"]["bytes"],
                     m["manifest"]["agent"]["br"],m["browsers"]["chrome"]["totals"]["agent"]["encoded"]):
            self.assertIn(f"{size:,} B",figure("size"))
        rows=receipt("native-five")["closed-6"]["solver"]["report"]
        self.assertEqual([f"{d['classes']:,}" for d in sorted((r for r in rows if "sector" in r),
                        key=lambda r:r["sector"])],
                         re.findall(r"\b\d{1,3}(?:,\d{3}){1,2}\b",figure("endgames"))[:9])
        for key,panel in receipt("e15")["final-panel"]["agents"].items():
            stats=panel["groups"]["all"]
            self.assertIn(f"{100*stats['score']:.2f}%",figure("benchmarks"))
            errors=receipt("e14")["blind-"+key+"-scores"]["metrics"]["all"]["harm"]
            self.assertIn(str(errors),figure("benchmarks").split())


if __name__=="__main__":
    unittest.main()
