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


def check_bundle(commit):
    m=json.loads(PUBLIC.read_text())
    site=site_directory(m)
    require(m["public"] and m["commit"]==commit,"Wrong production identity")
    files={p.relative_to(site).as_posix():p for p in site.rglob("*") if p.is_file()}
    require(m["files"].keys()==files.keys(),"Unexpected public files")
    for n,p in files.items():
        require(not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest()==m["files"][n]["sha256"],n)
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
    for name in ("web_rules","metrics","search","study","practical","history","pack","bundle","readiness"):
        run("node",f"tests/{name}.mjs")
    run("node","scripts/site.mjs",*(["--public"] if public else []))
    browsers("public" if public else "preview")


def ship():
    os.environ.update(CI="true",WRANGLER_SEND_METRICS="false",WRANGLER_HIDE_BANNER="true",
                      WRANGLER_LOG_PATH=str(BUILD/"hosting/logs"),GH_PROMPT_DISABLED="1",
                      GCM_INTERACTIVE="never",GIT_TERMINAL_PROMPT="0")
    commit=check_workspace()
    version=json.loads((WRANGLER.parents[1]/"package.json").read_text())["version"]
    require(version=="4.177.0","Check deployment tool version")
    repo=json.loads(run("gh","repo","view",REPO,"--json","nameWithOwner,visibility,defaultBranchRef",output=True))
    require(repo["visibility"]=="PRIVATE" and repo["nameWithOwner"]==REPO and
            repo["defaultBranchRef"]["name"]=="main","Wrong origin or visibility")
    projects=json.loads(run("node",WRANGLER,"pages","project","list","--json",output=True))
    require(any(p["Project Name"]==PROJECT and p["Project Domains"]==PROJECT+".pages.dev"
                for p in projects),"Unexpected Pages project")
    tests(True)
    require(check_workspace()==commit,"Repository changed during QA")
    m=check_bundle(commit)
    require(git("rev-parse","origin/main")==commit or
            not subprocess.run(["git","merge-base","--is-ancestor","origin/main",commit],timeout=10).returncode,
            "Do not replace remote history")
    # Only an explicitly approved local release invokes this push and publish sequence.
    run("git","-c","credential.helper=","-c","credential.helper=!gh auth git-credential","push","origin","main")
    remote=run("gh","api","repos/"+REPO+"/commits/main","--jq",".sha",output=True)
    require(commit==remote==check_workspace(),"Only deploy the verified main commit")
    check_bundle(commit)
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
