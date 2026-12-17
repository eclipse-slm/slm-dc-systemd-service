# Execution environment of this capability for old targets: the legacy base image of the SLM (ee-base 2.16, ansible-core
# 2.16, the last release whose modules run on targets with Python 2.7 and 3.6) plus exactly what the playbooks use:
# ansible.builtin only, so nothing is installed. Used by the SLM for devices with Python 2.7 or 3.6 - 3.8, current
# targets use execution-environment/ (ansible-core 2.22). Built and pushed by .github/workflows/build-execution-environment.yml.
ARG BASE_IMAGE=ghcr.io/eclipse-slm/slm-ansible-service/ee-base:2.16-1
FROM ${BASE_IMAGE}

USER root
COPY requirements.txt requirements.yml roles.yml /tmp/ee/
# An empty list (no entry below `collections:` / `roles:`) installs nothing.
RUN set -e; \
    if grep -qvE '^\s*(#|$)' /tmp/ee/requirements.txt; then \
        pip install --no-cache-dir -r /tmp/ee/requirements.txt; fi; \
    if grep -qE '^\s+- ' /tmp/ee/requirements.yml; then \
        ansible-galaxy collection install -r /tmp/ee/requirements.yml -p "$ANSIBLE_COLLECTIONS_PATH"; fi; \
    if grep -qE '^\s+- ' /tmp/ee/roles.yml; then \
        ansible-galaxy role install -r /tmp/ee/roles.yml -p "$ANSIBLE_ROLES_PATH"; fi; \
    chmod -R a+rX /usr/share/ansible; \
    rm -rf /tmp/ee /root/.ansible
USER 1000:0
