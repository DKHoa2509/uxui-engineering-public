# verify/cache — the private verify cache (Story 6.10a)

Story 6.10a (FR-22; AD-21, AD-24). Source adapter facts of one file, kept between verify runs so a warm run skips the
parse. Never changes a result: a cold and a warm run give the same Envelope (but `runId`, `timestamp`).

## Files

| File | Concern |
|---|---|
| `store.py` | `open_cache`: `<tempfile.gettempdir()>/uxui-verify-cache-<uid>`, made `0700`; used only when `lstat` shows a directory of the current user with no group/other bit, else off with `CacheDir.warning` (prefix `WARN_PREFIX`; no `os.getuid`: off). `CacheDir.get` (`O_NOFOLLOW`, `MAX_ENTRY_BYTES`, a bad entry is a miss), `put` (temp file in the same directory, `os.replace`). |
| `codec.py` | JSON form of `SourceFacts` (never pickle): a decoded entry may only build the facts dataclasses of an allowlist; anything else is `CacheEntryInvalid` (a miss). |
| `sealed.py` | perf: `seal`/`unseal` — `<sha256 of body>\n<JSON body>`; a body that does not match its hash or is not JSON reads as missing. |
| `specifiers.py` | perf (`changed`/`staged` on large repos): one sealed bundle per CLI version, parser versions, source (`disk`/`index`) and project root: content key (`<grammar>:sha256-…` / `<grammar>:git-<blob>`) -> import specifiers, and path -> stat signature (`dev`, `ino`, `size`, `mtime_ns`, `ctime_ns`) + content key. A signature is kept only when `mtime`/`ctime` are older than `RACY_WINDOW_NS` before the run started; only entries the run used are saved. |
| `parser_versions.py` | Versions of the parsers, in every key of facts and specifiers; not known: nothing kept. |
| `graph_memo.py` | perf: the resolved import graph per project root and source, under the hash of every resolution input (paths, aliases, specifiers); another key is a miss. |
| `tally.py` | Story 7.6a: `CacheTally` (hits/misses of cache items in one run: facts of a file, specifiers of a JS/TS file, the graph memo, the Baseline verdict, an index blob), `cache_state` (`off`/`cold`/`partial`/`warm`), `cache_field` (Envelope `cache`). Counted only while the cache is on; never changes a result. |
| `blobs.py` | perf: index blobs a staged run reads one by one (`IndexView.read_blob`); an entry is used only when its git object id (SHA-1/SHA-256 by id length) is the hash of the stored bytes; kept up to `BLOB_MAX_BYTES` (= the largest Baseline, so a large Baseline read from the index is reused; Story 7.6 follow-up). |

## Rules

- Key (built in `workers/analyze.py` and `scan_work.py`): CLI version, parser versions, facts schema version, Runtime digest, effective
  config digest, adapter, grammar, project-relative path, App scope, source (`disk`/`index`), SHA-256 of the text.
  A new input that changes facts must join the key.
- Only local analysis before app interpretation is cached: the Framework's own Source adapters' facts, before the
  Tailwind themes (`TailwindSetup.apply`), Checks, the sweep, exceptions or Baseline. A seam a test puts in
  `SOURCE_ADAPTERS` is never cached.
- Never in the Consumer repo; diagnostics on stderr only (stdout is the Envelope). No eviction in R2 (the bundle,
  graph and Baseline verdict of a project are overwritten, never added to per run).
- The Baseline verdict (`baseline_read`, `baseline-valid-…`) records only «these exact bytes are valid» for this CLI,
  schema and fingerprint formula; invalid bytes are checked again in every run.
- Tests: `tests/test_verify_cache.py`, `tests/test_verify_perf_cache.py`, `tests/test_verify_perf_differential.py`
  (cache off / cold / warm give one Envelope for `full`, `changed`, `staged`, but the field `cache`);
  `tests/test_verify_run_measures.py` (Story 7.6a: states and counts); `tests/conftest.py::_private_verify_cache`
  gives every test its own temp dir.
