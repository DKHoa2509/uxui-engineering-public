"""Shell over the `verify` barrel (Story 3.1, AD-25): consumer verify lives in `uxui_cli/verify`.

Kept for `tools/mutation_tests.py` (`css_issues`, `validate_config`) until the negative regression suite
calls the package directly. Each function passes this Runtime's root (`common.ROOT`) to the package.
"""
from common import ROOT
from uxui_cli.verify import css_issues, scan_consumer, validate_consumer_config

__all__ = ['css_issues', 'scan', 'validate_config']


def validate_config(root, config_path='design.config.json', release=False):
    # Story 2.12 (AD-9): no `expected_digest`; the Pin is the Lock's, never a config field.
    return validate_consumer_config(root, config_path, release, framework_root=ROOT)


def scan(root, config_path='design.config.json', release=False):
    return scan_consumer(root, config_path, release, framework_root=ROOT)
