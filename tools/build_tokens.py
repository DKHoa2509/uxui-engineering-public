#!/usr/bin/env python3
"""Thin generator shell: build token outputs via the `uxui_cli.tokens` barrel and write them (Story 1.2b).

The names other tools import (`ROOT`, `TD`, `get_base`, `catalog`, `css_name`, `resolve`, `css_val`)
stay available; the no-argument forms read this tree's `tokens/` directory.
"""
import sys
from common import ROOT, Invalid, write
from uxui_cli.kernel import VERSION, UxuiError
from uxui_cli.tokens import css_name, css_val, resolve
from uxui_cli import tokens
TD=ROOT/'tokens'
# Story 6.8 (AD-15): sample outputs of `uxui tokens export`, rebuilt here and compared with git by the drift check.
EXPORT_SAMPLES_DIR='consumers/token-exports'
GENERATOR='tools/build_tokens.py'
def export_samples(td=TD): return tokens.sample_exports(td,EXPORT_SAMPLES_DIR,GENERATOR)
def get_base(td=TD):return tokens.get_base(td)
def catalog(td=TD):return tokens.catalog(td)
def overlays(base,td=TD):return tokens.overlays(td,base)
def build_outputs(td=TD):return tokens.build_outputs(td,version=VERSION)
def main():
    for name,content in build_outputs().items():write(TD/name,content)
    for rel,content in export_samples().items():write(ROOT/rel,content)
    print('Built base, scoped CSS, runtime CSS, resolved bundle and token export samples')
if __name__=='__main__':
    try:main()
    except (UxuiError,Invalid,ValueError,KeyError,OSError) as e:print('ERROR:',e,file=sys.stderr);sys.exit(1)
