# SmartAccess - Architektur

## 1. Überblick

SmartAccess ist ein cloudbasiertes IAM-Self-Service-Portal für zeitlich befristete Zugriffsrechte.

Die Architektur umfasst eine lokale Entwicklungsumgebung und eine über Terraform bereitgestellte OpenStack-Infrastruktur.

**Stand Phase 5:** Die Cloud-Infrastruktur ist technisch bereitgestellt. RKE2, Helm und die fachlichen IAM-Workflows sind noch nicht implementiert.

## 2. IAM-Komponenten

| Komponente | Aufgabe | Status |
|---|---|---|
| Keycloak 26.8.2 | Identity Provider | Lokal eingerichtet |
| Evolveum midPoint 4.11.0 | Identity Governance und Berechtigungsmanagement | Lokal eingerichtet |
| PostgreSQL 16 | Getrennte Datenbanken für Keycloak und midPoint | Lokal eingerichtet |
| Docker Compose | Lokaler Betrieb | Umgesetzt |
| GitHub Actions | Automatisierte Builds und Tests | Umgesetzt |

Die automatische Provisionierung zwischen midPoint und Keycloak ist noch nicht implementiert.

## 3. OpenStack-Infrastruktur

Die Infrastruktur wurde im Hochschulprojekt **CloudServ4** mithilfe von Terraform bereitgestellt.

| VM | Private IP | vCPU | RAM |
|---|---|---:|---:|
| smartaccess-cp01 | 10.77.0.161 | 4 | 8 GiB |
| smartaccess-worker01 | 10.77.0.208 | 4 | 8 GiB |
| smartaccess-worker02 | 10.77.0.165 | 2 | 4 GiB |
| **Gesamt** | | **10** | **20 GiB** |

Alle drei VMs verwenden Ubuntu 24.04 LTS.

### Netzwerkarchitektur

```mermaid
flowchart TB
    DEV["Entwickler über Hochschul-VPN"]
    FIP["Floating IP: 10.32.6.248"]
    S3["S3 Object Storage<br/>Terraform Remote State"]

    subgraph CLOUD["OpenStack CloudServ4"]
        ROUTER["OpenStack-Router"]

        subgraph NET["Privates Netzwerk: 10.77.0.0/24"]
            CP["Control Plane<br/>10.77.0.161"]
            W1["Worker 01<br/>10.77.0.208"]
            W2["Worker 02<br/>10.77.0.165"]
        end

        ROUTER --- CP
        ROUTER --- W1
        ROUTER --- W2
    end

    DEV -->|"SSH"| FIP
    FIP --> CP
    CP -.- W1
    CP -.- W2
    S3 -.->|"Terraform-State-Verwaltung"| CLOUD
```

Die Floating IP ermöglicht den administrativen SSH-Zugang zur Control Plane über das Hochschul-VPN. Der SSH-Zugriff auf beide Worker wurde über die Control Plane als Jump Host erfolgreich geprüft.

## 4. Infrastructure as Code

Terraform verwaltet die OpenStack-Infrastruktur, darunter:

- Drei virtuelle Maschinen und deren Netzwerkports
- Privates Netzwerk, Subnetz und Router
- Security Group und zugehörige Firewallregeln
- Floating IP für den Control-Plane-Knoten

Der Terraform-State wird in einem S3-kompatiblen Object Storage gespeichert. Das Backend wurde erfolgreich initialisiert. Die S3-Versionierung und 22 State-Versionen wurden nachgewiesen. Ein regulärer Terraform-Plan mit aktiviertem Locking war erfolgreich; ein konkurrierender Zugriff wurde noch nicht getestet.

## 5. cloud-init

Cloud-init bereitet die VMs für die spätere RKE2-Installation vor.

Auf allen drei VMs wurden SSH, Hostname, cloud-init ohne Fehler, IPv4-Forwarding und die Kernelmodule `overlay` und `br_netfilter` erfolgreich geprüft.

Eine Schema-Warnung aufgrund einer leeren SSH-Schlüsselliste wurde in der Vorlage korrigiert. Die Infrastruktur wurde zwischenzeitlich neu erstellt. Auf der aktuellen Control Plane tritt die frühere cloud-init-Warnung nicht mehr auf.

## 6. Geplante Architektur

Die weiteren Schritte umfassen:

1. RKE2-Kubernetes-Cluster mit einer Control Plane und zwei Workern
2. Helm-basierte Bereitstellung der IAM-Komponenten
3. IAM-Datenmodell, Rollen und Berechtigungen
4. Zugriffsanträge mit einstufiger Genehmigung
5. Automatische Provisionierung und Entziehung
6. Monitoring, Sicherheitsprüfungen und End-to-End-Abnahme

Diese Funktionen werden erst nach erfolgreicher Implementierung und Prüfung als umgesetzt dokumentiert.
