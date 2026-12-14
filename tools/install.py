#!/usr/bin/env python3
"""Install an already extracted, pinned thin distribution. No execution of vendor code."""
import argparse, shutil, tempfile, sys, os
from pathlib import Path
from common import require, sha, check_manifest, inside, Invalid, put, load

def install(dist, consumer, digest):
    dist=Path(dist).resolve();consumer=Path(consumer).resolve();require(consumer.is_dir(),'Consumer root missing')
    require(sha(dist/'MANIFEST.json')==digest,'External manifest SHA-256 pin mismatch');m=check_manifest(dist);require(m['kind']=='consumer','Expected thin consumer distribution')
    parent=consumer/'vendor';require(not parent.is_symlink(),'Unsafe vendor directory');parent.mkdir(exist_ok=True)
    target=parent/'rulebook';require(not target.is_symlink(),'Unsafe install target')
    if target.exists():require(target.is_dir() and (target/'MANIFEST.json').is_file(),'Refuse overwrite non-rulebook directory');check_manifest(target)
    # Temporary stage on same filesystem; preserve prior install on validation/copy failure.
    with tempfile.TemporaryDirectory(prefix='.rulebook-stage-',dir=parent) as tmp:
        stage=Path(tmp)/'new';shutil.copytree(dist,stage,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        check_manifest(stage);backup=Path(tmp)/'old'
        if target.exists():target.rename(backup)
        try:stage.rename(target);check_manifest(target)
        except BaseException:
            if target.exists():shutil.rmtree(target)
            if backup.exists():backup.rename(target)
            raise
    return target
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--dist',required=True,type=Path);p.add_argument('--consumer',required=True,type=Path);p.add_argument('--sha256',required=True);a=p.parse_args()
    try:print('Installed',install(a.dist,a.consumer,a.sha256))
    except (Invalid,OSError,ValueError) as e:print('ERROR:',e,file=sys.stderr);sys.exit(2)
