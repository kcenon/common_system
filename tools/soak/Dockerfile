FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    cmake \
    ninja-build \
    git \
    python3 \
    ca-certificates \
    libssl-dev \
    libsqlite3-dev \
    libfmt-dev \
    procps \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
COPY tools/soak/soak_harness.py /usr/local/bin/soak_harness.py
RUN chmod +x /usr/local/bin/soak_harness.py

ENTRYPOINT ["python3", "/usr/local/bin/soak_harness.py"]
