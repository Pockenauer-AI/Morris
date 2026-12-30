"""Pin, acquire and verify the external egwy7 teacher. Standard library only."""
import argparse
import concurrent.futures
import datetime
import hashlib
import http.client
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import time
import tomllib
import urllib.request as web
import urllib.error
import zipfile

ROOT = Path(__file__).resolve().parents[1]
REV = "a08e2ecd05590ffaf6c045efcac3c5b06b914e10"
CODE = "686fb579e9c190c313750b965b65f486e3c94047"
ZIP_SHA = "83c3e9d7a5e422d266bb381870f4945e9fe4dba2a2a3bafdd5ed9cafa0b93f6c"
SLUG = "egwy7/nine-mens-morris-tables"
HF = "https://huggingface.co/datasets/" + SLUG
TREE = "https://huggingface.co/api/datasets/" + SLUG + "/tree/" + REV + "?recursive=true&limit=1000"
BASE = HF + "/resolve/" + REV + "/"
ZIP = "https://codeload.github.com/egwy7/nine-mens-morris-solved/zip/" + CODE
PIN = ROOT / "configs/egwy7.json"
BIN = ROOT / "build/Release"
GIB = 1 << 30


def data_root():
    override = os.getenv("MORRIS_DATA")
    if override and not Path(override).is_absolute():
        raise ValueError("MORRIS_DATA must be absolute")
    config = tomllib.loads((ROOT / "configs/paths.toml").read_text(encoding="utf-8"))
    return Path(override or ROOT / config["data_root"]).resolve()


def external(path):
    resolved = path.resolve()
    if resolved.is_relative_to(ROOT) or not resolved.is_relative_to(DATA):
        raise ValueError(f"unsafe data path {path}")
    return resolved


DATA = data_root()
DB = external(DATA / "tablebases/egwy7" / REV)
ART = external(DATA / "experiment_artifacts/m2a")


def timestamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes((json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n").encode())
    tmp.replace(path)


def sectors():
    for s in range(19):
        h, k = (s + 1) // 2, s // 2
        for a in range(max(0, 3 - h), 10 - h):
            for b in range(max(0, 3 - k), 10 - k):
                yield (f"placing_{h}_{k}_" if s else "moving_") + f"{a}_{b}.mtb"


A = {"moving_3_3", "placing_9_9_0_0", "placing_9_8_0_1", "placing_8_8_1_1"}
B = A | {"moving_3_4", "moving_4_3", "moving_4_4", "moving_3_9", "moving_9_3",
         "moving_8_3", "moving_3_8", "moving_7_3", "moving_9_9", "moving_8_9",
         "placing_1_0_2_3", "placing_1_0_3_3", "placing_1_0_3_4", "placing_1_0_4_3",
         "placing_1_1_2_3", "placing_1_1_3_3", "placing_8_7_1_2", "placing_7_7_2_2",
         "placing_7_6_1_3", "placing_7_6_2_3", "placing_7_7_2_0", "placing_7_6_0_3"}


def selected(stage):
    return sorted(x + ".mtb" for x in (A if stage == "A" else B)) if stage != "C" else sorted(sectors())


class TLSRedirect(web.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith("https://"):
            raise ValueError("insecure redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, offset=0):
    headers = {"User-Agent": "Morris-local-research/2", "Accept-Encoding": "identity"}
    if offset:
        headers["Range"] = f"bytes={offset}-"
    return web.build_opener(TLSRedirect).open(web.Request(url, headers=headers), timeout=75)


def blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def pin():
    with fetch(TREE) as f:
        tree = json.loads(f.read(2 << 20))
    info = {entry["path"]: entry for entry in tree}
    if set(info) != set(sectors()) | {"README.md", ".gitattributes"} or len(tree) != 548:
        raise ValueError("unexpected upstream layout")
    with fetch(BASE + "README.md") as f:
        card = f.read(65536)
    if (blob(card) != info["README.md"]["oid"] or b"license: mit" not in card or
            b"github.com/egwy7/nine-mens-morris-solved" not in card):
        raise ValueError("card or official source link mismatch")
    save(PIN, dict(dataset=HF, revision=REV, tree=TREE, retrieved=timestamp(), dataset_license="MIT (card)",
                   card_sha256=hashlib.sha256(card).hexdigest(), code=CODE, source=ZIP,
                   source_sha256=ZIP_SHA, code_license="MIT, Copyright (c) 2026 Ege", entries=tree))
    print("pinned", REV, len(inventory()), "sectors")


def source():
    cache = Path(os.environ.get("TEMP", ROOT / "build")) / "morris-m0-public/egwy.zip"
    if not cache.is_file() or hashlib.sha256(cache.read_bytes()).hexdigest() != ZIP_SHA:
        cache = ROOT / "build/egwy-source.zip"
        cache.parent.mkdir(exist_ok=True)
        with fetch(ZIP) as f:
            data = f.read(2 << 20)
        if hashlib.sha256(data).hexdigest() != ZIP_SHA:
            raise ValueError("unexpected source archive")
        cache.write_bytes(data)
    with zipfile.ZipFile(cache) as z:
        if z.comment.decode() != CODE:
            raise ValueError("wrong upstream revision")
        paths = ["LICENSE", "README.md", "pack/packed.cpp", "pack/include/morris/packed.hpp"]
        paths += ["core/include/morris/" + n + ".hpp" for n in
                  ("board", "index", "placing", "position", "symmetry", "value")]
        for rel in paths:
            out = ROOT / "build/egwy" / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(z.read("nine-mens-morris-solved-" + CODE + "/" + rel))
    print("pinned upstream reference in build/egwy", CODE)


def inventory():
    manifest = json.loads(PIN.read_bytes())
    rows = {r["path"]: r for r in manifest["entries"] if r["path"].endswith(".mtb")}
    if (manifest["revision"] != REV or set(rows) != set(sectors()) or len(rows) != 546 or
            any(r["size"] < 48 for r in rows.values()) or sum(r["size"] for r in rows.values()) > 10 * GIB):
        raise ValueError("invalid inventory or over budget")
    return rows


def check(path, record):
    size = record["size"]
    if path.stat().st_size != size:
        raise ValueError("size mismatch")
    sha = hashlib.sha256()
    git = hashlib.sha1(f"blob {size}\0".encode())
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            sha.update(chunk)
            git.update(chunk)
        f.seek(0)
        magic, width, n, blocks, escapes = struct.unpack("<4sIQQQ", f.read(32))
    lfs = record.get("lfs")
    if lfs:
        if lfs["oid"] != sha.hexdigest() or size != lfs["size"]:
            raise ValueError("LFS mismatch")
    elif git.hexdigest() != record["oid"]:
        raise ValueError("Git blob mismatch")
    if (magic, width, blocks) != (b"MTB1", 65536, (n + 65535) // 65536) or not n or escapes > n:
        raise ValueError("bad MTB1 header")
    return dict(bytes=size, sha256=sha.hexdigest(), checked=timestamp(), slots=n, blocks=blocks,
                overflow=escapes, integrity="lfs-sha256" if lfs else "git-blob")


def acquire(record, verify_only=False):
    name = record["path"]
    final = external(DB / name)
    part = external(DB / (name + ".part"))
    meta = external(DB / "manifest" / (name + ".json"))
    if final.exists():
        result = check(final, record)
        if meta.is_file():
            result["retrieved"] = json.loads(meta.read_bytes()).get("retrieved")
    else:
        if verify_only:
            raise FileNotFoundError(name)
        for attempt in range(5):
            try:
                offset = part.stat().st_size if part.exists() else 0
                remaining = record["size"] - offset
                if remaining < 0:
                    raise ValueError("oversized partial")
                if shutil.disk_usage(DB).free < 50 * GIB + max(remaining, 0) + GIB:
                    raise RuntimeError("free space reserve")
                if remaining:
                    with fetch(BASE + name, offset) as resp:
                        if resp.status == 200:
                            offset = 0
                        elif resp.status != 206 or not resp.headers.get("Content-Range", "").startswith(f"bytes {offset}-"):
                            raise ValueError("bad range")
                        with part.open("ab" if offset else "wb") as out:
                            while chunk := resp.read(1 << 19):
                                if out.tell() + len(chunk) > record["size"]:
                                    raise ValueError("oversized response")
                                out.write(chunk)
                    if part.stat().st_size < record["size"]:
                        raise OSError("short transfer")
                result = check(part, record)
                result["retrieved"] = timestamp()
                part.replace(final)
                break
            except (OSError, http.client.HTTPException) as err:
                print(name, "retry", attempt + 1, type(err).__name__, getattr(err, "code", ""), flush=True)
                if attempt == 4:
                    raise
                time.sleep(2**attempt)
    save(meta, result)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["source", "pin", "fetch", "validate", "status", "qualify", "path"])
    parser.add_argument("stage", nargs="?", choices="ABC", default="A")
    parser.add_argument("--only", nargs="+", help="sector names within this stage")
    parser.add_argument("--jobs", type=int, choices=range(1, 5), default=3)
    args = parser.parse_args()
    if args.command == "path":
        print(DB)
        return
    if args.command == "source":
        return source()
    if args.command == "pin":
        return pin()
    rows = inventory()
    files = selected(args.stage)
    if args.only:
        subset = sorted(set(n.removesuffix(".mtb") + ".mtb" for n in args.only))
        if not set(subset) <= set(files) or args.command == "qualify":
            raise ValueError("invalid subset")
        files = subset
    if args.command == "status":
        present = [f for f in files if (DB / f).is_file()]
        print(json.dumps(dict(path=str(DB), present=present, missing=sorted(set(files)-set(present)),
                              bytes=sum((DB / f).stat().st_size for f in present),
                              partial=sum(p.stat().st_size for p in DB.glob("*.part")))))
        return
    DB.mkdir(parents=True, exist_ok=True)
    if args.command == "fetch" and args.stage != "A":
        previous = "A" if args.stage == "B" else "B"
        gate = json.loads((DB / f"passed-{previous}.json").read_bytes())
        if gate["revision"] != REV or gate["stage"] != previous:
            raise RuntimeError("prior qualification required")
        for f in selected(previous):
            check(DB / f, rows[f])
    if args.command=="fetch":
        need=sum(rows[f]["size"] for f in files if not (DB/f).is_file())
        if shutil.disk_usage(DB).free < 51 * GIB + need:
            raise RuntimeError("insufficient free disk including scratch and 50 GiB floor")
    print("planned", len(files), sum(rows[f]["size"] for f in files), "bytes", flush=True)
    errors, results = [], {}
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        tasks = {pool.submit(acquire, rows[f], args.command != "fetch"): f for f in files}
        for task in concurrent.futures.as_completed(tasks):
            name = tasks[task]
            try:
                results[name] = task.result()
                if len(files) <= 35 or len(results) % 10 == 0:
                    print(len(results), name, sum(r["bytes"] for r in results.values()), flush=True)
            except Exception as e:
                errors.append(name)
                print("FAILED", name, type(e).__name__, getattr(e, "code", ""), flush=True)
    if errors:
        raise SystemExit(f"{len(errors)} missing/failed, first {errors[:5]}")
    if args.command == "qualify":
        subprocess.run([sys.executable, "-B", ROOT / "tests/teacher.py", "stage", args.stage], check=True)
        save(DB / f"passed-{args.stage}.json", dict(revision=REV, stage=args.stage,
                                                     completed=timestamp(), files=results))
    print("verified", len(results), "sectors", sum(r["bytes"] for r in results.values()), "bytes")


if __name__ == "__main__":
    main()
