# SmartAccess – Technische Entscheidungen

## 1. Technologieentscheidungen

| Bereich | Entscheidung | Begründung | Status |
|---|---|---|---|
| Identity Provider | Keycloak 26.8.4 statt Entra ID | Selbst hostbar und flexibel integrierbar | Lokal und im Cluster umgesetzt |
| Keycloak-Runtime | Eclipse Temurin 21 Alpine | Schlanke Runtime und aktualisierbare Betriebssystempakete | Lokal umgesetzt und getestet |
| IAM / IGA | Evolveum midPoint (lokal 4.11.1, Cluster 4.11.0) | Identitäts- und Berechtigungsmanagement | Lokal und im Cluster eingerichtet |
| Datenbanken | PostgreSQL 16, getrennte Datenbanken | Unabhängige und persistente Datenhaltung | Lokal und im Cluster umgesetzt |
| Containerisierung | Docker Compose, Keycloak Multi-Stage-Image | Reproduzierbare Umgebung | Umgesetzt |
| CI und Sicherheit | GitHub Actions, Trivy | Automatisierte Builds, Tests und Sicherheitsprüfungen | Umgesetzt |
| Cloud-Infrastruktur | OpenStack, Terraform, cloud-init | Reproduzierbare Bereitstellung | Umgesetzt |
| Orchestrierung | RKE2 / Kubernetes | Containerorchestrierung | Umgesetzt und getestet |
| Deployment | Helm 4.3.2 | Standardisierte Bereitstellung | Technisch umgesetzt |
| Monitoring | Prometheus, Grafana | Überwachung und Fehleranalyse | Geplant |

## 2. Infrastrukturentscheidungen – Phase 5

| Entscheidung | Begründung |
|---|---|
| Drei Ubuntu-24.04-VMs: 1 Control Plane, 2 Worker | Grundlage für RKE2 |
| 10 vCPU und 20 GiB RAM | Ressourcennutzung innerhalb der CloudServ4-Quotas |
| Privates Netzwerk, Floating IP für cp01 | Trennung interner Kommunikation und administrativen Zugangs |
| SSH über Hochschul-VPN | Beschränkung administrativer Zugriffe |
| AWS S3 mit Versionierung und State-Locking | Zentraler State mit technisch geprüftem Sperrmechanismus |
| `ignore_changes = [user_data]` | Vermeidung unbeabsichtigter VM-Neuerstellung |
| Zentrale Dokumentation unter `docs/` | Vermeidung redundanter Dokumentation |

### Remote Backend und State-Locking

AWS S3 wird als Terraform-Backend verwendet. Ausschlaggebend sind das zuverlässig getestete native State-Locking und die unterstützte Versionierung.

Die State-Migration wurde ohne Änderungen an der OpenStack-Infrastruktur durchgeführt.

Der gemeinsame Teamzugriff und die langfristige AWS-Verfügbarkeit stehen noch aus.

Details: [operations.md](operations.md).

### Umsetzungsstatus

Bereitstellung, Rückbau, Neuaufbau und unabhängige Terraform-Pläne unter Windows und macOS wurden erfolgreich getestet.

Betriebsverfahren, Testergebnisse und bekannte Einschränkungen sind in [operations.md](operations.md) dokumentiert.

### SSH-Korrektur – 15.12.2026

Die bisherige SSH-Freigabe auf eine einzelne VPN-IP wurde durch `10.248.0.0/19` ersetzt. Eine separate Security Group beschränkt den VPN-SSH-Zugang auf cp01. Worker bleiben intern erreichbar.

Die Infrastruktur wurde nach Feststellung fehlender Ressourcen neu bereitgestellt. Terraform meldet `No changes`. Die SSH-Zugänge aller Teammitglieder wurden bestätigt. PR #19 wurde gemergt. Die offizielle Bestätigung des VPN-Adresspools und die Ursachenklärung stehen aus.

## 3. Kubernetes-Entscheidungen – Phase 6

| Entscheidung | Begründung |
|---|---|
| RKE2 v1.37.3+rke2r1 | Einheitliche und reproduzierbare Installation |
| Eine Control Plane mit embedded etcd | Begrenzte Infrastrukturressourcen, keine Hochverfügbarkeit |
| Canal als CNI | Internes Kubernetes-Netzwerk |
| CoreDNS | Interne Namensauflösung |
| kubectl über SSH-Tunnel und VPN | Keine zusätzliche externe API-Freigabe |
| Kurzlebige Bootstrap-Tokens | Begrenzung der Gültigkeit von Beitrittszugängen |
| Lokale etcd-Snapshots | Sicherung des Cluster-Zustands |
| Traefik vorerst beibehalten | Entscheidung über die weitere Verwendung in Phase 7 |

### Storage-Entscheidung

Für Phase 7 wurde der Local Path Provisioner ausgewählt.

PostgreSQL wird auf worker01 mit der StorageClass `smartaccess-local` und der Reclaim-Policy `Retain` betrieben. Regelmäßige Datenbank-Backups sind erforderlich, da die Daten an den jeweiligen Node gebunden bleiben.

OpenStack Cinder CSI bleibt eine mögliche Ausbaustufe. Die Funktionsfähigkeit wurde noch nicht getestet. Das verfügbare Kontingent beträgt 20 Datenträger und 500 GB.

Die StorageClass und der Local Path Provisioner wurden am 22.12.2026 installiert und erfolgreich getestet.

### Bekannte Einschränkungen

- Keine Hochverfügbarkeit der Control Plane.
- Neuinstallation der Control Plane nicht praktisch getestet.
- etcd-Restore noch nicht praktisch getestet.
- Lokale Snapshots schützen nicht vor einem Verlust der VM-Systemplatte.
- Die Ressourcennutzung wurde im laufenden Betrieb geprüft. Lasttests stehen noch aus.

Architektur und Betriebsverfahren sind in [architecture.md](architecture.md) und [operations.md](operations.md) dokumentiert.

## 4. Helm und Cloud-Deployment – Phase 7

Stand 22.12.2026 – Issue #22

### Technische Entscheidungen

| Entscheidung | Begründung |
|---|---|
| Helm 4.3.2 | Reproduzierbare Bereitstellung und versionierte Konfiguration |
| Eigene Helm-Charts | Kontrolle über Konfiguration, Ressourcen und Sicherheitsvorgaben |
| Local Path Provisioner v0.0.37 | Lokale Persistenz innerhalb der verfügbaren Infrastruktur |
| StorageClass mit Retain | Schutz vor automatischer Löschung des Volumes beim Entfernen eines PVC |
| WaitForFirstConsumer | Berücksichtigung der Node-Zuordnung bei der Volume-Bereitstellung |
| Zwei PostgreSQL-Instanzen | Trennung der Anwendungsdaten und Datenbankberechtigungen |
| PostgreSQL und midPoint auf worker01 | Nutzung des größeren Arbeitsspeichers und lokalen Datenträgers |
| Keycloak auf worker02 | Verteilung der Anwendungslast |
| Geprüftes Keycloak-Image aus GHCR | Verwendung des durch die CI geprüften Artefakts |
| Image-Digests für Keycloak und midPoint | Eindeutige Zuordnung der eingesetzten Anwendungsimages |
| Traefik als Ingress-Controller | Nutzung der vorhandenen RKE2-Komponente |
| Projektinterne CA | Überprüfbare HTTPS-Verbindungen für die Testumgebung |
| ClusterIP-Services | Interne Erreichbarkeit ohne zusätzliche öffentliche Service-Endpunkte |
| Kubernetes NetworkPolicies | Einschränkung der eingehenden Pod-Kommunikation |
| Kubernetes Secrets | Trennung der Zugangsdaten von den Helm-Werten |
| PostgreSQL Custom Dumps | Logische Sicherung und isolierte Wiederherstellung mit pg_restore |

### Datenhaltung und Wiederherstellung

Die PostgreSQL-Datenbanken verwenden getrennte persistente Volumes.

- Keycloak PostgreSQL mit 5 GiB.
- midPoint PostgreSQL mit 10 GiB.
- midPoint Home mit 5 GiB.

Die Persistenz beider Datenbanken wurde durch kontrollierte Neustarts der StatefulSets überprüft. Die Volume-Zuordnungen und die geprüften Anwendungsdaten blieben erhalten.

Für beide Datenbanken wurden logische Backups erstellt. Die Wiederherstellung wurde in einer isolierten PostgreSQL-16-Instanz erfolgreich getestet.

### Sicherheitsentscheidungen

- Administrativer Zugriff über Hochschul-VPN und SSH-Tunnel.
- HTTPS-Terminierung durch Traefik.
- TLS-Zertifikatsprüfung mit einer projektinternen CA.
- Keine zusätzlichen externen OpenStack-Portfreigaben für die Anwendungen.
- Getrennte Datenbankbenutzer ohne administrative PostgreSQL-Rechte.
- Einschränkung des eingehenden Anwendungs- und Datenbankverkehrs durch NetworkPolicies.
- Keine Speicherung privater Schlüssel oder tatsächlicher Passwörter in den Helm-Werten.

### Bekannte Einschränkungen

- Anwendungen und Datenbanken laufen jeweils mit einer Instanz.
- Der lokale Speicher bietet keine automatische Replikation zwischen Nodes.
- Ein Ausfall von worker01 betrifft beide Datenbanken und midPoint.
- Der administrative HTTPS-Zugriff setzt einen aktiven Tunnel voraus.
- Die interne Kommunikation zwischen Traefik und den Anwendungen erfolgt über HTTP.
- Die Zertifikatsverwaltung erfolgt manuell.
- Datenbank-Backups und Restore-Tests wurden manuell durchgeführt.
- Eine automatisierte externe Datensicherung steht noch aus.
- Die vollständige Wiederherstellung der Anwendungsumgebung einschließlich midPoint Home wurde noch nicht getestet.
- Die unabhängige Prüfung und Freigabe steht noch aus.

Die Architektur und die Betriebsverfahren sind in [architecture.md](architecture.md), [operations.md](operations.md) und [security.md](security.md) dokumentiert.

## 5. Beschlossene Umsetzungsreihenfolge

1. Terraform und cloud-init
2. RKE2-Kubernetes-Cluster
3. Helm und Cloud-Deployment
4. IAM-Datenmodell und Rollen
5. Zugriffsanträge und Genehmigungen
6. Keycloak-Provisionierung und automatischer Berechtigungsentzug

Anschließend folgen CI/CD-Erweiterungen, Monitoring, Sicherheitsprüfungen und End-to-End-Abnahme.

## 6. Offene Architekturentscheidungen

- Gemeinsamer AWS-Zugriff und langfristige Backend-Verfügbarkeit
- Übertragung der lokal umgesetzten IAM-Integration in den Cluster
- Genehmigungs- und Provisionierungsprozesse
- Langfristige Secret-Verwaltung und automatische Rotation
- Automatisierung, Verschlüsselung und externe Aufbewahrung der Anwendungsbackups

## 7. Weiterführende Dokumentation

- [Architektur](architecture.md)
- [Betrieb](operations.md)
- [Sicherheit](security.md)
- [CI/CD](ci-cd.md)
- [Team](team.md)

## 8. IAM-Entscheidungen – Phase 8

| Entscheidung | Begründung |
|---|---|
| midPoint als führendes Identitätssystem | Zentrale Identity Governance |
| UUID v4 als identityId | Systemübergreifende Korrelation |
| SMARTACCESS_-Präfix | Vermeidung von Systemrollenkonflikten |
| Getrennte Anwendungs- und Fachrollen | Trennung technischer und fachlicher Berechtigungen |
| MFA für alle SmartAccess-Benutzer | Einheitlicher zusätzlicher Anmeldeschutz |
| Begrenzte ADMIN-Autorisierungen | Least Privilege |
| OpenStandia Connector 2.0.0 mit Patch | Vollständige Benutzerattribute |
| Getrennte OIDC- und Provisionierungsclients | Trennung der technischen Aufgaben |
| Lokale Secret-Injektion | Keine Client Secrets in versionierten Templates |
| Isolierte Neuinstallation | Schutz bestehender Daten und Konfigurationen |

Der Connector-Patch ersetzt an zwei Suchstellen
`briefRepresentation=true` durch `false`, damit die
benutzerdefinierte identityId bei der Kontensuche verfügbar ist.

Patch, Upstream-Revision und Build-Skript sind versioniert.
Generierte JAR-Dateien werden nicht in Git gespeichert.

Ein erneuter Connector-Build war erfolgreich.
Byteidentische Builds und die Upstream-Tests sind nicht nachgewiesen.

Der technische Wiederherstellungszugang in midPoint bleibt erhalten.
Alternative Anmeldewege sind vor der Sicherheitsabnahme zu prüfen.

## Ergaenzende IAM-Entscheidungen

| Entscheidung | Begruendung |
|---|---|
| Gemeinsame Self-Service-Basisrolle | Least Privilege und zentrale Pflege |
| Keine lokale Passwortverwaltung fuer fachliche Benutzer | Keycloak ist der Identity Provider |
| Technischer Superuser fuer lokale Anmeldewege | Administrativer Wiederherstellungszugang |
| Exakte OIDC-Redirect-URI | Vermeidung unnoetig breiter Redirect-Freigaben |
| Fachrollenzuweisung bis Phase 9 eingeschraenkt | Keine Vergabe ohne Genehmigungsworkflow |


## Erweiterung des IAM-Zielmodells

- 90 atomare Einzelberechtigungen und 15 Fachrollen.
- Vier Anwendungsrollen einschließlich MANAGER.
- Native Organisationshierarchie in midPoint.
- Rollenoptimierung ab 80 Prozent.
- Zweistufige Genehmigung mit Vier-Augen-Prinzip.
- Keine automatische Erweiterung beantragter Rechte
  ohne ausdrückliche Genehmigung.

## 9. Fachliche Entscheidungen – Phase 9

Beschlossen am 26.12.2026 – Issue #25.

### Zugriffsanträge und Gültigkeit

| ID | Regel | Entscheidung |
|---|---|---|
| R01 | Mindestgültigkeit | 1 Stunde |
| R02 | Maximalgültigkeit | 30 Tage |
| R03 | Gültigkeitsbeginn | Frühestens nach vollständiger Genehmigung |
| R04 | Verlängerung | Neuer Genehmigungsprozess |
| R05 | Doppelte Anträge | Blockieren |
| R06 | Überlappende Zuweisungen | Keine redundanten Rechte; gültige Zuweisungsquellen berücksichtigen |

### Genehmigungsworkflow

| ID | Regel | Entscheidung |
|---|---|---|
| R07 | Genehmigungsstufen | Teamleiter und anschließend Fachgenehmiger |
| R08 | Vier-Augen-Prinzip | Zwei unterschiedliche Genehmiger |
| R09 | Selbstgenehmigung | Verboten |
| R10 | Stellvertretung | Zeitlich begrenzt und ausdrücklich aktiviert |
| R11 | Fehlender Genehmiger | Antrag bleibt offen |
| R12 | Ablehnung | Pflichtbegründung |

### Rollenoptimierung

| ID | Regel | Entscheidung |
|---|---|---|
| R13 | Optimierungsschwelle | Ab 80 Prozent Rollenabdeckung |
| R14 | Zusatzrechte | Ausdrückliche Bestätigung und Genehmigung erforderlich |

### Separation of Duties

| ID | Regel | Entscheidung |
|---|---|---|
| R15 | Direkte Berechtigungen | Bei SoD-Prüfung berücksichtigen |
| R16 | Indirekte Berechtigungen | Fachrollen vollständig berücksichtigen |
| R17 | Statische SoD-Konflikte | Unvereinbare Rechte blockieren |

| ID | Bereich | Berechtigung A | Berechtigung B |
|---|---|---|---|
| S01 | IT | PERM_IT_21 | PERM_IT_30 |
| S02 | Finanzen | PERM_FIN_04 | PERM_FIN_20 |
| S03 | Personal | PERM_HR_02 | PERM_HR_30 |

### Übergeordnete IAM-Prinzipien

| ID | Prinzip |
|---|---|
| R18 | Least Privilege |
| R19 | Role-Based Access Control |
| R20 | Zeitlich begrenzter Zugriff |
| R21 | Automatischer Berechtigungsentzug |
| R22 | Vorzeitiger Widerruf |
| R23 | Auditierbarkeit |

### Ergänzende Anforderungen aus Issue #25

- Pflichtbegründung bei Zugriffsanträgen.
- Gemeinsame Beantragung mehrerer Berechtigungen.
- Keine selbstständige Beantragung von Anwendungsrollen.
- Keine unberechtigte Direktvergabe.
- Keine unberechtigte Einsicht in fremde Anträge.
- Bereichsübergreifende Anträge korrekt weiterleiten.
- MFA und bestehende RBAC-Regeln erhalten.

### Umsetzungsstatus

Die Geschäftsregeln sind fachlich beschlossen.
Die technische Umsetzung und Abnahme erfolgen in
Phase 9 beziehungsweise Phase 10.
