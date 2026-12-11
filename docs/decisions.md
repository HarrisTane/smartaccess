# SmartAccess – Technische Entscheidungen

## 1. Überblick

Dieses Dokument hält die wichtigsten Architektur- und Technologieentscheidungen von SmartAccess fest. Die Umsetzung erfolgt schrittweise und wird über GitHub-Issues und Pull Requests nachvollzogen.

## 2. Bestätigte Technologieentscheidungen

| Bereich | Entscheidung | Begründung | Status |
|---|---|---|---|
| Identity Provider | Keycloak 26.8.2 statt Microsoft Entra ID | Selbst hostbar und flexibel integrierbar | Lokal umgesetzt |
| IAM / IGA | Evolveum midPoint 4.11.0 | Verwaltung von Identitäten und Berechtigungen | Lokal eingerichtet |
| Datenbanken | PostgreSQL 16, getrennt für Keycloak und midPoint | Unabhängige und persistente Datenhaltung | Lokal umgesetzt |
| Containerisierung | Docker Compose, eigenes Keycloak-Multi-Stage-Image | Reproduzierbare Entwicklungsumgebung | Umgesetzt |
| CI und Sicherheit | GitHub Actions, Trivy | Automatisierte Builds, Tests und Sicherheitsprüfungen | Umgesetzt |
| Cloud-Infrastruktur | OpenStack CloudServ4, Terraform, cloud-init | Automatisierte und reproduzierbare Bereitstellung | Technisch umgesetzt, Review offen |
| Orchestrierung | RKE2 / Kubernetes | Verwaltung containerisierter Anwendungen | Geplant |
| Deployment | Helm | Standardisierte Bereitstellung der Anwendungen | Geplant |
| Monitoring | Prometheus, Grafana | Überwachung und Fehleranalyse | Geplant |

## 3. Infrastrukturentscheidungen – Phase 5

| Entscheidung | Begründung |
|---|---|
| Drei Ubuntu-24.04-VMs: 1 Control Plane, 2 Worker | Grundlage für den geplanten RKE2-Cluster |
| 10 vCPU und 20 GiB RAM | Ressourcennutzung innerhalb der CloudServ4-Quotas |
| Privates Netzwerk und Floating IP für cp01 | Trennung interner Kommunikation und administrativen Zugangs |
| SSH über Hochschul-VPN | Beschränkung administrativer Zugriffe |
| S3-Remote-State | Zentrale Terraform-Zustandsverwaltung für die Teamarbeit |
| `ignore_changes = [user_data]` | Verhindert unbeabsichtigtes Ersetzen bestehender VMs bei Änderungen an cloud-init |

**Status:** Die Infrastruktur ist bereitgestellt und Terraform meldet keine Änderungen. SSH und cloud-init wurden auf allen drei VMs erfolgreich geprüft. Die S3-Versionierung ist aktiviert; 22 State-Versionen wurden nachgewiesen. Ein regulärer Terraform-Plan mit aktiviertem Locking war erfolgreich. Der konkurrierende Locking-Test, der Restore-Test und die Team-Abnahme bleiben offen.

### Umgang mit bestehenden OpenStack-Ressourcen und Terraform-State

Vor der aktuellen Bereitstellung wurden die vorhandenen
OpenStack-Ressourcen untersucht. Bei der anschließenden Prüfung
waren keine alten projektspezifischen Ressourcen mehr vorhanden.

Für SmartAccess wurde ein eigener Terraform-Remote-State eingerichtet:

- S3-Bucket: `smartaccess-cloudserv4-tfstate`
- State-Schlüssel: `smartaccess/terraform.tfstate`
- S3-Versionierung: aktiviert

Ein erfolgreicher Terraform-Rückbau und anschließender Neuaufbau
wurden bestätigt. Dabei wurden neue IP-Adressen zugewiesen.

Der genaue Verbleib eines früheren Terraform-State und die
abschließende Teamabstimmung über dessen Behandlung sind noch
nicht dokumentiert.

## 4. Beschlossene Umsetzungsreihenfolge

Die Cloud-Plattform wird vor den fachlichen IAM-Funktionen aufgebaut:

1. Terraform und cloud-init – technisch umgesetzt, Review offen
2. RKE2-Kubernetes-Cluster
3. Helm und Cloud-Deployment
4. IAM-Datenmodell und Rollen
5. Zugriffsanträge und Genehmigungen
6. Keycloak-Provisionierung und automatischer Berechtigungsentzug

Weitere Phasen umfassen CI/CD-Erweiterungen, Monitoring, Sicherheitsprüfungen und End-to-End-Abnahme.

## 5. Offene Architekturentscheidungen

- Integration zwischen midPoint und Keycloak
- Umsetzung der Genehmigungs- und Provisionierungsprozesse
- Secret-Verwaltung im Kubernetes-Cluster
- Backup- und Wiederherstellungsstrategie

Diese Punkte werden erst nach ausdrücklicher Entscheidung als beschlossen dokumentiert.

## 6. Weiterführende Dokumentation

- [Architektur](architecture.md)
- [Betrieb](operations.md)
- [Sicherheit](security.md)
- [CI/CD](ci-cd.md)
- [Team](team.md)