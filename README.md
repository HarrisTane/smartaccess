# SmartAccess

Cloudbasiertes Self-Service-Portal für zeitlich befristete
Zugriffsrechte – Hochschulprojekt im Modul Cloud Services
der Hochschule Fulda.

Benutzer sollen Fachberechtigungen für IT, Finanzen oder
Personal beantragen, genehmigen lassen und zeitlich
begrenzt erhalten können.

## Technologien

- IAM/IGA: Evolveum midPoint 4.11.1
- Identity Provider: Keycloak 26.8.2
- Datenbanken: PostgreSQL 16
- Container: Docker und Docker Compose
- CI/CD: GitHub Actions, Trivy und GHCR
- Cloud: OpenStack, Terraform und cloud-init
- Zielplattform: RKE2 und Helm
- Monitoring: Prometheus und Grafana (geplant)

## Projektphasen

| Phase | Schwerpunkt |
|---|---|
| 01 | Repository und Zusammenarbeit |
| 02 | midPoint und Docker Compose |
| 03 | Keycloak Multi-Stage-Image |
| 04 | GitHub Actions und Trivy |
| 05 | Terraform und cloud-init |
| 06 | RKE2-Kubernetes-Cluster |
| 07 | Helm und Cloud-Deployment |
| 08 | IAM-Datenmodell und Rollen |
| 09 | Zugriffsanträge und Genehmigungen |
| 10 | Berechtigungs-Provisionierung und Ablauf |
| 11 | CI/CD für dev und staging |
| 12 | Prometheus und Grafana |
| 13 | Sicherheit und Betriebstests |
| 14 | End-to-End-Abnahme |
| 15 | Dokumentation und Abgabe |

Der Bearbeitungsstand wird über GitHub-Issues und
Pull Requests gepflegt.

## Repository

- `app/`: Anwendungen und IAM-Konfiguration
- `infra/`: Terraform und cloud-init
- `k8s/`: Kubernetes und Helm
- `.github/`: CI/CD
- `docs/`: Technische Dokumentation

## Einstieg

- [Lokale Installation](docs/development.md)
- [IAM-Datenmodell](docs/iam-model.md)
- [Dokumentation](docs/README.md)
