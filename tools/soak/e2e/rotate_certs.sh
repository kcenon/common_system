#!/usr/bin/env sh
set -eu

# Periodic zero-downtime TLS certificate generator & atomic symlink rotator
# for the 24h E2E hospital pipeline soak test.

CERT_DIR="${CERT_DIR:-/certs}"
ROTATE_INTERVAL_SECONDS="${ROTATE_INTERVAL_SECONDS:-14400}"
SOAK_DURATION_SECONDS="${SOAK_DURATION_SECONDS:-86400}"

if ! command -v openssl >/dev/null 2>&1; then
    apk add --no-cache openssl >/dev/null
fi

mkdir -p "${CERT_DIR}/ca" "${CERT_DIR}/gen"

if [ ! -f "${CERT_DIR}/ca/ca.key" ]; then
    openssl req -x509 -newkey rsa:2048 -nodes \
        -keyout "${CERT_DIR}/ca/ca.key" \
        -out "${CERT_DIR}/ca/ca.crt" \
        -days 30 \
        -subj "/CN=kcenon-soak-ca" >/dev/null 2>&1
fi

generate_leaf() {
    gen_id="$1"
    gen_dir="${CERT_DIR}/gen/${gen_id}"
    mkdir -p "${gen_dir}"

    openssl req -newkey rsa:2048 -nodes \
        -keyout "${gen_dir}/server.key" \
        -out "${gen_dir}/server.csr" \
        -subj "/CN=kcenon-soak-gen-${gen_id}" >/dev/null 2>&1

    openssl x509 -req \
        -in "${gen_dir}/server.csr" \
        -CA "${CERT_DIR}/ca/ca.crt" \
        -CAkey "${CERT_DIR}/ca/ca.key" \
        -set_serial "${gen_id}" \
        -out "${gen_dir}/server.crt" \
        -days 1 >/dev/null 2>&1

    rm -f "${gen_dir}/server.csr"

    # Atomic symlink swap so readers never observe half-written PEM files.
    ln -sfn "${gen_dir}" "${CERT_DIR}/current.next"
    mv -Tf "${CERT_DIR}/current.next" "${CERT_DIR}/current"
    echo "${gen_id}" > "${CERT_DIR}/current_generation"
    echo "[tls-rotator] activated certificate generation ${gen_id} (serial=${gen_id}, validity=1d)"

    # Optional active probe: verify target TLS endpoints serve the newly rotated serial
    if [ -n "${VERIFY_ENDPOINTS:-}" ]; then
        sleep 2
        expected_hex=$(printf '%02X' "${gen_id}")
        for ep in ${VERIFY_ENDPOINTS}; do
            observed=$(echo | openssl s_client -connect "${ep}" -CAfile "${CERT_DIR}/ca/ca.crt" 2>/dev/null | openssl x509 -noout -serial 2>/dev/null | sed 's/serial=//')
            if [ "${observed}" != "${expected_hex}" ]; then
                echo "[tls-rotator] ERROR: endpoint ${ep} serving serial=${observed:-NONE}, expected=${expected_hex}" >&2
                exit 1
            fi
            echo "[tls-rotator] verified endpoint ${ep} serving serial=${observed}"
        done
    fi
}

ELAPSED=0
GEN=1
generate_leaf "${GEN}"

while [ "${ELAPSED}" -lt "${SOAK_DURATION_SECONDS}" ]; do
    sleep "${ROTATE_INTERVAL_SECONDS}"
    ELAPSED=$((ELAPSED + ROTATE_INTERVAL_SECONDS))
    if [ "${ELAPSED}" -ge "${SOAK_DURATION_SECONDS}" ]; then
        break
    fi
    GEN=$((GEN + 1))
    generate_leaf "${GEN}"
done

echo "[tls-rotator] completed ${GEN} certificate generations over ${SOAK_DURATION_SECONDS}s"
