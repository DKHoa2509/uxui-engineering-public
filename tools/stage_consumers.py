"""Stage two independent fixture repos using actual consumer install (manifest pin checked; config left as is)."""
from pathlib import Path
import argparse, shutil, sys
from common import *
from install import install
from uxui_cli.frameworkdata import build_init_lock, installed_runtime_digest, lock_file, manifest_sha256, write_lock

STAGED_ASSET_NAME='staged-consumer-fixture'  # no Release asset: the Runtime comes from a dist directory

def pin_installed_runtime(target):
    """Story 2.12 (AD-9): the Pin lives in the Lock only; write one pinning `vendor/rulebook` so verify reads it."""
    v=Path(target)/'vendor'/'rulebook'
    lock=build_init_lock(load(v/'MANIFEST.json')['version'],hosts=[],asset_name=STAGED_ASSET_NAME,asset_sha256=None,manifest_sha256=manifest_sha256(v),runtime_digest=installed_runtime_digest(v))
    write_lock(lock_file(Path(target)),lock)

def stage(dist,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);result={}
    for name in ('marketing','enterprise'):
        target=out/name;require(not target.exists(),'Staging path exists '+str(target));shutil.copytree(ROOT/'consumers'/name,target,ignore=shutil.ignore_patterns('vendor','__pycache__'))
        (target/'vendor').mkdir(exist_ok=True);installed=install(dist,target,sha(Path(dist)/'MANIFEST.json'))
        # Story 2.12 (AD-9): the config is the user's file; the Pin is never written into it (a Lock holds it).
        require(sha(installed/'MANIFEST.json')==sha(Path(dist)/'MANIFEST.json'),'Installed manifest pin mismatch')
        pin_installed_runtime(target)
        result[name]=target
    return result
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--dist',type=Path,required=True);a.add_argument('--out',type=Path,required=True);x=a.parse_args();print(stage(x.dist,x.out))
