# SmartAccess – Betrieb und Wartung

## 1. Überblick

Dieses Dokument beschreibt den Betrieb, die Überwachung und die Wartung von SmartAccess.

**Aktueller Stand:** SmartAccess wird lokal mit Docker Compose betrieben. Ein produktiver Cloud-Betrieb ist noch nicht eingerichtet.

Die konkreten Installations- und Startbefehle befinden sich in der [Entwicklungsanleitung](development.md).

## 2. Aktueller Betrieb

Die lokale Umgebung besteht aus Evolveum midPoint, Keycloak und zwei getrennten PostgreSQL-Datenbanken.

Folgende Betriebsfunktionen sind eingerichtet:

| Funktion | Beschreibung |
|---|---|
| Containerverwaltung | Start, Stopp und Neustart über Docker Compose |
| Datenhaltung | Getrennte PostgreSQL-Datenbanken mit persistenten Docker-Volumes |
| Healthchecks | PostgreSQL-Healthchecks sowie Keycloak Liveness und Readiness |
| Metrics | Keycloak stellt Metriken für eine spätere Monitoring-Integration bereit |
| Protokollierung | Containerlogs können über Docker Compose eingesehen werden |
| Initialisierung | Automatische Prüfung und Vorbereitung der midPoint-Datenbank |

Die Anwendungen sind derzeit ausschließlich für den lokalen Entwicklungsbetrieb konfiguriert.

## 3. Überwachung und Fehleranalyse

Der Zustand der Anwendungen kann über die Containerstatusanzeige, Health-Endpunkte und Logs überprüft werden.

Wichtige Prüfungen:

- **Keycloak:** `/health/live`, `/health/ready` und `/metrics` über Port 9000
- **midPoint:** Erreichbarkeit und Health-Endpunkt über Port 8080
- **PostgreSQL:** Container-Healthchecks und Datenbanklogs

Bei Fehlern werden zunächst Containerstatus und Logs überprüft. Anschließend können Datenbankverbindung, Konfiguration und Anwendungsbereitschaft untersucht werden.

Ein zentrales Monitoring mit **Prometheus und Grafana** ist noch geplant.

## 4. Datenhaltung und Wiederherstellung

Die Daten von midPoint und Keycloak werden in getrennten Docker-Volumes gespeichert.

Diese Volumes bleiben bei einem normalen `docker compose down` erhalten. Sie ersetzen jedoch **kein Backup**.

Für den späteren Betrieb sind vorgesehen:

- Regelmäßige, automatisierte Datenbank-Backups
- Sicherung notwendiger Anwendungskonfigurationen
- Dokumentierte Aufbewahrungs- und Wiederherstellungsverfahren
- Regelmäßige Restore-Tests

**Status:** Eine vollständige Backup- und Restore-Strategie wurde noch nicht implementiert und nachgewiesen.

## 5. Wartung und Updates

Änderungen an Container-Images, Datenbanken und Konfigurationen sollen kontrolliert durchgeführt werden.

Vor wichtigen Updates sind die Auswirkungen auf bestehende Daten und Schnittstellen zu prüfen. Nach Änderungen müssen mindestens Containerstatus, Healthchecks und die wichtigsten Anwendungsfunktionen erneut überprüft werden.

Container-Images werden über die CI auf bekannte Sicherheitslücken untersucht.

Eine automatisierte Update- und Rollback-Strategie ist noch nicht umgesetzt.

## 6. Geplanter Cloud-Betrieb

Für den späteren Cloud-Betrieb sind folgende Technologien vorgesehen:

| Bereich | Geplante Lösung |
|---|---|
| Infrastruktur | OpenStack, Terraform und cloud-init |
| Orchestrierung | RKE2 / Kubernetes |
| Deployment | Helm und GitHub Actions |
| Umgebungen | `dev` und `staging` |
| Monitoring | Prometheus und Grafana |
| Datensicherung | Automatisierte Backups und Restore-Tests |
| Betriebssicherheit | Hardening, kontrollierte Updates und Betriebstests |

Diese Funktionen werden erst nach erfolgreicher Implementierung und Prüfung als umgesetzt dokumentiert.

## 7. Weiterführende Dokumentation

- [Entwicklung](development.md) – Installation, Start und Fehlerbehebung
- [Architektur](architecture.md) – Komponenten und Systemaufbau
- [CI/CD](ci-cd.md) – Automatisierte Tests und Veröffentlichung
- [Sicherheit](security.md) – Sicherheitsmaßnahmen und Risiken

Dieses Dokument wird erweitert, sobald zusätzliche Betriebsfunktionen tatsächlich implementiert und getestet wurden.