# SmartAccess – Architektur

## 1. Überblick

SmartAccess ist ein cloudbasiertes IAM-Self-Service-Portal für zeitlich befristete Zugriffsrechte.

Die Architektur umfasst eine lokale Entwicklungsumgebung und eine über Terraform bereitgestellte OpenStack-Infrastruktur.

**Stand Phase 7:** Die IAM-Anwendungen und ihre PostgreSQL-Datenbanken sind über Helm im RKE2-Cluster bereitgestellt. Die fachlichen IAM-Workflows sind noch nicht umgesetzt.

## 2. IAM-Komponenten

| Komponente | Aufgabe | Status |
|---|---|---|
| Keycloak 26.8.4 | Identity Provider | Lokal und im Cluster eingerichtet |
| Eclipse Temurin 21 Alpine | Keycloak-Runtime | Lokal getestet |
| Evolveum midPoint 4.11.0 | Identity Governance und Berechtigungsmanagement | Lokal und im Cluster eingerichtet |
| PostgreSQL 16 | Getrennte Datenbanken | Lokal und im Cluster eingerichtet |
| Docker Compose | Lokaler Betrieb | Umgesetzt |
| GitHub Actions | Builds, Tests und Image-Veröffentlichung | Umgesetzt |

Die grundlegende Konten-Provisionierung zwischen midPoint und Keycloak wurde in Phase 8 lokal implementiert und getestet. Die fachliche Berechtigungs-Provisionierung und deren zeitlicher Ablauf folgen in Phase 10.

## 3. OpenStack-Infrastruktur

Die Infrastruktur wurde im Hochschulprojekt **CloudServ4** mithilfe von Terraform bereitgestellt.

| VM | Private IP | vCPU | RAM |
|---|---|---:|---:|
| smartaccess-cp01 | 10.77.0.102 | 4 | 8 GiB |
| smartaccess-worker01 | 10.77.0.242 | 4 | 8 GiB |
| smartaccess-worker02 | 10.77.0.127 | 2 | 4 GiB |
| **Gesamt** | | **10** | **20 GiB** |

Alle drei VMs verwenden Ubuntu 24.04 LTS.

### Netzwerkarchitektur

```mermaid
flowchart TB
    DEV["Entwickler über Hochschul-VPN"]
    TF["Terraform"]
    FIP["Floating IP: 10.32.6.176"]
    S3["AWS S3 – Remote State"]

    subgraph CLOUD["OpenStack CloudServ4"]
        ROUTER["OpenStack-Router"]

        subgraph NET["Privates Netzwerk: 10.77.0.0/24"]
            CP["Control Plane – 10.77.0.102"]
            W1["Worker 01 – 10.77.0.242"]
            W2["Worker 02 – 10.77.0.127"]
        end

        ROUTER --- CP
        ROUTER --- W1
        ROUTER --- W2
    end

    DEV --> TF
    TF -->|"State-Verwaltung"| S3
    TF -->|"Ressourcenverwaltung"| CLOUD
    DEV -->|"SSH"| FIP
    FIP --> CP
    CP -.- W1
    CP -.- W2
```

Die Floating IP ermöglicht den SSH-Zugang zur Control Plane über das konfigurierte VPN-Quellnetz `10.248.0.0/19`. Die Security Group `smartaccess-vpn-ssh` ist ausschließlich cp01 zugeordnet. Beide Worker sind über die Control Plane als Jump Host erreichbar.

## 4. Infrastructure as Code

Terraform verwaltet:

- Drei virtuelle Maschinen und Netzwerkports.
- Privates Netzwerk, Subnetz und Router.
- Getrennte Security Groups für interne Kommunikation und VPN-SSH.
- Floating IP der Control Plane.

### Remote Backend

Der Terraform-State liegt in AWS S3. Die verwalteten Ressourcen verbleiben in OpenStack.

| Funktion | Status |
|---|---|
| Remote State | Migriert und geprüft |
| S3-Versionierung | Aktiviert und getestet |
| State-Locking | Konkurrierender Zugriff erfolgreich blockiert |
| State-Restore | Mit isoliertem Test-State erfolgreich |
| Terraform-Plan | No changes |

Der gemeinsame Teamzugriff und die langfristige Verfügbarkeit des AWS-Learner-Labs sind noch zu bestätigen.

Details: [operations.md](operations.md).

## 5. cloud-init

Cloud-init bereitet die VMs für die RKE2-Installation vor.

SSH und Hostnamen wurden nach dem Neuaufbau am 15.12.2026 auf allen drei VMs erfolgreich geprüft. Die cloud-init- und Kernelprüfungen waren beim vorherigen Deployment erfolgreich.

Eine frühere Schema-Warnung aufgrund einer leeren SSH-Schlüsselliste wurde in der Vorlage korrigiert.

## 6. Kubernetes-Architektur

Der RKE2-Cluster besteht aus einer Control Plane und zwei Workern.

| Komponente | Konfiguration |
|---|---|
| RKE2 | v1.37.3+rke2r1 |
| Control Plane | cp01 mit embedded etcd |
| Worker | worker01, worker02 |
| CNI | Canal |
| DNS | CoreDNS |
| Pod-CIDR | 10.42.0.0/16 |
| Service-CIDR | 10.43.0.0/16 |
| Container-Runtime | containerd |
| Ingress-Controller | Traefik |
| Ressourcenmetriken | Metrics Server |

Die drei Nodes sind betriebsbereit. Die einzelne Control Plane bietet keine Hochverfügbarkeit.

Der administrative Zugriff erfolgt über Hochschul-VPN und SSH-Tunnel zur Kubernetes-API mit aktiver TLS-Prüfung.

Die versionierten Installationsdateien befinden sich unter `k8s/rke2/`.

### Persistente Datenhaltung

Der Local Path Provisioner v0.0.37 ist im Namespace `local-path-storage` installiert. Die StorageClass `smartaccess-local` stellt lokale persistente Volumes auf worker01 bereit.

- Eigene StorageClass mit Reclaim-Policy `Retain`.
- Lokale Datenspeicherung unter `/opt/local-path-provisioner`.
- Regelmäßige Datenbank-Backups erforderlich.
- OpenStack Cinder CSI bleibt eine mögliche, noch nicht getestete Ausbaustufe.

Die Daten bleiben an worker01 gebunden. Ein vollständiger Ausfall des Datenträgers kann zu Datenverlust führen.

### Anwendungsarchitektur – Phase 7

Die Anwendungen werden im Namespace `smartaccess` betrieben.

| Komponente | Version | Node | Persistenter Speicher |
|---|---|---|---|
| Keycloak | 26.8.4 | worker02 | Externe PostgreSQL-Datenbank |
| midPoint | 4.11.0 | worker01 | 5 GiB |
| Keycloak PostgreSQL | 16 | worker01 | 5 GiB |
| midPoint PostgreSQL | 16 | worker01 | 10 GiB |

### Kommunikationswege

```mermaid
flowchart TB
    ADMIN["Administrator über Hochschul-VPN"]
    TUNNEL["SSH-Tunnel und kubectl port-forward"]
    TRAEFIK["Traefik HTTPS"]
    KC["Keycloak 26.8.4"]
    MP["midPoint 4.11.0"]
    KCDB["Keycloak PostgreSQL"]
    MPDB["midPoint PostgreSQL"]
    KCPV["PVC 5 GiB"]
    MPPV["PVC 10 GiB"]
    MPHOME["midPoint Home 5 GiB"]

    ADMIN --> TUNNEL
    TUNNEL -->|HTTPS| TRAEFIK
    TRAEFIK -->|HTTP 8080| KC
    TRAEFIK -->|HTTP 8080| MP
    KC -->|TCP 5432| KCDB
    MP -->|TCP 5432| MPDB
    KCDB --> KCPV
    MPDB --> MPPV
    MP --> MPHOME
```

### HTTPS-Zugriff

| Anwendung | Administrativer Zugang |
|---|---|
| Keycloak | `https://keycloak.smartaccess.test:18443/admin/` |
| midPoint | `https://midpoint.smartaccess.test:18443/midpoint/` |

Traefik übernimmt die TLS-Terminierung. Die Weiterleitung an die internen Anwendungsdienste erfolgt über HTTP.

Die PostgreSQL-Datenbanken sind über interne ClusterIP-Services erreichbar. NetworkPolicies beschränken den eingehenden Datenverkehr auf die jeweils zugehörige Anwendung.

### Helm-Komponenten

| Release | Namespace | Aufgabe |
|---|---|---|
| smartaccess-storage | local-path-storage | Lokale persistente Volumes |
| keycloak-db | smartaccess | Keycloak-Datenbank |
| midpoint-db | smartaccess | midPoint-Datenbank |
| keycloak | smartaccess | Identity Provider |
| midpoint | smartaccess | Identity Governance |
| network-policies | smartaccess | Netzwerkzugriff |
| smartaccess-ingress | smartaccess | HTTPS-Routing |

Die Konfigurationen und Chart-Vorlagen befinden sich unter `k8s/helm/`.

## 7. Geplante Architektur

1. IAM-Datenmodell, Rollen und Berechtigungen.
2. Zugriffsanträge mit einstufiger Genehmigung.
3. Automatische Provisionierung und Berechtigungsentzug.
4. Monitoring, Sicherheitsprüfungen und End-to-End-Abnahme.

Diese Funktionen werden erst nach erfolgreicher Implementierung und Prüfung als umgesetzt dokumentiert.

## 8. Weiterführende Dokumentation

- [Betrieb](operations.md)
- [Sicherheit](security.md)
- [CI/CD](ci-cd.md)
- [Technische Entscheidungen](decisions.md)

## 9. IAM-Integration – Phase 8

midPoint ist das führende Identitätssystem.
Keycloak übernimmt Authentifizierung, OIDC und MFA.

- Drei Anwendungsrollen: USER, APPROVER und ADMIN.
- Drei Fachrollen: ACCESS_IT, ACCESS_FINANCE und ACCESS_HR.
- Systemübergreifende Korrelation über eine UUID v4 als identityId.
- OpenStandia Keycloak Connector 2.0.0 mit versioniertem Patch.
- Getrennte OIDC- und Provisionierungsclients.
- Automatisierter Import der IAM-Konfigurationen.
- 13 synthetische Testidentitäten mit eindeutiger Kontenverknüpfung.

Die Phase-8-Implementierung wurde lokal mit midPoint 4.11.1
und Keycloak 26.8.4 erfolgreich neu installiert und getestet. Die vorherigen Cloud-Testnachweise
beziehen sich auf midPoint 4.11.0 und Keycloak 26.8.4.

Die Kompatibilität mit dem zusammengeführten Projektstand,
die Connector-Bereitstellung im Cluster und die notwendige
IAM-Kommunikation über NetworkPolicies sind noch zu prüfen.

Details: [IAM-Datenmodell](iam-model.md).
