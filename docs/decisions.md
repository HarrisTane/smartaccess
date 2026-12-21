# SmartAccess – Technische Entscheidungen

## 1. Technologieentscheidungen

| Bereich | Entscheidung | Begründung | Status |
|---|---|---|---|
| Identity Provider | Keycloak 26.8.4 statt Entra ID | Selbst hostbar und flexibel integrierbar | Lokal umgesetzt |
| Keycloak-Runtime | Eclipse Temurin 21 Alpine | Schlanke Runtime und aktualisierbare Betriebssystempakete | Lokal umgesetzt und getestet |
| IAM / IGA | Evolveum midPoint 4.11.0 | Identitäts- und Berechtigungsmanagement | Lokal eingerichtet |
| Datenbanken | PostgreSQL 16, getrennte Datenbanken | Unabhängige und persistente Datenhaltung | Lokal umgesetzt |
| Containerisierung | Docker Compose, Keycloak Multi-Stage-Image | Reproduzierbare Umgebung | Umgesetzt |
| CI und Sicherheit | GitHub Actions, Trivy | Automatisierte Builds, Tests und Sicherheitsprüfungen | Umgesetzt |
| Cloud-Infrastruktur | OpenStack, Terraform, cloud-init | Reproduzierbare Bereitstellung | Technisch umgesetzt, Abnahme offen |
| Orchestrierung | RKE2 / Kubernetes | Containerorchestrierung | Umgesetzt und getestet |
| Deployment | Helm | Standardisierte Bereitstellung | Geplant |
| Monitoring | Prometheus, Grafana | Überwachung und Fehleranalyse | Geplant |

## 2. Infrastrukturentscheidungen – Phase 5

| Entscheidung | Begründung |
|---|---|
| Drei Ubuntu-24.04-VMs: 1 Control Plane, 2 Worker | Grundlage für RKE2 |
| 10 vCPU und 20 GiB RAM | Ressourcennutzung innerhalb der CloudServ4-Quotas |
| Privates Netzwerk, Floating IP für cp01 | Trennung interner Kommunikation und administrativen Zugangs |
| SSH über Hochschul-VPN | Beschränkung administrativer Zugriffe |
| S3-Remote-State mit Versionierung | Zentrale State-Verwaltung ohne zusätzliche Infrastruktur |
| `ignore_changes = [user_data]` | Vermeidung unbeabsichtigter VM-Neuerstellung |
| Zentrale Dokumentation unter `docs/` | Vermeidung redundanter Dokumentation |

### Umgang mit früherer Infrastruktur

Laut Hassans Review vom 11.12.2026 stammten die früheren OpenStack-Ressourcen aus seinem Proof of Concept und wurden entfernt.

Unter dem früheren S3-Pfad `smartaccess-poc-backup/terraform/smartaccess-infra.tfstate` wurden keine State-Versionen oder Delete Marker gefunden. Eine frühere Archivierung oder Löschung ist dadurch nicht nachgewiesen.

SmartAccess verwendet einen separaten Remote State:

- Bucket: `smartaccess-cloudserv4-tfstate`
- State-Key: `smartaccess/terraform.tfstate`
- Versionierung: aktiviert

Eine Übernahme des früheren States ist nicht vorgesehen. Die abschließende Team-Abstimmung steht aus.

**Nachweis:** [Review – Pull Request #15](https://github.com/HarrisTane/smartaccess/pull/15#pullrequestreview-6308529737).

### Remote Backend und State-Locking

Am 12.12.2026 wurde der State-Restore mit einem isolierten Test-State erfolgreich nachgewiesen. Zwei konkurrierende Locking-Tests schlugen hingegen fehl.

Das bestehende S3-Backend bleibt vorerst unverändert, da die zentrale State-Verwaltung und Versionierung funktionieren und ein Backend-Wechsel zusätzliche Komplexität verursachen würde.

Als Übergangslösung werden koordinierte, sequenzielle Terraform-Ausführungen vorgeschlagen. Die Teamfreigabe und die technische Rückmeldung des Professors stehen aus.

**Nachweis:** [Backend-Tests und Lösungsvorschlag](https://github.com/HarrisTane/smartaccess/pull/15#issuecomment-7657473160).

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

PostgreSQL soll auf worker01 mit einer eigenen StorageClass und der Reclaim-Policy `Retain` betrieben werden. Regelmäßige Datenbank-Backups sind erforderlich, da die Daten an den jeweiligen Node gebunden bleiben.

OpenStack Cinder CSI bleibt eine mögliche Ausbaustufe. Die Funktionsfähigkeit wurde noch nicht getestet. Das verfügbare Kontingent beträgt 20 Datenträger und 500 GB.

Die StorageClass und der Provisioner sind noch nicht installiert. Die Umsetzung und Prüfung erfolgen in Phase 7.

### Bekannte Einschränkungen

- Keine Hochverfügbarkeit der Control Plane.
- Neuinstallation der Control Plane nicht praktisch getestet.
- etcd-Restore noch nicht praktisch getestet.
- Lokale Snapshots schützen nicht vor einem Verlust der VM-Systemplatte.
- Ressourcenbedarf der IAM-Anwendungen noch zu prüfen.

Architektur und Betriebsverfahren sind in [architecture.md](architecture.md) und [operations.md](operations.md) dokumentiert.

## 4. Beschlossene Umsetzungsreihenfolge

1. Terraform und cloud-init
2. RKE2-Kubernetes-Cluster
3. Helm und Cloud-Deployment
4. IAM-Datenmodell und Rollen
5. Zugriffsanträge und Genehmigungen
6. Keycloak-Provisionierung und automatischer Berechtigungsentzug

Anschließend folgen CI/CD-Erweiterungen, Monitoring, Sicherheitsprüfungen und End-to-End-Abnahme.

## 5. Offene Architekturentscheidungen

- Technische Behebung des State-Locking-Problems
- Integration zwischen midPoint und Keycloak
- Genehmigungs- und Provisionierungsprozesse
- Secret-Verwaltung im Kubernetes-Cluster
- Anwendungsbackup- und Wiederherstellungsstrategie

## 6. Weiterführende Dokumentation

- [Architektur](architecture.md)
- [Betrieb](operations.md)
- [Sicherheit](security.md)
- [CI/CD](ci-cd.md)
- [Team](team.md)
