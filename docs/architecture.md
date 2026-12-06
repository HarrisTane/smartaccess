# Architektur

## Überblick
SmartAccess ist ein IAM-Self-Service-Portal für zeitlich befristete Zugriffsrechte.

## Bereits implementierte Komponenten
- Keycloak 26.8.2 als Identity Provider
- Evolveum midPoint 4.11.0 als IAM-/IGA-System
- PostgreSQL 16 mit getrennten Datenbanken
- Docker Compose für den lokalen Betrieb
- GitHub Actions für automatisierte CI-Prüfungen

## Geplante Architektur
- IAM-Datenmodell und Rollen
- Zugriffsanträge mit einer Genehmigungsstufe
- Provisionierung und automatische Entziehung
- OpenStack und Terraform
- Kubernetes und Helm

## Zusammenspiel
Die Verbindung zur automatischen Provisionierung zwischen midPoint und Keycloak ist noch nicht implementiert.

Diese Dokumentation wird mit den kommenden Architekturphasen erweitert.
