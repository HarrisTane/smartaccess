# syntax=docker/dockerfile:1

# 1. Offizielle Keycloak-Distribution
FROM quay.io/keycloak/keycloak:26.8.4@sha256:787cf57bff6f1b363a17e15bb87e08b9807159c67c22dc643cf794b740157504 AS distribution

# 2. Sicherheitsaktualisierte Java-Runtime
FROM eclipse-temurin:21-jre-alpine@sha256:5d7689f47d670aca766b9503a70bccc2d73b4eb9221ae8f714ae958313c4ce70 AS base

USER root

RUN apk upgrade --no-cache \
    && apk add --no-cache bash \
    && addgroup -g 1000 keycloak \
    && adduser -D -u 1000 -G keycloak keycloak

# 3. Keycloak optimieren
FROM base AS builder

ENV KC_DB=postgres
ENV KC_HEALTH_ENABLED=true
ENV KC_METRICS_ENABLED=true

COPY --from=distribution --chown=1000:1000 /opt/keycloak/ /opt/keycloak/

WORKDIR /opt/keycloak

USER 1000:1000

RUN /opt/keycloak/bin/kc.sh build

# 4. Finale Runtime
FROM base AS runtime

ENV KC_DB=postgres
ENV KC_HEALTH_ENABLED=true
ENV KC_METRICS_ENABLED=true
ENV LANG=C.UTF-8
ENV KC_RUN_IN_CONTAINER=true

LABEL org.opencontainers.image.title="SmartAccess Keycloak" \
      org.opencontainers.image.version="26.8.4" \
      org.opencontainers.image.source="https://github.com/HarrisTane/smartaccess" \
      org.opencontainers.image.description="Security-hardened Keycloak image for SmartAccess"

COPY --from=builder --chown=1000:1000 /opt/keycloak/ /opt/keycloak/

WORKDIR /opt/keycloak

USER 1000:1000

EXPOSE 8080 8443 9000

ENTRYPOINT ["/opt/keycloak/bin/kc.sh"]
CMD ["start", "--optimized"]
