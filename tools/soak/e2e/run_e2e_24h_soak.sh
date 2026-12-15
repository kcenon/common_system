#!/usr/bin/env bash
set -euo pipefail

# Entry point for the 24h Full E2E Hospital Pipeline Soak Test (SOAK-E2E).
# Usage:
#   ./run_e2e_24h_soak.sh [--duration 86400] [--warmup 3600] [--cert-rotate-interval 14400]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DURATION="${SOAK_DURATION_SECONDS:-86400}"
WARMUP="${SOAK_WARMUP_SECONDS:-3600}"
ROTATE_INTERVAL="${CERT_ROTATE_INTERVAL_SECONDS:-14400}"

while [[ $# -gt 0 ]]; do
    case "$1" in
        --duration)
            DURATION="$2"
            shift 2
            ;;
        --warmup)
            WARMUP="$2"
            shift 2
            ;;
        --cert-rotate-interval)
            ROTATE_INTERVAL="$2"
            shift 2
            ;;
        -h|--help)
            echo "Usage: $0 [--duration SECONDS] [--warmup SECONDS] [--cert-rotate-interval SECONDS]"
            exit 0
            ;;
        *)
            echo "Unknown option: $1" >&2
            exit 1
            ;;
    esac
done

export SOAK_DURATION_SECONDS="${DURATION}"
export SOAK_WARMUP_SECONDS="${WARMUP}"
export CERT_ROTATE_INTERVAL_SECONDS="${ROTATE_INTERVAL}"

echo "[SOAK-E2E] Starting hospital pipeline soak:"
echo "  duration=${DURATION}s, warmup=${WARMUP}s, cert_rotate_interval=${ROTATE_INTERVAL}s"

cd "${SCRIPT_DIR}"
docker compose up --build --abort-on-container-exit --exit-code-from soak-orchestrator
docker compose down --remove-orphans
