# SmartAccess – Technische Entscheidungen

## 1. Technologieentscheidungen

| Bereich | Entscheidung | Begründung | Status |
|---|---|---|---|
| Identity Provider | Keycloak 26.8.2 statt Entra ID | Selbst hostbar und flexibel integrierbar | Lokal umgesetzt |
| IAM / IGA | Evolveum midPoint 4.11.0 | Identitäts- und Berechtigungsmanagement | Lokal eingerichtet |
| Datenbanken | PostgreSQL 16, getrennte Datenbanken | Unabhängige und persistente Datenhaltung | Lokal umgesetzt |
| Containerisierung | Docker Compose, Keycloak Multi-Stage-Image | Reproduzierbare Umgebung | Umgesetzt |
| CI und Sicherheit | GitHub Actions, Trivy | Automatisierte Builds, Tests und Sicherheitsprüfungen | Umgesetzt |
| Cloud-Infrastruktur | OpenStack, Terraform, cloud-init | Reproduzierbare Bereitstellung | Technisch umgesetzt, Abnahme offen |
| Orchestrierung | RKE2 / Kubernetes | Containerorchestrierung | Geplant |
| Deployment | Helm | Standardisierte Bereitstellung | Geplant |
| Monitoring | Prometheus, Grafana | Überwachung und Fehleranalyse | Geplant |

## 2. Infrastrukturentscheidungen – Phase 5

| Entscheidung | Begründung |
|---|---|
| Drei Ubuntu-24.04-VMs: 1 Control Plane, 2 Worker | Grundlage für RKE2 |
| 10 vCPU und 20 GiB RAM | Ressourcennutzung innerhalb der CloudServ4-Quotas |
| Privates Netzwerk, Floating IP für cp01 | Trennung interner Kommunikation und administrativen Zugangs |
| SSH über Hochschul-VPN | Beschränkung administrativer Zugriffe |
| S3-Remote-State mit Versionierung und Lockfile | Gemeinsame Terraform-Zustandsverwaltung |
| `ignore_changes = [user_data]` | Vermeidung unbeabsichtigter VM-Neuerstellung bei cloud-init-Änderungen |
| Zentrale Dokumentation unter `docs/` | Vermeidung redundanter und widersprüchlicher Dokumentation |

### Umgang mit früherer Infrastruktur

Laut Hassans Review vom 11.12.2026 stammten die früheren OpenStack-Ressourcen aus seinem Proof of Concept und wurden entfernt.

Unter dem früheren S3-Pfad `smartaccess-poc-backup/terraform/smartaccess-infra.tfstate` wurden keine State-Versionen oder Delete Marker gefunden. Eine frühere Archivierung oder Löschung des States ist dadurch nicht nachgewiesen.

Die aktuelle SmartAccess-Infrastruktur verwendet einen separaten Remote State:

- Bucket: `smartaccess-cloudserv4-tfstate`
- State-Key: `smartaccess/terraform.tfstate`
- Versionierung: aktiviert

Eine Übernahme des früheren States ist nicht vorgesehen. Die abschließende Team-Abnahme steht noch aus.

**Nachweis:** [Review – Pull Request #15](https://github.com/HarrisTane/smartaccess/pull/15#pullrequestreview-6308529737).

### Umsetzungsstatus

Die Infrastruktur wurde erfolgreich bereitgestellt, zurückgebaut und erneut aufgebaut. Unabhängige Terraform-Pläne unter Windows und macOS ergaben `No changes`.

Betriebsverfahren, Testnachweise und offene Locking- und Restore-Tests sind in [operations.md](operations.md) dokumentiert.

## 3. Beschlossene Umsetzungsreihenfolge

1. Terraform und cloud-init
2. RKE2-Kubernetes-Cluster
3. Helm und Cloud-Deployment
4. IAM-Datenmodell und Rollen
5. Zugriffsanträge und Genehmigungen
6. Keycloak-Provisionierung und automatischer Berechtigungsentzug

Anschließend folgen CI/CD-Erweiterungen, Monitoring, Sicherheitsprüfungen und End-to-End-Abnahme.

## 4. Offene Architekturentscheidungen

- Integration zwischen midPoint und Keycloak
- Umsetzung der Genehmigungs- und Provisionierungsprozesse
- Secret-Verwaltung im Kubernetes-Cluster
- Backup- und Wiederherstellungsstrategie

## 5. Weiterführende Dokumentation

- [Architektur](architecture.md)
- [Betrieb](operations.md)
- [Sicherheit](security.md)
- [CI/CD](ci-cd.md)
- [Team](team.md)