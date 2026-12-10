# SmartAccess

**Cloudbasiertes Self-Service-Portal für zeitlich befristete Zugriffsrechte**

Ziel ist die Entwicklung eines IAM-Self-Service-Portals, über das Benutzer Zugriffsrechte auf geschützte Bereiche beantragen, genehmigen lassen und zeitlich begrenzt erhalten können.

Die Lösung kombiniert **Evolveum midPoint** für das Identity- und Berechtigungsmanagement mit **Keycloak** als Identity Provider. Cloud-Technologien ermöglichen langfristig eine automatisierte, skalierbare Bereitstellung.


## Projektziele und Funktionsumfang

SmartAccess soll die Beantragung und Verwaltung von Zugriffsrechten vereinfachen und gleichzeitig grundlegende IAM-Sicherheitsprinzipien umsetzen.

Der geplante Funktionsumfang umfasst:

- **Drei Benutzerrollen:** Benutzer, Genehmiger und Administrator.
- **Drei geschützte Bereiche:** Zugriffe werden abhängig vom jeweiligen Bereich beantragt.
- **Zugriffsanträge:** Mit Begründung und gewünschter Gültigkeitsdauer.
- **Eine Genehmigungsstufe:** Entscheidung durch einen berechtigten Hauptgenehmiger oder Stellvertreter.
- **Zeitlich begrenzte Berechtigungen:** Automatische Aktivierung nach Genehmigung und Entziehung nach Ablauf.
- **Sicherheit und Nachvollziehbarkeit:** Role-Based Access Control (RBAC), Least Privilege, Separation of Duties, keine Selbstgenehmigung und Audit-Protokollierung.

Diese Funktionen sind das **Zielsystem** und noch nicht vollständig implementiert.

> **Projektstatus:** Die lokale IAM-Infrastruktur ist eingerichtet. Die CI-Pipeline wurde erfolgreich getestet. Die eigentlichen Zugriffsanträge, Genehmigungsprozesse und die automatische Berechtigungsverwaltung befinden sich noch in der Planung.

Weitere Informationen: [Architektur](docs/architecture.md) und [Sicherheit](docs/security.md).

## Technologieübersicht

| Bereich | Technologien | Status |
|---|---|---|
| IAM / Identity Governance | Evolveum midPoint 4.11.0 | Lokal eingerichtet |
| Identity Provider | Keycloak 26.8.2 | Lokal eingerichtet |
| Datenbanken | PostgreSQL 16 | Lokal eingerichtet |
| Containerisierung | Docker, Docker Compose | Umgesetzt |
| CI und Image-Sicherheit | GitHub Actions, Trivy | Erfolgreich getestet |
| Container Registry | GitHub Container Registry (GHCR) | Veröffentlichung vorbereitet, noch nicht nachgewiesen |
| Cloud-Infrastruktur | OpenStack, Terraform, cloud-init | Geplant |
| Container-Orchestrierung | RKE2, Kubernetes, Helm | Geplant |
| Monitoring | Prometheus, Grafana | Geplant |

## Architekturüberblick

SmartAccess besteht aus mehreren Komponenten, die schrittweise miteinander integriert werden.

**Aktuelle lokale Umgebung:**

- **midPoint:** Grundlage für die zukünftige Verwaltung von Identitäten und Berechtigungen.
- **Keycloak:** Identity Provider und vorgesehenes Zielsystem für die Berechtigungsvergabe.
- **PostgreSQL:** Zwei voneinander getrennte Datenbanken für midPoint und Keycloak.
- **Docker Compose:** Verwaltung und Betrieb der lokalen Container.
- **GitHub Actions:** Automatisierte Validierung, Image-Builds, Funktions- und Sicherheitsprüfungen.

Die automatisierte Provisionierung zwischen midPoint und Keycloak ist noch nicht implementiert.

Die zukünftige Cloud-Architektur sieht die Bereitstellung über OpenStack, Terraform, Kubernetes und Helm vor.

**Technische Details:** [Architekturdokumentation](docs/architecture.md).

## Aktueller Projektstand

SmartAccess wird in insgesamt 15 Phasen entwickelt.

**Abgeschlossen und integriert**

- **Phase 1 – Repository und Zusammenarbeit:** GitHub-Repository, Teamorganisation und Pull-Request-Workflow eingerichtet.
- **Phase 2 – midPoint und Docker Compose:** midPoint 4.11.0 mit PostgreSQL 16 lokal eingerichtet und getestet.
- **Phase 3 – Keycloak Multi-Stage-Image:** Eigenes Keycloak-Image mit separater PostgreSQL-Datenbank integriert. Build, Anmeldung, Healthchecks, Metrics und Persistenz wurden getestet.

**Technisch umgesetzt, Integration noch ausstehend**

- **Phase 4 – CI-Grundlagen:** GitHub-Actions-Pipeline für Compose-Validierung, Keycloak-Build, Smoke Tests und Trivy-Sicherheitsprüfung implementiert. Die vier Prüfjobs wurden erfolgreich ausgeführt.
- Die Veröffentlichung nach GHCR ist vorbereitet, muss aber nach der Integration in `main` noch nachgewiesen werden.

**Noch geplant**

- IAM-Datenmodell, Rollen und Berechtigungen
- Zugriffsanträge und Genehmigungsworkflows
- Automatische Provisionierung und Entziehung
- Cloud-Infrastruktur und Kubernetes
- Deployment nach `dev` und `staging`
- Monitoring, Betriebstests und End-to-End-Abnahme

Aktuelle Aufgaben und Abnahmekriterien werden in den jeweiligen GitHub-Issues verwaltet.

## Schnelleinstieg

### Voraussetzungen

- Git
- Docker Desktop mit Docker Compose
- Ausreichend Arbeitsspeicher für die lokalen Dienste

### Projekt starten

Repository klonen:

```bash
git clone https://github.com/HarrisTane/smartaccess.git
cd smartaccess/app
```

Lokale Konfiguration erstellen:

```bash
cp .env.example .env
```

In `.env` die erforderlichen Testpasswörter festlegen. Diese Datei darf nicht ins Repository übernommen werden.

Container-Images bauen und Dienste starten:

```bash
docker compose config --quiet
docker compose up --build -d
```

### Lokale Dienste

| Dienst | Adresse |
|---|---|
| midPoint | http://localhost:8080/midpoint/ |
| Keycloak Admin-Konsole | http://localhost:8081/admin/ |
| Keycloak Health | http://localhost:9000/health/ready |
| Keycloak Metrics | http://localhost:9000/metrics |

Die Adressen gelten ausschließlich für die lokale Entwicklungsumgebung.

Ausführliche Installationsanweisungen, Konfiguration, Tests und Fehlerbehebung stehen in der [Entwicklungsdokumentation](docs/development.md).

## Implementierungs-Roadmap

| Phase | Schwerpunkt | Koordination | Umsetzung | Review | Status |
|---|---|---|---|---|---|
| 01 | Repository und Zusammenarbeit | A | A | B oder C | Abgeschlossen |
| 02 | midPoint lokal mit Docker Compose | A | B | C | Abgeschlossen |
| 03 | Eigenes Multi-Stage-Image | C | A | B | Abgeschlossen |
| 04 | CI-Grundlagen mit GitHub Actions | A | C | B | Technisch getestet, Integration offen |
| 05 | Terraform und cloud-init | B | A | C | Geplant |
| 06 | RKE2-Kubernetes-Cluster | C | B | A | Geplant |
| 07 | Helm und Cloud-Deployment | A | C | B | Geplant |
| 08 | IAM-Datenmodell und Rollen | B | A | C | Geplant |
| 09 | Zugriffsanträge und Genehmigungen | C | B | A | Geplant |
| 10 | Keycloak-Provisionierung und Ablauf | A | C | B | Geplant |
| 11 | CI/CD vervollständigen (dev und staging) | B | A | C | Geplant |
| 12 | Prometheus und Grafana | C | B | A | Geplant |
| 13 | Sicherheit und Betriebstests | A | C | B | Geplant |
| 14 | End-to-End-Abnahme | B | A | C | Geplant |
| 15 | Dokumentation und Abgabe | C | B | A | Geplant |

Die Aufgabenverteilung und Review-Verantwortlichkeiten stehen in [Team und Zusammenarbeit](docs/team.md).

## Repository-Struktur

```text
smartaccess/
├── .github/       # GitHub Actions und Zusammenarbeit
├── app/           # Anwendungen und Docker Compose
├── docs/          # Zentrale technische Dokumentation
├── infra/         # Geplante Cloud-Infrastruktur
├── k8s/           # Geplante Kubernetes-Konfiguration
└── README.md      # Projektüberblick und Einstieg
```

## Dokumentation

Die Hauptdokumentation vermittelt den Projektüberblick. Ausführliche technische Informationen sind zentral unter `docs/` organisiert.

| Dokument | Beschreibung |
|---|---|
| [Dokumentationsübersicht](docs/README.md) | Einstieg in alle technischen Dokumente |
| [Architektur](docs/architecture.md) | Komponenten und Systemarchitektur |
| [Entwicklung](docs/development.md) | Installation, Konfiguration und lokale Tests |
| [CI/CD](docs/ci-cd.md) | GitHub Actions, automatisierte Tests und Deployments |
| [Sicherheit](docs/security.md) | IAM-Sicherheit und Schwachstellenmanagement |
| [Betrieb](docs/operations.md) | Monitoring, Wartung und Betrieb |
| [Technische Entscheidungen](docs/decisions.md) | Architekturentscheidungen und Begründungen |
| [Team](docs/team.md) | Zusammenarbeit und Verantwortlichkeiten |

Jede Projektphase wird über GitHub-Issues und Pull Requests nachvollziehbar umgesetzt. Die zentrale Dokumentation wird bei Bedarf thematisch erweitert und aktualisiert.
