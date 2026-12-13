# Full E2E Hospital Pipeline 24h Soak Test (`SOAK-E2E`)

This directory provides the Tier B (local / self-hosted Linux runner) 24-hour
end-to-end hospital pipeline soak harness covering:

```
HL7v2 ORM/ADT/ORU (MLLP/TLS) + FHIR REST
  -> pacs_bridge (network_system + logger_system + monitoring_system)
  -> pacs_system (DICOM SCP C-STORE/C-FIND/MWL + database_system)
  + tls-rotator (atomic cert swap + SIGHUP zero-downtime reload_tls)
  + soak_harness.py (RSS / FD / CLOSE_WAIT slope & leak gate)
```

## Quick Start

```bash
# Full 24h release gate (1h warmup, TLS rotation every 4h)
./tools/soak/e2e/run_e2e_24h_soak.sh \
  --duration 86400 \
  --warmup 3600 \
  --cert-rotate-interval 14400

# Short 10-minute smoke verification
./tools/soak/e2e/run_e2e_24h_soak.sh \
  --duration 600 \
  --warmup 60 \
  --cert-rotate-interval 180
```

## Thresholds (`soak-e2e-config.json`)

| Metric | 24h Release Gate |
|---|---|
| `max_rss_growth_mb` (post-warmup) | `<= 64.0 MB` |
| `max_rss_slope_mb_per_hour` | `<= 1.0 MB/hr` |
| `max_fd_growth` (post-warmup) | `<= 16` |
| `max_fd_slope_per_hour` | `<= 0.2 FD/hr` |
| `max_close_wait_growth` | `0` |

## Shadow Mode to Auto-Issue Transition Checklist

All 12 repository weekly diagnostic soak workflows start in **Shadow Mode**
(`shadow_mode: true`) for 2–4 weeks to establish baseline metrics without alert
fatigue. Promote a repository to strict failure / auto-issue mode once:

1. Two consecutive weekly scheduled runs complete with zero FD or `CLOSE_WAIT` leaks.
2. Post-warmup RSS slope remains within expected allocator variance (`<= 1.0 MB/hr`).
3. Any crash or leak reproduces in 2+ consecutive runs before opening an automated issue.
