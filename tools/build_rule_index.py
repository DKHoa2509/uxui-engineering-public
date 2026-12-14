"""Thin generator shell: build `rule-index.json` via the `uxui_cli.rules` barrel and write it (Story 1.2b)."""
import sys
from common import ROOT, dump, write, Invalid
from uxui_cli.kernel import VERSION, UxuiError
from uxui_cli import rules
def index(root=ROOT):return rules.index(root,version=VERSION)
if __name__=='__main__':
    try:
        data=index();write(ROOT/'rule-index.json',dump(data));print(f'Indexed {len(data["rules"])} rules')
    except (UxuiError,Invalid,ValueError,OSError) as e:print('ERROR:',e,file=sys.stderr);sys.exit(1)
