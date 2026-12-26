# SmartAccess

Cloudbasiertes Self-Service-Portal für zeitlich befristete
Zugriffsrechte – Hochschulprojekt im Modul Cloud Services
der Hochschule Fulda.

Benutzer sollen Fachberechtigungen für IT, Finanzen oder
Personal beantragen, genehmigen lassen und zeitlich
begrenzt erhalten können.

## Technologien

- IAM/IGA: Evolveum midPoint (lokal 4.11.1, Cluster 4.11.0)
- Identity Provider: Keycloak (26.8.4; lokale IAM-Neuinstallation erfolgreich getestet)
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

## Technischer Stand

- Phase 5: OpenStack-Infrastruktur mit Terraform und AWS-S3-Backend.
- Phase 6: RKE2-Cluster mit einer Control Plane und zwei Workern.
- Phase 7: Helm, persistente Datenbanken, HTTPS, NetworkPolicies
  sowie getestete Datenbank-Backups und Restore-Verfahren.
- Phase 8: IAM-Datenmodell, OIDC, MFA, RBAC, Kontenkorrelation,
  grundlegende Konten-Provisionierung und automatisierte lokale
  IAM-Initialisierung implementiert und lokal getestet.

Die Integration der Phase-8-Konfiguration in den Kubernetes-Cluster,
der abschliessende Neuinstallationstest und das Teamreview stehen aus.

Fachliche Genehmigungsprozesse und der automatische Entzug
befristeter Fachberechtigungen folgen in Phase 9 und 10.

Betriebsverfahren und Testnachweise: [Betrieb](docs/operations.md).


## Erweitertes IAM-Modell

SmartAccess umfasst vier Anwendungsrollen, drei Teams,
16 Testidentitäten, 90 Einzelberechtigungen und 15 Fachrollen.
Der geplante Workflow verwendet zwei Genehmigungsstufen,
80 Prozent Rollenoptimierung und das Vier-Augen-Prinzip.

Details: [IAM-Datenmodell](docs/iam-model.md).
