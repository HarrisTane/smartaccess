
# syntax=docker/dockerfile:1

# 1. Keycloak bauen
FROM quay.io/keycloak/keycloak:26.8.2@sha256:7e66a96e4739239070aeaf72e4c5decf0f7f682cfc725b9f7ea2b336eaba38b3 AS builder

ENV KC_DB=postgres
ENV KC_HEALTH_ENABLED=true
ENV KC_METRICS_ENABLED=true

ADD --chmod=0644 --checksum=sha256:b530942257fb935f8b2cfaa5f8eb5bd59c555fd8e8d01b8ce98912e077ea606c https://repo.maven.apache.org/maven2/com/google/guava/guava/33.7.2-jre/guava-33.7.2-jre.jar /opt/keycloak/lib/lib/main/com.google.guava.guava-33.6.0-jre.jar

WORKDIR /opt/keycloak
RUN /opt/keycloak/bin/kc.sh build

# 2. Original-Runtime mit fertig gebautem Keycloak
FROM quay.io/keycloak/keycloak:26.8.2@sha256:7e66a96e4739239070aeaf72e4c5decf0f7f682cfc725b9f7ea2b336eaba38b3 AS original-runtime
COPY --from=builder /opt/keycloak/ /opt/keycloak/

# 3. SQLite innerhalb des Keycloak-Dateisystems aktualisieren
FROM registry.access.redhat.com/ubi9/ubi:latest@sha256:7e9e550cff08de263c70e4808b5d93d3cc9efd371e23e5ef2700919896696609 AS updater

COPY --from=original-runtime / /target/

RUN dnf --installroot=/target \
    --releasever=9 \
    --setopt=install_weak_deps=False \
    --disablerepo='*' \
    --enablerepo=ubi-9-baseos-rpms \
    upgrade -y sqlite-libs \
    && rpm --root /target -q sqlite-libs \
    && rpm --root /target -V sqlite-libs

# 4. Minimale Runtime ohne DNF
FROM original-runtime AS runtime

COPY --from=updater /target/usr/lib64/libsqlite3.so.0.8.6 /usr/lib64/libsqlite3.so.0.8.6
COPY --from=updater /target/usr/lib/.build-id/aa/ /usr/lib/.build-id/aa/
COPY --from=updater /target/usr/share/doc/sqlite-libs/ /usr/share/doc/sqlite-libs/
COPY --from=updater /target/var/lib/rpm/ /var/lib/rpm/

ENTRYPOINT ["/opt/keycloak/bin/kc.sh"]
CMD ["start", "--optimized"]
