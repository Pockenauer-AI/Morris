"""M2B Windows. Only 'transfer' participates in the pinned Standard swarm."""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile

from egwy import DATA, ROOT, external, timestamp, save

B = ROOT / "build/m2b"
DL = external(DATA / "downloads/malom")
DB = external(DATA / "tablebases/malom/standard-ultrastrong")
ART = external(DATA / "experiment_artifacts/m2b")
NAME = "Malom_Standard_Ultra-strong_1.1.0"
PAYLOAD = {"Std_DD_89adjusted.7z": 12461234879, "Readme.txt": 4335,
           "Release Notes.txt": 2015, "Malom.nfo": 11799}
INFO = "fcfd8fb86b4e8d18fe700676049f7662b0258cfd"
REV = "b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f"
SITE = "https://www.inf.u-szeged.hu/~danner/mills/dl.php?file="
PINS = {
    "std.torrent": (SITE + NAME + ".torrent", "47f63ab6b5a61a932fdcc2b61de5e471aa8ab089a7534f141e27950928d59455"),
    "secval.7z": (SITE + "secval.7z", "3aa8c588f61803ce0fcb98c65a2fd0292c0cbae3e08d9c450b41e695436a8da4"),
    "src.zip": ("https://codeload.github.com/ggevay/malom/zip/" + REV, "4a4c510bd4b36b53c67a42143ebe917d46f2a49857a1e1bac81e9ccd26e07249")
}
KEY = "5078bf84505fe2845a4af7c36907efa2d66b2eb76f149ce12faa248117405b68"


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def resources(extra=0, ram=512):
    free = shutil.disk_usage(DATA).free
    stat = (ctypes.c_ulonglong * 8)(64)
    require(ctypes.windll.kernel32.GlobalMemoryStatusEx(stat), "memory status")
    require(free >= (50 << 30) + extra, "50 GiB floor at risk")
    require(stat[2] >> 20 >= ram, "low available memory")
    return dict(time=timestamp(), free=free, available=stat[2])


def pin(name):
    path = B / name
    url, digest = PINS[name]
    if not path.exists():
        with urllib.request.urlopen(url, timeout=40) as r:
            require(r.url.startswith("https://"), "redirect")
            raw = r.read(5 << 20)
        require(hashlib.sha256(raw).hexdigest() == digest, name)
        path.write_bytes(raw)
    require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, name)
    return path


def prepare():
    B.mkdir(parents=True, exist_ok=True)
    pin("std.torrent")
    key = subprocess.check_output(["tar.exe", "-xOf", pin("secval.7z"), "secval/std - 89 adjusted.secval"])
    require(hashlib.sha256(key).hexdigest() == KEY, "wrong key")
    (B / "std.secval").write_bytes(key)
    with zipfile.ZipFile(pin("src.zip")) as z:
        for n in z.namelist():
            if n.endswith((".cpp", ".h", ".vb", ".md", ".txt", ".vcxproj")):
                z.extract(n, B)
    print("verified source, adjusted key, metainfo")


def transfer(minutes):
    sys.path.insert(0, str(B / "client"))
    import libtorrent as lt
    require(lt.version == "2.0.11.0", "client version")
    ti = lt.torrent_info(str(pin("std.torrent")))
    require(str(ti.info_hash()) == INFO and ti.name() == NAME and ti.num_pieces() == 5942
            and ti.total_size() == sum(PAYLOAD.values()) and not ti.web_seeds(), "wrong torrent")
    print(resources(sum(PAYLOAD.values()) + (1 << 30)), flush=True)
    DL.mkdir(parents=True, exist_ok=True)
    for name in PAYLOAD:
        p = DL / NAME / name
        require(external(p) == p and not p.is_symlink(), "linked payload")
    receipt = ART / ("session-" + str(time.time_ns()) + ".json")
    log = []
    ses = lt.session(dict(enable_lsd=False, enable_upnp=False, enable_natpmp=False,
                          connections_limit=40, upload_rate_limit=1024*1024,
                          mmap_file_size_cutoff=1<<20, checking_mem_usage=128,
                          dht_read_only=True, max_queued_disk_bytes=2**20,
                          alert_mask=int(lt.alert.category_t.error_notification |
                                         lt.alert.category_t.tracker_notification)))
    h = ses.add_torrent(dict(ti=ti, save_path=str(DL), storage_mode=lt.storage_mode_t.storage_mode_sparse))
    start = last = time.monotonic()
    previous = -1
    try:
        while True:
            s = h.status()
            now = time.monotonic()
            if s.is_seeding:
                h.pause()
            mem = resources(1 << 30, 0)
            low = mem["available"] < 320 << 20
            if low:
                ses.pause()
            rec = dict(**mem, state=str(s.state), pieces=s.num_pieces,
                       done=s.total_done, down=s.total_download, up=s.total_upload,
                       payload_down=s.total_payload_download, payload_up=s.total_payload_upload,
                       peers=s.num_peers, seeds=s.num_seeds, known=s.list_peers,
                       dht=ses.status().dht_nodes, errors=[type(a).__name__ for a in ses.pop_alerts()])
            if s.total_done != previous:
                previous, last = s.total_done, now
            stop = s.is_seeding or s.errc.value() or now-last > 210 or now-start > 60*minutes
            if low or stop or not log or now - checkpoint >= 15:
                checkpoint = now
                log.append(rec)
                print(rec, flush=True)
                save(receipt, log)
            require(not s.errc.value(), s.errc.message())
            if stop:
                break
            if low:
                for _ in range(36):
                    time.sleep(5)
                    if resources(1 << 30, 0)["available"] >= 640 << 20:
                        ses.resume()
                        break
                else:
                    raise RuntimeError("sustained memory pressure")
            time.sleep(1)
    finally:
        h.pause()
        ses.remove_torrent(h)
        ses.pause()
    require(s.is_seeding, "incomplete, rerun transfer to recheck and resume")


def verify():
    meta = pin("std.torrent").read_bytes()
    info = meta.split(b"4:info", 1)[1][:-1]
    require(hashlib.sha1(info).hexdigest() == INFO, "info")
    pieces = info.split(b"6:pieces118840:", 1)[1][:-1]
    require(len(pieces) == 5942*20, "piece table")
    buf = b""
    i = 0
    hashes = {}
    for name, size in PAYLOAD.items():
        path = external(DL / NAME / name)
        require(path.stat().st_size == size, name)
        sha = hashlib.sha256()
        with path.open("rb") as f:
            while chunk := f.read(2097152-len(buf)):
                sha.update(chunk)
                buf += chunk
                if len(buf) == 2097152 or (name == "Malom.nfo" and f.tell() == size):
                    require(hashlib.sha1(buf).digest() == pieces[i:i+20], f"piece {i//20}")
                    i += 20
                    buf = b""
                    if i % 5120 == 0:
                        resources()
        hashes[name] = sha.hexdigest()
    require(i == len(pieces) and not buf, "incomplete")
    save(ART / "verified.json", hashes)
    print(hashes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=["prepare", "transfer", "verify"])
    parser.add_argument("--minutes", type=int, default=30)
    args = parser.parse_args()
    if args.step == "prepare":
        prepare()
    elif args.step == "transfer":
        transfer(args.minutes)
    else:
        verify()
