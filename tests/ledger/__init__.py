"""Audit regression ledger infrastructure (Story 1.1, FR-39, AD-19).

Modules: constants, store, ledger (schema + structure), gate (SM-1), cli (CLI runner),
cli_scan, fake_release, outcome_plugin, proof. The package intentionally re-exports
nothing: `cli` and `fake_release` must stay importable with the standard library only,
so importing the package must not pull in jsonschema.
"""
