
# syntax=docker/dockerfile:1

# 1. Keycloak bauen
FROM quay.io/keycloak/keycloak:26.8.2@sha256:7e66a96e4739239070aeaf72e4c5decf0f7f682cfc725b9f7ea2b336eaba38b3 AS builder

ENV KC_DB=postgres
ENV KC_HEALTH_ENABLED=true
ENV KC_METRICS_ENABLED=true

# Guava-Sicherheitsupdate
ADD --chmod=0644 --checksum=sha256:b530942257fb935f8b2cfaa5f8eb5bd59c555fd8e8d01b8ce98912e077ea606c https://repo.maven.apache.org/maven2/com/google/guava/guava/33.7.2-jre/guava-33.7.2-jre.jar /opt/keycloak/lib/lib/main/com.google.guava.guava-33.6.0-jre.jar

WORKDIR /opt/keycloak
RUN /opt/keycloak/bin/kc.sh build

# 2. Original-Runtime mit fertig gebautem Keycloak
FROM quay.io/keycloak/keycloak:26.8.2@sha256:7e66a96e4739239070aeaf72e4c5decf0f7f682cfc725b9f7ea2b336eaba38b3 AS original-runtime

COPY --from=builder /opt/keycloak/ /opt/keycloak/

# 3. Sicherheitsupdates im Keycloak-Dateisystem
FROM registry.access.redhat.com/ubi9/ubi:latest@sha256:b53a088876cc7b894a4facb45f9e9833bd13f33c017208932ad24d263314c7b9 AS updater

COPY --from=original-runtime / /target/

RUN dnf --installroot=/target \
    --releasever=9 \
    --setopt=install_weak_deps=False \
    --disablerepo='*' \
    --enablerepo=ubi-9-baseos-rpms \
    upgrade -y sqlite-libs glibc glibc-common glibc-langpack-en \
    && rpm --root /target -q sqlite-libs glibc glibc-common glibc-langpack-en \
    && rpm --root /target -V sqlite-libs glibc glibc-common glibc-langpack-en \
    && dnf --installroot=/target clean all

# 4. Minimale Runtime ohne DNF
FROM scratch AS runtime

COPY --from=updater /target/ /

ENV KC_DB=postgres
ENV KC_HEALTH_ENABLED=true
ENV KC_METRICS_ENABLED=true
ENV LANG=en_US.UTF-8
ENV KC_RUN_IN_CONTAINER=true

LABEL org.opencontainers.image.title="SmartAccess Keycloak" \
      org.opencontainers.image.version="26.8.2" \
      org.opencontainers.image.source="https://github.com/HarrisTane/smartaccess" \
      org.opencontainers.image.description="Security-hardened Keycloak image for SmartAccess"

WORKDIR /opt/keycloak

USER 1000

EXPOSE 8080 8443 9000

ENTRYPOINT ["/opt/keycloak/bin/kc.sh"]
CMD ["start", "--optimized"]
