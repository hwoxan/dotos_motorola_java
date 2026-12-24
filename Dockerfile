FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    bc bison build-essential ca-certificates ccache cpio curl flex \
    g++-multilib gcc-multilib git git-lfs gnupg gperf imagemagick jq \
    lib32ncurses5-dev lib32readline-dev lib32z1-dev libc6-dev-i386 \
    libelf-dev libgl1-mesa-dev liblz4-tool libncurses5 libncurses5-dev \
    libsdl1.2-dev libssl-dev libxml2 libxml2-utils locales lzop patch \
    pngcrush python-is-python3 python2 python3 rsync schedtool \
    squashfs-tools sudo unzip xsltproc zip zlib1g-dev \
    && rm -rf /var/lib/apt/lists/* \
    && locale-gen en_US.UTF-8

RUN curl -fsSL https://storage.googleapis.com/git-repo-downloads/repo -o /usr/local/bin/repo \
    && chmod a+x /usr/local/bin/repo

ARG UID=1000
ARG GID=1000
RUN groupadd -g ${GID} builder || true \
    && useradd -m -u ${UID} -g ${GID} -s /bin/bash builder \
    && echo "builder ALL=(ALL) NOPASSWD:ALL" >> /etc/sudoers

USER builder
WORKDIR /work

RUN git config --global user.name "hwoxan" \
    && git config --global user.email "hwoxan@users.noreply.github.com" \
    && git config --global color.ui false \
    && git lfs install

ENV LANG=en_US.UTF-8
ENV LC_ALL=C
