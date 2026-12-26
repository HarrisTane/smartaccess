# Architektur

| Komponente | Aufgabe |
|---|---|
| midPoint | Führendes Identitätssystem und Identity Governance |
| Keycloak | Authentifizierung und SSO |
| PostgreSQL | Getrennte Datenbanken |
| Docker Compose | Lokale Entwicklungsumgebung |
| OpenStack und Terraform | Cloud-Infrastruktur |
| RKE2 und Helm | Kubernetes-Zielplattform |

## Integration

- midPoint verwendet Keycloak über OIDC.
- midPoint verwaltet Keycloak-Konten über den
  OpenStandia Connector.
- Die gemeinsame identityId ermöglicht die Korrelation.

Details: [IAM-Datenmodell](iam-model.md).

## Cloud

Die OpenStack-Infrastruktur umfasst eine Control Plane,
zwei Worker, ein privates Netzwerk, einen Router und
Security Groups.

Terraform verwendet S3-Remote-State und cloud-init.

Betrieb: [Operations](operations.md).
