# SmartAccess

**Cloudbasiertes Self-Service-Portal für zeitlich befristete Zugriffsrechte**

SmartAccess ist ein Hochschulprojekt im Modul _Cloud Services_ der Hochschule Fulda. Ziel ist die Entwicklung eines IAM-Self-Service-Portals, über das Benutzer Zugriffsrechte beantragen, genehmigen lassen und zeitlich begrenzt erhalten können.

Die Lösung kombiniert **Evolveum midPoint** für das Identity- und Berechtigungsmanagement mit **Keycloak** als Identity Provider.

## 1. Projektziele und Funktionen

Das geplante Zielsystem umfasst:

- **Drei Benutzerrollen:** Benutzer, Genehmiger und Administrator.
- **Drei geschützte Bereiche:** IT, Finanzen und Personal.
- **Zugriffsanträge:** Mit Begründung und gewünschter Gültigkeitsdauer.
- **Einstufige Genehmigung:** Durch berechtigte Genehmiger oder Stellvertreter, ohne Selbstgenehmigung.
- **Automatische Berechtigungsvergabe und Entziehung:** Nach Genehmigung beziehungsweise Ablauf.
- **Sicherheit:** RBAC, Least Privilege, Separation of Duties und Audit-Protokollierung.

**Status:** Die fachlichen IAM-Workflows sind noch nicht implementiert.

## 2. Technologieübersicht

| Bereich                 | Technologien                              | Status                        |
| ----------------------- | ----------------------------------------- | ----------------------------- |
| Identity Provider       | Keycloak 26.8.4                           | Lokal und im Cluster            |
| Identity Governance     | Evolveum midPoint 4.11.0                  | Lokal und im Cluster            |
| Datenbanken             | PostgreSQL 16                             | Lokal und im Cluster            |
| Containerisierung       | Docker, Docker Compose, Multi-Stage-Image | Umgesetzt                     |
| CI und Image-Sicherheit | GitHub Actions, Trivy                     | Umgesetzt und getestet        |
| Container Registry      | GitHub Container Registry (GHCR)          | Veröffentlichung nachgewiesen |
| Cloud-Infrastruktur     | OpenStack, Terraform, cloud-init          | Technisch umgesetzt           |
| Orchestrierung          | RKE2 / Kubernetes                         | Umgesetzt und getestet                       |
| Deployment              | Helm                                      | Im Cluster umgesetzt          |
| Monitoring              | Prometheus, Grafana                       | Geplant                       |

## 3. Aktueller Projektstand

SmartAccess wird in **15 Phasen** entwickelt.

| Phase | Schwerpunkt                         | Status        |
| ----- | ----------------------------------- | ------------- |
| 01    | Repository und Zusammenarbeit       | Abgeschlossen |
| 02    | midPoint und Docker Compose         | Abgeschlossen |
| 03    | Keycloak Multi-Stage-Image          | Abgeschlossen |
| 04    | GitHub Actions und Trivy            | Abgeschlossen |
| 05    | Terraform und cloud-init            | Abgeschlossen |
| 06    | RKE2-Kubernetes-Cluster             | Abgeschlossen |
| 07    | Helm und Cloud-Deployment           | In Bearbeitung |
| 08    | IAM-Datenmodell und Rollen          | In Bearbeitung       |
| 09    | Zugriffsanträge und Genehmigungen   | Geplant       |
| 10    | Keycloak-Provisionierung und Ablauf | Geplant       |
| 11    | CI/CD für dev und staging           | Geplant       |
| 12    | Prometheus und Grafana              | Geplant       |
| 13    | Sicherheit und Betriebstests        | Geplant       |
| 14    | End-to-End-Abnahme                  | Geplant       |
| 15    | Dokumentation und Abgabe            | Geplant       |

### Cloud-Infrastruktur – Phase 5

Die Infrastruktur wurde im OpenStack-Projekt `CloudServ4` über Terraform bereitgestellt.

- **3 Ubuntu-24.04-VMs:** Eine Control Plane und zwei Worker.
- **Ressourcen:** Insgesamt 10 vCPU und 20 GiB RAM.
- **Netzwerk:** Privates Subnetz, Router, getrennte Security Groups und Floating IP für die Control Plane.
- **Automatisierung:** Terraform mit AWS-S3-Remote-State und cloud-init.
- **Nachweise (15.12.2026):** Alle drei VMs wurden neu bereitgestellt, sind `ACTIVE`, Terraform meldet `No changes` und die SSH-Zugänge des Teams wurden bestätigt.

**Terraform-Backend:** AWS S3 mit Versionierung und nativem State-Locking. Migration und anschließender Plan ohne Änderungen erfolgreich. Teamzugriff und langfristige AWS-Verfügbarkeit noch zu bestätigen.

### Kubernetes-Cluster – Phase 6

- **RKE2-Version:** `v1.37.3+rke2r1`.
- **Cluster:** Eine Control Plane und zwei Worker, alle `Ready`.
- **Netzwerk:** Canal und CoreDNS.
- **Administration:** kubectl über Hochschul-VPN und SSH-Tunnel mit TLS-Prüfung.
- **Datensicherung:** Lokale etcd-Snapshots.
- **Nachweise:** Cluster-Funktion, Netzwerk, Neustartverhalten, GHCR-Zugriff und Worker-Neuinstallation erfolgreich getestet.

Die unabhängige Cluster-Prüfung vom 20.12.2026 war erfolgreich.

### Helm und Cloud-Deployment – Phase 7

Stand 22.12.2026

- Bereitstellung der IAM-Anwendungen über Helm im Namespace `smartaccess`.
- Keycloak 26.8.4 mit dem geprüften GHCR-Image.
- Evolveum midPoint 4.11.0 mit nativem PostgreSQL-Repository.
- Zwei getrennte PostgreSQL-16-Instanzen.
- Persistente Datenhaltung mit dem Local Path Provisioner.
- HTTPS-Zugriff über Traefik mit aktiver Zertifikatsprüfung.
- Einschränkung der internen Kommunikation durch NetworkPolicies.
- Erfolgreiche Persistenztests nach Neustarts beider Datenbank-Pods.
- Erfolgreiche Datenbank-Backups und isolierte Wiederherstellungstests.

Die technische Bereitstellung ist erfolgt. Die unabhängige Abnahme steht noch aus.

Weitere Informationen befinden sich in der [Betriebsdokumentation](docs/operations.md).

## 4. Lokale Entwicklungsumgebung

### Voraussetzungen

- Git
- Docker und Docker Compose

### Projekt starten

```bash
git clone https://github.com/HarrisTane/smartaccess.git
cd smartaccess/app
cp .env.example .env
```

In `.env` die erforderlichen lokalen Testzugangsdaten konfigurieren.

```bash
docker compose config --quiet
docker compose up --build -d
```

### Lokale Dienste

| Dienst           | Adresse                            |
| ---------------- | ---------------------------------- |
| midPoint         | http://localhost:8080/midpoint/    |
| Keycloak Admin   | http://localhost:8081/admin/       |
| Keycloak Health  | http://localhost:9000/health/ready |
| Keycloak Metrics | http://localhost:9000/metrics      |

Diese Adressen gelten ausschließlich für die lokale Entwicklungsumgebung.

Weitere Hinweise: [Entwicklungsdokumentation](docs/development.md).

## 5. Repository-Struktur

```text
smartaccess/
├── .github/       # CI/CD und Zusammenarbeit
├── app/           # Keycloak, midPoint und Docker Compose
├── infra/         # Terraform und cloud-init
├── k8s/           # RKE2-Konfiguration und Helm-Charts
├── docs/          # Zentrale technische Dokumentation
└── README.md      # Projektübersicht
```

## 6. Dokumentation

Die technische Dokumentation wird zentral unter `docs/` gepflegt.

| Dokument                                  | Inhalt                                 |
| ----------------------------------------- | -------------------------------------- |
| [Dokumentationsübersicht](docs/README.md) | Einstieg in alle Dokumente             |
| [Architektur](docs/architecture.md)       | Komponenten und Cloud-Architektur      |
| [Entwicklung](docs/development.md)        | Lokale Umgebung und Tests              |
| [CI/CD](docs/ci-cd.md)                    | GitHub Actions und Image-Sicherheit    |
| [Betrieb](docs/operations.md)             | Terraform, SSH, Kubernetes, Wartung und Monitoring |
| [Sicherheit](docs/security.md)            | IAM-, Container- und Cloud-Sicherheit  |
| [Entscheidungen](docs/decisions.md)       | Technische Entscheidungen              |
| [Team](docs/team.md)                      | Aufgabenverteilung und Zusammenarbeit  |

Die Umsetzung wird über GitHub-Issues und Pull Requests dokumentiert. Neue Funktionen gelten erst nach erfolgreicher Prüfung und Integration als abgeschlossen.
