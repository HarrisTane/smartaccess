# SmartAccess - CI/CD

## Überblick

SmartAccess verwendet **GitHub Actions** für automatisierte Builds, Tests und Sicherheitsprüfungen.

Workflow: [`.github/workflows/ci.yml`](../.github/workflows/ci.yml)

## Workflow-Trigger

- Push auf `main`, `feat/**` und `fix/**`
- Pull Requests nach `main`
- Manueller Start über `workflow_dispatch`

## CI-Pipeline

| Job | Aufgabe |
|---|---|
| **Validate** | Docker-Compose-Konfiguration prüfen |
| **Build** | Keycloak-Image bauen (`linux/amd64`) |
| **Test** | Keycloak, midPoint und Datenbankverbindung prüfen |
| **Security** | Trivy-Sicherheitsprüfung |
| **Publish** | Geprüftes Image nach GHCR veröffentlichen |

**Ablauf:** Validate → Build → Test und Security parallel → Publish.

Das Image wird einmal gebaut und für die nachfolgenden Jobs wiederverwendet.

## Automatisierte Prüfungen

- Docker-Compose-Validierung und Image-Build
- Keycloak Liveness, Readiness und Metrics
- Keycloak-Datenbankverbindung und midPoint-Healthcheck
- Trivy-Scan auf HIGH/CRITICAL-Schwachstellen

Für `CVE-2026-91403` besteht eine dokumentierte Ausnahme mit technischer Prüfung des CA-Pakets und Java-Truststores. Details: [Sicherheit](security.md).

## Veröffentlichung

Der Publish-Job wird ausschließlich nach einem erfolgreichen Push auf `main` und bestandenen Tests und Sicherheitsprüfungen ausgeführt.

Images erhalten einen Commit-SHA-Tag. Nur der Publish-Job besitzt `packages: write`.

**Status:** Alle vier CI-Prüfjobs wurden erfolgreich getestet ([Testlauf](https://github.com/HarrisTane/smartaccess/actions/runs/47536569824)). Die erfolgreiche GHCR-Veröffentlichung steht noch aus.

## Deployment

Automatisierte Deployments nach `dev` und `staging` sind geplant, aber noch nicht implementiert.

## Weiterführende Dokumentation

- [Entwicklung](development.md)
- [Sicherheit](security.md)
- [Architektur](architecture.md)