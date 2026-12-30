"""Morris local build, check and release pipeline. No unattended credential creation."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/"build"
PUBLIC=BUILD/"site"/"public.json"
PROJECT="morris-ai"
URL=f"https://{PROJECT}.pages.dev/"
REPO="Pockenauer-AI/Morris"
WRANGLER=BUILD/"hosting/node_modules/wrangler/bin/wrangler.js"
ALLOW=ROOT/"configs/site.sha256"
os.chdir(ROOT)


def run(*args,timeout=60,output=False):
    result=subprocess.run(args,timeout=timeout,check=True,encoding="utf-8",errors="replace",
                          stdout=subprocess.PIPE if output else None)
    if output:
        return result.stdout.strip()


def git(*args):
    return run("git",*args,output=True)


def require(ok,why):
    if not ok:
        raise RuntimeError(why)


def inputs():
    files=sorted(p for p in (ROOT/"website").rglob("*") if p.is_file() and p.name!=".gitkeep")
    files+=[ROOT/n for n in ("docs/EGWY7_LICENSE.txt","scripts/site.mjs","scripts/bundle.mjs",
        "configs/contenders.json","configs/release-model.json","agents/three.mjs",
        "agents/practical.mjs","agents/compact.mjs","agents/guard.mjs","agents/four.mjs",
        "agents/five.mjs","agents/clock.mjs")]
    if any(p.is_symlink() for p in files):
        raise RuntimeError("Do not follow symlinks in release sources")
    return "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT).as_posix()}\n" for p in files)


def check_workspace():
    require(git("branch","--show-current")=="main","Release from main only")
    require(git("remote","get-url","--push","origin")==f"https://github.com/{REPO}.git","Unexpected origin")
    require(not git("status","--porcelain"),"Uncommitted files")
    require(inputs()==ALLOW.read_text("utf8"),"Review changes before publication")
    require(not any((ROOT/n).exists() for n in ("functions","wrangler.toml","wrangler.jsonc","wrangler.json")),
            "Only static releases are supported")
    require(sys.flags.optimize==0,"Run verification with assertions enabled")
    return git("rev-parse","HEAD")


def site_directory(m):
    require(re.fullmatch("[0-9a-f]{20}",m["version"]),"Invalid output directory")
    site=BUILD/"site"/"builds"/m["version"]/"public"
    require(site.resolve()==site,"Unexpected output redirection")
    return site


def check_bundle(commit,expected=None):
    m=json.loads(PUBLIC.read_text())
    site=site_directory(m)
    require(m["public"] is True and m["commit"]==commit,"Wrong production identity")
    require(expected is None or expected==m,"Manifest changed after review")
    approved=json.loads((ROOT/"configs/release-model.json").read_text("utf8"))
    require(approved["approved"] is True and
            m["model"]=={k:approved[k] for k in ("candidate","bytes","sha256")},"Wrong approved model")
    # This independent list also catches an unexpected entry added to both
    # the output directory and its machine-generated manifest.
    fixed={"index.html","_headers","mark.svg","egwy7.txt",
           "fonts/dm-sans.woff2","fonts/fraunces.woff2","fonts/dm-sans-OFL.txt","fonts/fraunces-OFL.txt"}
    modules=("rules.mjs","worker.mjs","app.mjs","style.css")
    names=m["names"]
    require(set(names)==set(modules),"Wrong client modules")
    packed=json.dumps({n:names[n] for n in modules},separators=(",",":")).encode()
    require(hashlib.sha256(packed).hexdigest()[:20]==m["version"],"Wrong content version")
    for name in modules:
        stem,ext=name.split(".")
        require(re.fullmatch(stem+r"-[a-f0-9]{16}\."+ext,names[name]),"Wrong asset name")
    entries={}
    for p in site.rglob("*"):
        require(not p.is_symlink() and p.resolve()==p,"Output must be local and unlinked")
        n=p.relative_to(site).as_posix()
        if p.is_dir():
            require(n=="fonts","Unexpected output directory")
        else:
            require(p.is_file(),"Unexpected output entry")
            entries[n]=p
    require(m["files"].keys()==entries.keys()==fixed|set(names.values()),"Unexpected public files")
    for n,p in entries.items():
        info=m["files"][n]
        require(0<p.stat().st_size==info["bytes"]<1024*1024,"Wrong asset size")
        digest=hashlib.sha256(p.read_bytes()).hexdigest()
        require(digest==info["sha256"],"Wrong asset digest")
        if n not in fixed:
            require(n.split("-")[1][:16]==digest[:16],"Wrong asset fingerprint")
    for key in ("bytes","gzip","br"):
        require(sum(x[key] for x in m["files"].values())==m["site"][key],"Wrong site size")
        require(sum(m["files"][names[n]][key] for n in modules[:2])==m["agent"][key],"Wrong player size")
    return m


def browsers(where):
    results={}
    for engine in ("chrome","firefox"):
        if engine=="firefox" and not (BUILD/"browsers/firefox-1589/firefox/firefox.exe").is_file():
            print("Isolated Firefox unavailable, skipping",flush=True)
            continue
        run("node","tests/browser.mjs",where,*(["--firefox"] if engine=="firefox" else []),timeout=235)
        name=("firefox-" if engine=="firefox" else "")+("live" if where==URL else where)
        results[engine]=json.loads((BUILD/(name+"-browser.json")).read_text())
    return results


def tests(public):
    run(sys.executable,"-B","tests/test_release.py")
    for name in ("web_rules","metrics","search","study","practical","history","pack","bundle","readiness"):
        run("node",f"tests/{name}.mjs")
    run("node","scripts/site.mjs",*(["--public"] if public else []))
    reviewed=check_bundle(git("rev-parse","HEAD")) if public else None
    browsers("public" if public else "preview")
    return reviewed


def check_repo(repo):
    require(repo["id"]==1518520796 and repo["full_name"]==REPO and
            repo["visibility"]=="public" and repo["default_branch"]=="main",
            "Wrong origin or visibility")


def ship():
    os.environ.update(CI="true",WRANGLER_SEND_METRICS="false",WRANGLER_HIDE_BANNER="true",
                      WRANGLER_LOG_PATH=str(BUILD/"hosting/logs"),GH_PROMPT_DISABLED="1",
                      GCM_INTERACTIVE="never",GIT_TERMINAL_PROMPT="0")
    commit=check_workspace()
    version=json.loads((WRANGLER.parents[1]/"package.json").read_text())["version"]
    require(version=="4.177.0","Check deployment tool version")
    check_repo(json.loads(run("gh","api","repos/"+REPO,output=True)))
    projects=json.loads(run("node",WRANGLER,"pages","project","list","--json",output=True))
    require(any(p["Project Name"]==PROJECT and p["Project Domains"]==PROJECT+".pages.dev"
                for p in projects),"Unexpected Pages project")
    reviewed=tests(True)
    require(check_workspace()==commit,"Repository changed during QA")
    m=check_bundle(commit,reviewed)
    require(git("rev-parse","origin/main")==commit or
            not subprocess.run(["git","merge-base","--is-ancestor","origin/main",commit],timeout=10).returncode,
            "Do not replace remote history")
    # Only an explicitly approved local release invokes this push and publish sequence.
    run("git","-c","credential.helper=","-c","credential.helper=!gh auth git-credential","push","origin","main")
    remote=run("gh","api","repos/"+REPO+"/commits/main","--jq",".sha",output=True)
    require(commit==remote==check_workspace(),"Only deploy the verified main commit")
    check_bundle(commit,m)
    run("node",WRANGLER,"pages","deploy",str(site_directory(m)),"--project-name",PROJECT,
        "--branch","main","--commit-hash",commit,"--commit-message","Morris "+commit[:12],timeout=180)
    verify(commit,version)


def verify(commit,version):
    m=check_bundle(commit)
    os.environ.update(CI="true",WRANGLER_SEND_METRICS="false",WRANGLER_HIDE_BANNER="true",
                      WRANGLER_LOG_PATH=str(BUILD/"hosting/logs"))
    for i in range(6):
        deployments=json.loads(run("node",WRANGLER,"pages","deployment","list","--project-name",PROJECT,
                                   "--environment","production","--json",output=True,timeout=25))
        if deployments:
            dep=deployments[0]
            if (dep["Branch"]=="main" and dep["Environment"]=="Production" and
                len(dep["Source"])>=7 and commit.startswith(dep["Source"])):
                break
        time.sleep(4)
    else:
        raise RuntimeError("Confirm production propagation before reporting success")
    run("node","tests/readiness.mjs","--live",timeout=88)
    receipt={"manifest":m,"browsers":browsers(URL),
             "deployment":dep["Deployment"],
             "project":PROJECT,"url":URL,"wrangler":version}
    (BUILD/f"deployed-{commit[:12]}.json").write_text(json.dumps(receipt,indent=2),"utf8")
    print("Verified",URL,commit,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    group=p.add_mutually_exclusive_group()
    group.add_argument("--ship",action="store_true",help="Publish reviewed main after local CI")
    group.add_argument("--verify",action="store_true",help="Verify the already built and deployed revision without uploading")
    group.add_argument("--inventory",action="store_true",help="Print source fingerprints for review only")
    a=p.parse_args()
    if a.inventory:
        print(inputs(),end="")
    elif a.ship:
        ship()
    elif a.verify:
        verify(json.loads(PUBLIC.read_text())["commit"],
               json.loads((WRANGLER.parents[1]/"package.json").read_text())["version"])
    else:
        tests(False)
