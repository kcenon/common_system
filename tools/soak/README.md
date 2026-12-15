# Ecosystem Soak Test Harness

Shared stability soak runner for `kcenon` C++20 repositories.

## Two-Tier Execution Model

1. **Tier A (CI Weekly Diagnostic, 30-60 min)**:
   - Invoked via `kcenon/common_system/.github/workflows/reusable-soak.yml@main`.
   - Hard-fails on process crashes, non-zero exit codes, FD leaks, and `CLOSE_WAIT` socket leaks.
   - Emits non-fatal warnings for RSS growth/slope to avoid false positives from glibc arena warm-up.
2. **Tier B (Local / Docker Full 24h+ Soak)**:
   - Invoked via `./tools/soak/run_24h_soak.sh --duration 86400 ...` (optionally with `--docker`).
   - Enforces all hard limits including post-warmup RSS growth and RSS slope (`MB/hr`).

## Quick Test

```bash
python3 tools/soak/test_soak_harness.py
```
