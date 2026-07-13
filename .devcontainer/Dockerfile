FROM ubuntu:24.04

ARG USERNAME=student
ARG USER_UID=1000
ARG USER_GID=$USER_UID

RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        ibsim-utils \
        libumad2sim0 \
        opensm \
        infiniband-diags \
        ibutils \
        python3-graphviz \
        tmux \
        vim \
        less \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# ubuntu:24.04 already ships a "ubuntu" user/group at uid/gid 1000; rename it
# instead of creating a new one to avoid a uid/gid clash.
RUN groupmod --new-name ${USERNAME} ubuntu \
    && usermod --login ${USERNAME} --move-home --home /home/${USERNAME} ubuntu

ENV OSM_CACHE_DIR=/home/${USERNAME}/.cache/opensm
RUN mkdir -p /home/${USERNAME}/.cache/opensm \
    && chown -R ${USERNAME}:${USERNAME} /home/${USERNAME}

USER ${USERNAME}
WORKDIR /workspace
