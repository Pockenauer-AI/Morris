"""Reproduce the audited release from only its pinned source inputs. Windows x64."""
from pathlib import Path
import hashlib
import io
import json
import os
import shutil
import stat
import subprocess
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/"build"
PIN="e8dcaf5253442718b813e82a05c0871a2898c049"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def command(*args,cwd=ROOT,env=None):
    return subprocess.run(args,cwd=cwd,env=env,stdout=subprocess.PIPE,timeout=60,check=True).stdout


def run():
    initial=command("git","rev-parse","HEAD").decode().strip()
    if not __debug__:
        raise ValueError("Enable assertions for release verification")
    assert shutil.disk_usage(ROOT).free>(50<<30)+(40<<20)
    expected=json.loads((ROOT/"docs/research/campaign/public-five.json").read_text("utf8"))["manifest"]
    assert expected["commit"]==PIN and expected["public"]
    source=command("git","show",PIN+":configs/site.sha256").decode("ascii").splitlines()
    reviewed={name:h for h,name in (row.split("  ",1) for row in source)}
    assert len(reviewed)==len(source)==30
    lock="configs/hosting/package-lock.json"
    members=set(reviewed)|{lock}
    assert all("\\" not in name and ":" not in name and not name.startswith("/") and
               ".." not in name.split("/") for name in members)
    archive=command("git","archive","--format=zip",PIN,"--",*sorted(members))
    stage=Path(tempfile.mkdtemp(prefix="repro-"+PIN[:8]+"-",dir=BUILD))
    assert stage.resolve().parent==BUILD
    with zipfile.ZipFile(io.BytesIO(archive)) as files:
        assert {obj.filename for obj in files.infolist() if not obj.is_dir()}==members
        for name in members:
            assert not stat.S_ISLNK(files.getinfo(name).external_attr>>16)
            data=files.read(name)
            if name in reviewed:
                assert sha(data)==reviewed[name],name
            dest=stage/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(data)
    # Isolate all Git writes. Reference the existing commit through the read-only
    # alternate object store. No worktree registrations, remote or ref changes in ROOT.
    bare=stage/"build"/"revision.git"
    bare.parent.mkdir()
    command("git","init","-q","--bare","--template=",str(bare),cwd=stage)
    objects=command("git","rev-parse","--path-format=absolute","--git-path","objects").decode().strip()
    env={k:v for k,v in os.environ.items() if not k.startswith(("GIT_","MORRIS_","NODE_","ESBUILD_"))}
    env.update(GIT_DIR=str(bare),GIT_ALTERNATE_OBJECT_DIRECTORIES=objects)
    command("git","update-ref","--no-deref","HEAD",PIN,cwd=stage,env=env)
    assert command("git","rev-parse","HEAD",cwd=stage,env=env).decode().strip()==PIN
    # Only the installed esbuild library and its local platform binary are needed.
    packages=json.loads((stage/lock).read_text("utf8"))["packages"]
    inputs={}
    for pkg,entry in (("esbuild","lib/main.js"),("@esbuild/win32-x64","esbuild.exe")):
        folder="node_modules/"+pkg
        src=BUILD/"hosting"/folder
        version=json.loads((src/"package.json").read_text("utf8"))["version"]
        assert version==packages[folder]["version"]=="0.28.2"
        for name in ("package.json",entry):
            path=src/name
            assert path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(BUILD)
            data=path.read_bytes()
            inputs[pkg+"/"+name]=sha(data)
            dest=stage/"build/hosting"/folder/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(data)
    # Only the owner's confirmed public notice fields are taken from the local file.
    owner=json.loads((BUILD/"publisher.local.json").read_text("utf-8-sig"))
    public={k:owner[k] for k in ("name","municipality","email","confirmed")}
    (stage/"build/publisher.local.json").write_text(json.dumps(public),"utf8")
    assert not (stage/"configs/paths.toml").exists() and not (stage/"tablebase").exists()
    command("node","scripts/site.mjs","--public",cwd=stage,env=env)
    site=stage/"build/site"
    observed=json.loads((site/"public.json").read_text("utf8"))
    assert observed==expected,"Production manifest mismatch"
    output=site/"builds"/expected["version"]/"public"
    observed_files={p.relative_to(output).as_posix():sha(p.read_bytes()) for p in output.rglob("*") if p.is_file()}
    assert observed_files=={k:v["sha256"] for k,v in expected["files"].items()}
    assert command("git","rev-parse","HEAD").decode().strip()==initial
    result=dict(commit=PIN,sourceCount=len(source),node=command("node","--version").decode().strip(),
                tools=inputs,lock=sha((stage/lock).read_bytes()),verified=len(observed_files),
                agent=observed["agent"],site=observed["site"],manifest=sha((site/"public.json").read_bytes()))
    (BUILD/"reproduction.json").write_text(json.dumps(result,sort_keys=True),"utf8")
    print("All",len(observed_files),"artifacts match",PIN,"from",len(source),"reviewed sources")


if __name__=="__main__":
    run()
