# SmartAccess – Architektur

## 1. Überblick

SmartAccess ist ein cloudbasiertes IAM-Self-Service-Portal für zeitlich befristete Zugriffsrechte.

Die Architektur umfasst eine lokale Entwicklungsumgebung und eine über Terraform bereitgestellte OpenStack-Infrastruktur.

**Stand Phase 6:** Die Cloud-Infrastruktur und der RKE2-Kubernetes-Cluster sind technisch umgesetzt und getestet. Helm und die fachlichen IAM-Workflows sind noch nicht umgesetzt.

## 2. IAM-Komponenten

| Komponente | Aufgabe | Status |
|---|---|---|
| Keycloak 26.8.4 | Identity Provider | Lokal eingerichtet |
| Eclipse Temurin 21 Alpine | Keycloak-Runtime | Lokal getestet |
| Evolveum midPoint 4.11.0 | Identity Governance und Berechtigungsmanagement | Lokal eingerichtet |
| PostgreSQL 16 | Getrennte Datenbanken | Lokal eingerichtet |
| Docker Compose | Lokaler Betrieb | Umgesetzt |
| GitHub Actions | Builds, Tests und Image-Veröffentlichung | Umgesetzt |

Die automatische Provisionierung zwischen midPoint und Keycloak ist noch nicht implementiert.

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
    S3["S3 Object Storage – Remote State"]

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

Der Terraform-State liegt in einem S3-kompatiblen Object Storage der Hochschule. Dadurch sind zentrale State-Verwaltung und Versionierung ohne zusätzliche Infrastruktur möglich.

| Funktion | Status |
|---|---|
| Remote State | Erfolgreich getestet |
| S3-Versionierung | Erfolgreich getestet |
| State-Restore | Erfolgreich mit isoliertem Test-State |
| State-Locking | Konfiguriert, zwei konkurrierende Tests fehlgeschlagen |

Bis zur technischen Klärung werden ausschließlich koordinierte, sequenzielle Terraform-Ausführungen vorgeschlagen. Die Teamfreigabe steht aus.

Details und Betriebsverfahren: [operations.md](operations.md).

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

Für Phase 7 ist der Local Path Provisioner vorgesehen. PostgreSQL soll auf worker01 betrieben werden.

- Eigene StorageClass mit Reclaim-Policy `Retain`.
- Lokale Datenspeicherung unter `/opt/local-path-provisioner`.
- Regelmäßige Datenbank-Backups erforderlich.
- OpenStack Cinder CSI bleibt eine mögliche, noch nicht getestete Ausbaustufe.

Die StorageClass ist noch nicht eingerichtet. Die Daten bleiben bei lokaler Speicherung an den jeweiligen Node gebunden.

## 7. Geplante Architektur

1. Helm-basierte Bereitstellung der IAM-Komponenten.
2. IAM-Datenmodell, Rollen und Berechtigungen.
3. Zugriffsanträge mit einstufiger Genehmigung.
4. Automatische Provisionierung und Berechtigungsentzug.
5. Monitoring, Sicherheitsprüfungen und End-to-End-Abnahme.

Diese Funktionen werden erst nach erfolgreicher Implementierung und Prüfung als umgesetzt dokumentiert.

## 8. Weiterführende Dokumentation

- [Betrieb](operations.md)
- [Sicherheit](security.md)
- [CI/CD](ci-cd.md)
- [Technische Entscheidungen](decisions.md)