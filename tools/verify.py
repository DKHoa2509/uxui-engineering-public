#!/usr/bin/env python3
"""Package verification; NOT RUN and UNSUPPORTED never become PASS. Consumer repos: `uxui verify` (consumer mode removed)."""
import argparse, sys
from pathlib import Path
from common import *
from uxui_cli.release import verify_package, package_report, printable, check_svg as svg, md_parts, check_link
from uxui_cli.tokens import ratio  # ratio: kept as a name of this alpha.1 shell (its illustration generator is withheld)
# Consumer mode is gone (fix after Story 3.4b): it printed the alpha.1 status, PASS for a repo with a live register
# entry, where the engine of `uxui verify` gives NO_NEW_ISSUES; since Story 3.2 no Runtime ships this shell.
CONSUMER_MODE_REMOVED = ("tools/verify.py --mode consumer was removed: it could print PASS where `uxui verify` does not. "
                         "Run `uxui verify --project <consumer root> --json` instead.")
EXIT_USAGE = 2

# Package mode lives in the `release` package (Story 1.2c); this shell passes its own root.
# svg, md_parts, check_link: re-exported for mutation_tests.py until Story 3.2 removes the shell.
def package(root=ROOT,manifest=False):
    require(root==ROOT,'Run tools from package root')
    return verify_package(root,version=VERSION,manifest=manifest)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=('package','consumer'),default='package');ap.add_argument('--root',type=Path,default=ROOT);ap.add_argument('--config',default='design.config.json');ap.add_argument('--release',action='store_true');ap.add_argument('--manifest',action='store_true');ap.add_argument('--report',type=Path);a=ap.parse_args()
    if a.mode=='consumer':print(CONSUMER_MODE_REMOVED,file=sys.stderr);return EXIT_USAGE
    r=package_report(ROOT,version=VERSION,manifest=a.manifest)
    if a.report:put(a.report,r)
    print(dump(printable(r)));return 0 if r['status'] in ('PASS','N/A') else 2
if __name__=='__main__':sys.exit(main())
