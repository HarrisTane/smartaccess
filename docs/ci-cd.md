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

Die Skripte in `app/scripts/` übernehmen folgende Aufgaben.

- `validate-iam.py` prüft die IAM-Konfiguration vor dem Start.
- `wait-ready.py` prüft die Bereitschaft der Dienste.
- `test-iam.py` vergleicht Identitäten und Berechtigungen in beiden Systemen.
- `check-secrets.py` sucht nach bekannten Geheimnismustern.
- `audit-iam.py` prüft die Sicherheitskonfiguration von Keycloak und midPoint.

Der Job `Smoke Tests and IAM Integration` baut den gepatchten Keycloak-Connector mit
`app/midpoint/connectors/build-connector.sh`. Das Skript prüft die Git-Commits von
Evolveum Polygon 1.5.0.0 und OpenStandia 2.0.0. Maven baut zuerst die benötigten
Polygon-Module aus dem Quellcode. Damit braucht der Build für diese Abhängigkeiten
keinen Zugriff auf Evolveum Nexus.

Nach der statischen Prüfung startet der Job die Dienste mit einem temporären
midPoint-Administratorpasswort und prüft den REST-Zugang. Anschließend initialisiert
er beide Systeme, prüft die Kontenverknüpfungen und Rollen aller 13 Testidentitäten
und führt das IAM-Audit sowie den abschließenden Secret-Scan aus.
Die Compose-Diagnose und das Stoppen der Testdienste setzen einen Startversuch voraus.
