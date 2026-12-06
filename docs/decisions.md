# SmartAccess – Technische Entscheidungen

## 1. Überblick

Dieses Dokument hält die wichtigsten Architektur- und Technologieentscheidungen von SmartAccess mit ihren Begründungen fest.

Die Entwicklungshistorie, Aufgaben und Reviews werden in GitHub-Issues und Pull Requests dokumentiert.

## 2. Bestätigte Entscheidungen

| Bereich | Entscheidung | Begründung | Status |
|---|---|---|---|
| Identity Provider | **Keycloak** statt Microsoft Entra ID | Selbst hostbar und flexibel in die geplante Cloud-Umgebung integrierbar | Umgesetzt |
| IAM-/IGA-System | **Evolveum midPoint** | Grundlage für Identitätsverwaltung, Rollen und spätere Berechtigungsprozesse | Lokal eingerichtet |
| Datenbanken | **PostgreSQL 16**, jeweils getrennt für midPoint und Keycloak | Unabhängige Datenhaltung und Verwaltung der Anwendungen | Umgesetzt |
| Lokaler Betrieb | **Docker Compose** | Reproduzierbare lokale Entwicklungsumgebung | Umgesetzt |
| Container-Image | **Eigenes Keycloak-Multi-Stage-Image** | Kontrollierter Build und gezielte Sicherheitsanpassungen | Umgesetzt |
| CI | **GitHub Actions und Trivy** | Automatisierte Builds, Tests und Sicherheitsprüfungen | Getestet |
| Cloud-Infrastruktur | **OpenStack, Terraform und cloud-init** | Automatisierte Cloud-Bereitstellung | Geplant |
| Orchestrierung | **RKE2/Kubernetes und Helm** | Containerverwaltung und standardisierte Deployments | Geplant |
| Monitoring | **Prometheus und Grafana** | Überwachung von Anwendungen und Infrastruktur | Geplant |

Die Kennzeichnung „umgesetzt“ bezieht sich auf die jeweilige technische Komponente, nicht auf die vollständige Implementierung aller IAM-Funktionen.

## 3. Noch offene Architekturentscheidungen

Im weiteren Projektverlauf sind insbesondere folgende Punkte technisch festzulegen:

- Konkrete Integration und Schnittstellen zwischen midPoint und Keycloak
- Umsetzung der Zugriffsanträge und Genehmigungsprozesse
- Technischer Mechanismus für die automatische Entziehung abgelaufener Berechtigungen
- Secret-Verwaltung, Backup und Wiederherstellung im Cloud-Betrieb

Diese Punkte werden erst nach ausdrücklicher Entscheidung als beschlossen dokumentiert.

## 4. Neue Entscheidungen dokumentieren

Bei wesentlichen Architekturänderungen ergänzen wir:

- **Entscheidung:** Was wurde festgelegt?
- **Begründung:** Warum wurde diese Lösung gewählt?
- **Alternativen:** Welche Möglichkeiten wurden geprüft?
- **Auswirkungen:** Was ändert sich für Entwicklung, Sicherheit oder Betrieb?
- **Nachweis:** Link zum zugehörigen GitHub-Issue oder Pull Request


## 5. Weiterführende Dokumentation

- [Architektur](architecture.md)
- [Entwicklung](development.md)
- [CI/CD](ci-cd.md)
- [Sicherheit](security.md)

## Beschlossene Umsetzungsreihenfolge

Die Cloud-Infrastruktur wird vor den fachlichen IAM-Funktionen
implementiert. Die Reihenfolge ist verbindlich beschlossen:

- Terraform und cloud-init
- RKE2-Kubernetes-Cluster
- Helm und Cloud-Deployment
- IAM-Datenmodell und Rollen
- Zugriffsanträge und Genehmigungen
- Keycloak-Provisionierung und Ablauf

**Begründung:** Die technische Cloud-Plattform soll zuerst
bereitstehen, damit die anschließenden IAM-Funktionen direkt
in der Zielumgebung entwickelt und integriert werden können.

Die fachlichen IAM-Anforderungen bleiben unverändert.
