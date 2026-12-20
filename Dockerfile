# Linux окружение для Buildozer и Android SDK.
FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive \
    PIP_BREAK_SYSTEM_PACKAGES=1 \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-pip python3-venv python3-dev \
    git zip unzip openjdk-17-jdk \
    autoconf automake libtool libltdl-dev pkg-config zlib1g-dev \
    libncurses5-dev libncursesw5-dev libtinfo5 cmake \
    libffi-dev libssl-dev build-essential gettext patch ccache curl \
    && rm -rf /var/lib/apt/lists/*

RUN python3 -m pip install --no-cache-dir --upgrade pip wheel \
    && python3 -m pip install --no-cache-dir \
        buildozer "Cython==0.29.36" "setuptools<81"

WORKDIR /workspace
CMD ["bash"]
