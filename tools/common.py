"""Shared fail-closed I/O and evidence helpers. Python 3.11+; explicit UTF-8."""
from pathlib import Path
import hashlib, json, os, platform, re, subprocess, sys
from datetime import datetime, timezone
from uxui_cli.kernel import VERSION, platform_info  # platform_info: Story 3.2; VERSION: the single version source (AD-15, Story 1.5); re-exported for tools
ROOT = Path(__file__).resolve().parents[1]
class Invalid(ValueError): pass
class Unavailable(Invalid): pass

def require(condition, message):
    if not condition: raise Invalid(message)

def read(path):
    return Path(path).read_text(encoding='utf-8')

def write(path, text):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='\n') as f: f.write(text)

def unique(pairs):
    result = {}
    for k,v in pairs:
        require(k not in result, f'Duplicate JSON key: {k}'); result[k] = v
    return result

def parse(text):
    def bad(value): raise Invalid(f'Invalid JSON number: {value}')
    return json.loads(text, object_pairs_hook=unique, parse_constant=bad)

def load(path): return parse(read(path))
def dump(obj): return json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)+'\n'
def put(path, obj): write(path, dump(obj))
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def now(): return datetime.now(timezone.utc).isoformat()

def inside(root, path, exists=True):
    root=Path(root).resolve(); raw=Path(path)
    require(not raw.is_absolute() and not (isinstance(path, str) and '\\' in path), f'Unsafe path: {path}')
    # Reject symlink components even when they resolve inside the root.
    cur=root
    for part in raw.parts:
        cur=cur/part; require(not cur.is_symlink(), f'Symlink not allowed: {path}')
    p=(root/raw).resolve(); require(p.is_relative_to(root), f'Path escapes root: {path}')
    require(not exists or p.exists(), f'Missing path: {path}'); return p

IGNORED_DIRS = ('.git','__pycache__','node_modules','.venv','.pytest_cache')

def files(root):
    root=Path(root)
    return sorted(p for p in root.rglob('*') if p.is_file() and not any(x in IGNORED_DIRS for x in p.relative_to(root).parts))

def environment():
    # The kernel's facts (Story 3.2: the OS label is read without starting `uname`/`file`).
    return platform_info()

def check_manifest(root):
    root=Path(root); manifest=load(root/'MANIFEST.json')
    require(manifest['version']==VERSION,'Manifest version mismatch')
    for p in root.rglob('*'):
        if any(x in IGNORED_DIRS for x in p.relative_to(root).parts):
            continue
        require(not p.is_symlink(),'Symlinks forbidden in package')
    actual={p.relative_to(root).as_posix():sha(p) for p in files(root) if p.name!='MANIFEST.json'}
    require(manifest['files']==actual,'Manifest file list or SHA-256 mismatch')
    return manifest

# Story 3.2 (AD-2, AD-19): tools run `uxui verify` of the installed CLI with this interpreter, never a script
# found in a Runtime and never through PATH. `-P` keeps the working directory off sys.path, and PYTHONPATH
# names the directory of the `uxui_cli` these tools import, so the child runs exactly that code.
UXUI_ENTRY = 'import sys; from uxui_cli.main import main; sys.exit(main(sys.argv[1:]))'
# Bound for one consumer verify run (alpha.1 used 90 s for the verifier subprocess).
UXUI_VERIFY_TIMEOUT_SEC = 90

def uxui_verify(root, release=False):
    """(exit code, Envelope) of `uxui verify --json --project <root>`; the Envelope holds status, issues, error."""
    import uxui_cli
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(Path(uxui_cli.__file__).resolve().parents[1])] + ([os.environ['PYTHONPATH']] if os.environ.get('PYTHONPATH') else [])))
    args = [sys.executable, '-P', '-c', UXUI_ENTRY, 'verify', '--json', '--project', str(root)] + (['--release'] if release else [])
    p = subprocess.run(args, capture_output=True, encoding='utf-8', errors='replace', timeout=UXUI_VERIFY_TIMEOUT_SEC, env=env)
    try: envelope = parse(p.stdout)
    except (Invalid, ValueError): envelope = {'status': 'FAIL', 'error': (p.stdout + p.stderr).strip()}
    return p.returncode, envelope

def generator_error(error):
    """Story 8.2: print the JSON error of a generator stopped by a `UxuiError` (status, Reason code, message,
    paths) and return the exit code its Reason code carries (e.g. `WORKFLOW_CONTRACT_INVALID` -> 2)."""
    print(dump({'status': 'ERROR', 'reasonCode': error.reason_code, 'error': str(error), 'paths': list(error.paths)}))
    return error.exit_code
