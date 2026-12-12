# SmartAccess – CI/CD

## 1. Überblick

SmartAccess verwendet GitHub Actions für automatisierte Builds, Tests, Sicherheitsprüfungen und die Veröffentlichung von Container-Images.

Workflow: [`.github/workflows/ci.yml`](../.github/workflows/ci.yml)

## 2. Workflow-Trigger

- Push auf `main`, `feat/**` und `fix/**`
- Pull Requests nach `main`
- Manueller Start über `workflow_dispatch`

## 3. CI-Pipeline

| Job | Aufgabe |
|---|---|
| Validate | Docker-Compose-Konfiguration prüfen |
| Build | Keycloak-Image für `linux/amd64` bauen |
| Test | Keycloak, midPoint und Datenbankverbindung prüfen |
| Security | Trivy-Sicherheitsprüfung |
| Publish | Geprüftes Image nach GHCR veröffentlichen |

**Ablauf:** Validate → Build → Test und Security → Publish.

Das Image wird einmal gebaut und in den nachfolgenden Jobs wiederverwendet.

## 4. Automatisierte Prüfungen

- Docker-Compose-Validierung und Image-Build
- Keycloak Liveness, Readiness und Metrics
- Keycloak-Datenbankverbindung und midPoint-Healthcheck
- Trivy-Scan auf HIGH- und CRITICAL-Schwachstellen

Für `CVE-2026-91403` besteht eine dokumentierte Ausnahme mit technischer Mitigationsprüfung. Details: [Sicherheit](security.md).

## 5. Veröffentlichung

Der Publish-Job wird nach einem erfolgreichen Push auf `main` und bestandenen Tests und Sicherheitsprüfungen ausgeführt.

Images erhalten einen Commit-SHA-Tag. Nur der Publish-Job besitzt `packages: write`.

**Status:** Alle fünf CI-Jobs einschließlich der GHCR-Veröffentlichung wurden erfolgreich ausgeführt.

**Nachweis:** [GitHub Actions – Workflow #19](https://github.com/HarrisTane/smartaccess/actions/runs/47643703074).

## 6. Deployment

Automatisierte Deployments nach `dev` und `staging` sind geplant, aber noch nicht implementiert.

## 7. Weiterführende Dokumentation

- [Entwicklung](development.md)
- [Sicherheit](security.md)
- [Architektur](architecture.md)