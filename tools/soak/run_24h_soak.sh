#!/usr/bin/env bash
# Run a full 24h+ soak test locally or inside Docker using soak_harness.py.
# Usage:
#   ./run_24h_soak.sh --target-cmd "<cmd>" [--workload-cmd "<cmd>"] [--config <file>] [--duration 86400] [--output <dir>] [--docker]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
USE_DOCKER=0
DURATION=86400
WARMUP=600
OUTPUT_DIR="${PWD}/soak-results-$(date -u +%Y%m%dT%H%M%SZ)"
TARGET_CMD=""
WORKLOAD_CMD=""
CONFIG_FILE=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --docker) USE_DOCKER=1; shift ;;
    --target-cmd) TARGET_CMD="$2"; shift 2 ;;
    --workload-cmd) WORKLOAD_CMD="$2"; shift 2 ;;
    --config) CONFIG_FILE="$2"; shift 2 ;;
    --duration) DURATION="$2"; shift 2 ;;
    --warmup) WARMUP="$2"; shift 2 ;;
    --output) OUTPUT_DIR="$2"; shift 2 ;;
    -h|--help)
      sed -n '2,5p' "$0"
      exit 0
      ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
done

if [[ -z "${TARGET_CMD}" ]]; then
  echo "Error: --target-cmd is required" >&2
  exit 2
fi

mkdir -p "${OUTPUT_DIR}"

ARGS=(
  "--target-cmd" "${TARGET_CMD}"
  "--duration" "${DURATION}"
  "--warmup" "${WARMUP}"
  "--output" "${OUTPUT_DIR}"
)
if [[ -n "${WORKLOAD_CMD}" ]]; then
  ARGS+=("--workload-cmd" "${WORKLOAD_CMD}")
fi
if [[ -n "${CONFIG_FILE}" ]]; then
  ARGS+=("--config" "${CONFIG_FILE}")
fi

if [[ "${USE_DOCKER}" -eq 1 ]]; then
  IMAGE="kcenon-soak-runner:local"
  docker build -f "${SCRIPT_DIR}/Dockerfile" -t "${IMAGE}" "${SCRIPT_DIR}/../.."
  docker run --rm \
    -v "${PWD}:/workspace" \
    -v "${OUTPUT_DIR}:/soak-out" \
    "${IMAGE}" \
    --target-cmd "${TARGET_CMD}" \
    ${WORKLOAD_CMD:+--workload-cmd "${WORKLOAD_CMD}"} \
    ${CONFIG_FILE:+--config "${CONFIG_FILE}"} \
    --duration "${DURATION}" \
    --warmup "${WARMUP}" \
    --output /soak-out
else
  python3 "${SCRIPT_DIR}/soak_harness.py" "${ARGS[@]}"
fi
