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
        -CAcreateserial \
        -out "${gen_dir}/server.crt" \
        -days 7 >/dev/null 2>&1

    rm -f "${gen_dir}/server.csr"

    # Atomic symlink swap so readers never observe half-written PEM files.
    ln -sfn "${gen_dir}" "${CERT_DIR}/current.next"
    mv -Tf "${CERT_DIR}/current.next" "${CERT_DIR}/current"
    echo "[tls-rotator] activated certificate generation ${gen_id}"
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
