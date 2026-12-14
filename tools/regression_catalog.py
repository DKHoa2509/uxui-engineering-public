"""Case catalog of the browser suite and the negative regression suite (Story 1.4, FR-38, AD-25).

`tools/regression-cases.json` is the only source of the expected cases. `reconcile` turns the rows
a suite produced into one row per declared case:
- a produced, declared case keeps its status;
- a declared case with `needsBrowser` on a machine without Chromium is `NOT_RUN` with Reason code
  `BROWSER_UNAVAILABLE` (never PASS);
- a declared case the run did not produce, a produced case the catalog does not declare, or a case
  produced twice is `FAIL`;
- a catalog whose case list differs in length from its declared `expectedCount` adds one `FAIL` row
  (a case deleted from both the catalog and the script still fails the suite; Story 1.4 baseline 112/52).
The suite status is `kernel.aggregate_status` over those rows; its exit code is
`kernel.exit_code(status)` (no Reason code passed), so exit 3 follows from an aggregated `NOT_RUN`.
"""
from collections import Counter
from common import ROOT, load
from uxui_cli.kernel import ReasonCode, Status, aggregate_status

CATALOG = ROOT/'tools/regression-cases.json'
NOT_DECLARED = 'Executed but not declared in tools/regression-cases.json'
NOT_EXECUTED = 'Declared in tools/regression-cases.json but not executed'
DUPLICATE = 'Executed more than once'
COUNT_ROW = ('CATALOG', 'expectedCount')
RAN_WITHOUT_BROWSER = 'Declared needsBrowser but executed without Chromium'
BROWSER_UNAVAILABLE = ReasonCode.BROWSER_UNAVAILABLE


def suite(name, catalog=CATALOG):
    """Declared suite: {'script', 'keyFields', 'expectedCount', 'cases'}."""
    return load(catalog)['suites'][name]


def reconcile(name, rows, browser_error=None, catalog=CATALOG):
    """Rows of every declared case (catalog order) + undeclared rows, status and counts.

    `browser_error` is None when Chromium launched, else the reason text it could not.
    """
    s = suite(name, catalog); fields = s['keyFields']
    def key(r): return tuple(r[f] for f in fields)
    seen = Counter(key(r) for r in rows); produced = {key(r): r for r in rows}
    out = []
    for c in s['cases']:
        k = (c['id'], c['name']); r = produced.pop(k, None); base = dict(zip(fields, k), needsBrowser=c['needsBrowser'])
        if browser_error is not None and c['needsBrowser']:
            if r is None:
                out.append({**base, 'status': BROWSER_UNAVAILABLE.status.value, 'reasonCode': BROWSER_UNAVAILABLE.code, 'observed': browser_error})
            else:
                out.append({**r, **base, 'status': Status.FAIL.value, 'observed': RAN_WITHOUT_BROWSER})
        elif r is None:
            out.append({**base, 'status': Status.FAIL.value, 'observed': NOT_EXECUTED})
        elif seen[k] > 1:
            out.append({**r, **base, 'status': Status.FAIL.value, 'observed': DUPLICATE})
        else:
            out.append({**r, **base})
    out += [{**r, 'status': Status.FAIL.value, 'observed': NOT_DECLARED} for r in produced.values()]
    if len(s['cases']) != s['expectedCount']:
        out.append({**dict(zip(fields, COUNT_ROW)), 'needsBrowser': False, 'status': Status.FAIL.value,
                    'observed': f"catalog declares {len(s['cases'])} cases, expectedCount is {s['expectedCount']}"})
    ran = sum(seen.values())
    return {
        'status': aggregate_status(x['status'] for x in out).value,
        'cases': out,
        'declared': len(s['cases']),
        'ran': ran,
        'summary': dict(Counter(x['status'] for x in out)),
    }
