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

- Docker-Compose-Validierung und Image-Build.
- Keycloak Liveness, Readiness und Metrics.
- Keycloak-Datenbankverbindung und midPoint-Healthcheck.
- Non-Root-Ausführung und Java-Truststore.
- Trivy-Scan der Betriebssystempakete und Java-Bibliotheken.

HIGH- und CRITICAL-Befunde blockieren die CI ohne Sicherheitsausnahmen.

## 5. Veröffentlichung

Der Publish-Job wird nach einem erfolgreichen Push auf `main` und bestandenen Tests und Sicherheitsprüfungen ausgeführt.

Images erhalten einen Commit-SHA-Tag. Nur der Publish-Job besitzt `packages: write`.

**Status:** Builds, Tests und Sicherheitsprüfungen erfolgreich. Die Veröffentlichung des aktuellen Images erfolgt nach Integration in `main`.

## 6. Deployment

Automatisierte Deployments nach `dev` und `staging` sind geplant, aber noch nicht implementiert.

## 7. Weiterführende Dokumentation

- [Entwicklung](development.md)
- [Sicherheit](security.md)
- [Architektur](architecture.md)

## 8. IAM-Prüfungen – Phase 8

Unter `app/scripts/` stehen folgende Prüfungen bereit:

- `validate-iam.py`: statische IAM-Konfigurationsvalidierung.
- `test-iam.py`: systemübergreifende funktionale IAM-Prüfung.
- `check-secrets.py`: statische Prüfung bekannter Geheimnismuster.
- `wait-ready.py`: Bereitschaftsprüfung der lokalen Dienste.

Der gepatchte Connector wird über
`app/midpoint/connectors/build-connector.sh` gebaut.

Die lokale IAM-Prüfung war erfolgreich.
Die Integration des Connector-Builds und der IAM-Prüfungen
in GitHub Actions steht noch aus.

Die automatisierten Deployments nach dev und staging
sind weiterhin nicht implementiert.

## Erweiterte IAM-Integrationstests

Die CI-Konfiguration umfasst zusaetzlich:

- Neubau des gepatchten Keycloak-Connectors.
- Statische IAM-Konfigurationsvalidierung.
- Automatisierte Keycloak- und midPoint-Initialisierung.
- Funktionale Tests der 13 Identitaeten und Konten.
- Pruefung der Rollenverteilung.
- IAM-Sicherheitsaudit und Secret-Scan.

Die vollstaendige Ausfuehrung dieser erweiterten
Pipeline ist durch den naechsten GitHub-Actions-Lauf
nachzuweisen.

Die GHCR-Veroeffentlichung bleibt auf erfolgreiche
Pushes auf main beschraenkt.
