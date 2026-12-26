# CI/CD

Workflow: [ci.yml](../.github/workflows/ci.yml).

Trigger: Push auf main, feat/** und fix/**,
Pull Requests nach main sowie workflow_dispatch.

| Job | Aufgabe |
|---|---|
| Validate | Compose-Konfiguration prüfen |
| Build | Keycloak-Image für linux/amd64 bauen |
| Test | Anwendungen, Datenbanken und Healthchecks |
| Security | Trivy-Sicherheitsprüfung |
| Publish | Geprüftes Image nach GHCR veröffentlichen |

Build-Artefakte werden in nachfolgenden Jobs verwendet.
Test und Security laufen parallel.

Publish erfolgt nur bei erfolgreichem Push auf main
nach bestandenen Prüfungen. Images erhalten einen
Commit-SHA-Tag. Nur Publish besitzt packages: write.

CI-Testlauf:
https://github.com/HarrisTane/smartaccess/actions/runs/47536569824

Sicherheitsausnahmen: [Sicherheit](security.md).

Offen: CI-Integration des gepatchten Connectors und
vollständige automatisierte dev/staging-Deployments.
