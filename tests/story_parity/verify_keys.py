"""Verify Envelope keys the MCP replay (`tests/test_mcp_replay_parity.py`) takes off the post side: response fields
and `uxui_verify` arguments later stories added on purpose, in Envelope order (each asserted before it is dropped)."""
from __future__ import annotations

VERDICT_KEYS = ("status", "exitCode")
ADDED_VERIFY_KEYS = ("reasonCode", "unsupportedFiles", "reasonCodes", "conformanceGaps")  # last two: Story 3.4b
STAGED_SCOPE = "staged"
# Story 3.5 (AD-5, AD-13): the `base` argument of `uxui_verify`, and `projectRoot` relative to the git root.
STORY_3_5_BASE_ARG = "base"
PROJECT_ROOT_KEY = "projectRoot"
# Story 3.6 (FR-12): the `redactPaths` argument and the fields that describe the run, last in the Envelope.
STORY_3_6_REDACT_ARG = "redactPaths"
STORY_3_6_KEYS = ("filesByAdapter", "checksRun", "checksDisabled", "checksNotApplicable", "baselinedIssueCount",
                  "bridgedTokenUsageCount", "rulesNotStaticallyChecked")
# Story 7.1a (AD-14): the selected App scopes using the Token bridge, right after the Story 3.6 fields.
STORY_7_1A_KEYS = ("tokenBridgeInUse",)
# Story 7.3a (FR-57): the contrast pair counts, contrast Issue count and per App scope detail, after `tokenBridgeInUse`.
STORY_7_3A_KEYS = ("contrastPairsEvaluated", "contrastPairsNotEvaluated", "contrastIssueCount", "tokenContrast")
# Story 7.3b (FR-57): places the per-use contrast Checks could not evaluate, after the Story 7.3a keys.
STORY_7_3B_KEYS = ("classContrastNotEvaluated",)
# Story 3.3 (AD-4): the trust level of the Runtime read, added after the Story 3.6 fields.
STORY_3_3_KEYS = ("runtimeTrust",)
# Story 5.4 (FR-53; AD-5, AD-9): the App scope fields, added after `runtimeTrust`.
# Story 5.4 also adds the `appScope` argument to `uxui_verify` and `uxui_context` (`--app-scope`; the session omits it).
STORY_5_4_APP_SCOPE_ARG = "appScope"
STORY_5_4_APP_SCOPE_TOOLS = ("uxui_verify", "uxui_context")
STORY_5_4_KEYS = ("appScope", "appScopes", "outOfScopeAppScopes", "uncoveredUiFileCount", "detectedProfiles", "profileDetection")
# Story 5.7 (FR-55, AD-9): the config file read and its source, added last.
STORY_5_7_KEYS = ("configPath", "configSource")
# Story 6.3: files checked in part or not run, added last.
STORY_6_3_KEYS = ("partiallyCheckedFiles", "unanalyzedClassExpressions", "partialFiles", "notRunFiles")
# Story 6.2 (AD-9): File UI left out by `excludeGlobs`/`generatedRoots` or default test/story globs, added last.
STORY_6_2_KEYS = ("excludedFileCount",)
STORY_6_4_KEYS = ("unresolvedTailwindClasses", "tsFilesScanned",  # Story 6.4 (AD-11): class strings
                  "tailwindConfigPaths", "tailwindUnresolved")  # Story 6.7 (AD-11): Tailwind config, last
STORY_6_9_KEYS = ("exceptionsApplied", "invalidException")  # Story 6.9 (FR-25): the exception register
STORY_6_9B_KEYS = ("sweptFileCount",)  # Story 6.9b (AD-10): files `raw-literal-sweep` read, by suffix
STORY_6_10A_KEYS = ("tsFilesPrefiltered",)  # Story 6.10a (AD-24): `.ts` files the class-string pre-filter skipped
STORY_6_2_SVG_KEYS = ("svgAssetCount",)  # Story 6.2 follow-up (PRD §3): standalone `.svg` assets, after 6.10a
# Story 7.6a (NFR-1, FR-57, FR-22): cache state, per-theme contrast pairs, file code sources, after `svgAssetCount`.
STORY_7_6A_KEYS = ("cache", "contrastPairsByTheme", "fileReasonCodeSources",
                   "consistencySignals", "unusedExceptions", "missingTicketExceptions",
                   "contrastDiagnostics",  # A6-T1
                   "browserChecks")  # last: alpha.11
JS_SYNTAX_NOT_CHECKED = "JS_SYNTAX_NOT_CHECKED"  # no longer cited
STORY_6_3_SUPPORT_KEY = "jsx-tsx"  # added to `support`
JSX_SUPPORT_KEY = "jsx-tsx-vue-css-in-js"  # alpha.1 key, value now names what is supported
