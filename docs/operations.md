# SmartAccess – Betrieb und Wartung

## 1. Aktueller Betrieb

midPoint, Keycloak und zwei getrennte PostgreSQL-Datenbanken werden lokal über Docker Compose betrieben.

Die OpenStack-Infrastruktur mit drei Ubuntu-24.04-VMs wurde über Terraform und cloud-init bereitgestellt. Der RKE2-Kubernetes-Cluster ist eingerichtet und getestet. Keycloak, midPoint und zwei getrennte PostgreSQL-Datenbanken sind über Helm im Kubernetes-Cluster bereitgestellt.

## 2. Voraussetzungen und Authentifizierung

- Git, Terraform >= 1.17 und < 2.0
- OpenStack CLI, AWS CLI und SSH
- Hochschul-VPN und Zugriff auf CloudServ4
- Eigene OpenStack- und AWS-Zugangsdaten
- Autorisierter SSH-Schlüssel

### OpenStack

In Horizon unter **Identity → Application Credentials** eigene Zugangsdaten erstellen und die OpenRC-Datei herunterladen.

Die Datei lokal geschützt außerhalb des Repositories speichern.

macOS/Linux:

```bash
source ~/.config/smartaccess/openrc.sh
export OS_AUTH_URL="https://private-cloud.informatik.hs-fulda.de:5000/v3/"
openstack token issue -c expires -f value
```

Windows PowerShell:

```powershell
$env:OS_AUTH_TYPE="v3applicationcredential"
$env:OS_AUTH_URL="https://private-cloud.informatik.hs-fulda.de:5000/v3/"
$env:OS_APPLICATION_CREDENTIAL_ID="<ID>"
$env:OS_APPLICATION_CREDENTIAL_SECRET="<SECRET>"
```

**Bekannte Einschränkung:** Der OpenStack Service Catalog liefert interne IP-Endpunkte, bei denen TLS-Zertifikatsfehler auftreten können. Der DNS-Endpunkt funktioniert für die Authentifizierung. Die TLS-Prüfung darf nicht deaktiviert werden.

### AWS S3

Das Terraform-Backend verwendet AWS Academy Learner Lab.

1. Learner Lab starten.
2. Unter AWS Details die temporären CLI-Zugangsdaten abrufen.
3. Ein eigenes lokales AWS-Profil konfigurieren.
4. Access Key, Secret Key und Session Token geschützt hinterlegen.

macOS/Linux:

```bash
unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN
unset AWS_ENDPOINT_URL AWS_ENDPOINT_URL_S3 AWS_ENDPOINT_URL_STS
export AWS_PROFILE=smartaccess-aws
export AWS_REGION=us-east-1
export AWS_DEFAULT_REGION=us-east-1
```

Windows PowerShell:

```powershell
Remove-Item Env:AWS_ACCESS_KEY_ID, Env:AWS_SECRET_ACCESS_KEY, Env:AWS_SESSION_TOKEN -ErrorAction SilentlyContinue
Remove-Item Env:AWS_ENDPOINT_URL, Env:AWS_ENDPOINT_URL_S3, Env:AWS_ENDPOINT_URL_STS -ErrorAction SilentlyContinue
$env:AWS_PROFILE="smartaccess-aws"
$env:AWS_REGION="us-east-1"
$env:AWS_DEFAULT_REGION="us-east-1"
```

Das Profil muss vorher mit gültigen temporären AWS-Zugangsdaten eingerichtet werden. Abgelaufene Zugangsdaten sind zu erneuern.

Zugangsdaten dürfen nicht geteilt oder versioniert werden. Der gemeinsame Teamzugriff ist noch nicht bestätigt.

## 3. Terraform und Reproduzierbarkeit

Die Terraform-Konfiguration befindet sich unter `infra/`.

Bis zur Teamfreigabe Terraform ausschließlich koordiniert über das neue AWS-Backend ausführen. Das alte Ceph-Backend darf nicht mehr für Terraform-Ausführungen verwendet werden.

Lokale Konfiguration aus `terraform.tfvars.example` erstellen.

| Variable | Ermittlung |
|---|---|
| `project_name` | `smartaccess` |
| `node_names` | `cp01`, `worker01`, `worker02` |
| `private_subnet_cidr` | `10.77.0.0/24` |
| `external_network_id` | `openstack network list --external` |
| `image_id` | `openstack server show smartaccess-cp01` |
| `node_flavor_ids` | `openstack server show <VM-NAME>` |
| `ssh_keypair_name` | `openstack server show smartaccess-cp01` |
| `dns_nameservers` | `openstack subnet show smartaccess-subnet` |
| `ssh_allowed_cidr` | `openstack security group rule list smartaccess-vpn-ssh` |
| `team_ssh_public_keys` | Abgestimmte öffentliche Team-Schlüssel |

Für die Reproduktion dieselben Werte wie bei der bestehenden Infrastruktur verwenden. Bei CLI-Endpunktproblemen können die Ressourcen auch über Horizon eingesehen werden.

```bash
cd infra
terraform init -reconfigure
terraform fmt -check
terraform validate
terraform plan -detailed-exitcode
terraform output
```

Exit Codes: 0 = keine Änderungen, 1 = Fehler, 2 = geplante Änderungen.

Für Reviews ist kein `terraform apply` notwendig.

Die Provider-Lockdatei enthält Prüfsummen für Windows, macOS und Linux.

## 4. Remote State und Wiederherstellung

| Eigenschaft | Konfiguration |
|---|---|
| Backend | AWS S3 |
| Bucket | `smartaccess-cloudserv4-terraform-state-20261221` |
| State-Key | `smartaccess/terraform.tfstate` |
| Region | `us-east-1` |
| Versionierung | Aktiviert |
| Verschlüsselung | SSE-S3 |
| Locking | `use_lockfile = true` |

### Betriebsregeln

- Terraform-Ausführungen im Team abstimmen.
- Apply und Destroy nur nach Teamfreigabe.
- State-Locking nicht deaktivieren.
- Bei Locking-Fehlern weitere Zugriffe stoppen.
- Geschützte State-Backups außerhalb des Repositories aufbewahren.

### State-Restore

Vorhandene Versionen anzeigen:

```bash
aws s3api list-object-versions --bucket smartaccess-cloudserv4-terraform-state-20261221 --prefix smartaccess/terraform.tfstate --region us-east-1
```

Wiederherstellung ausschließlich im abgestimmten Wartungsfenster:

1. Terraform-Ausführungen stoppen und aktuellen State sichern.
2. Geeignete frühere State-Version auswählen und geschützt herunterladen.
3. State-Inhalt und tatsächliche Infrastruktur abgleichen.
4. Wiederherstellung nach Teamfreigabe durchführen.
5. Ergebnis durch einen Terraform-Plan prüfen.

### Backend-Prüfung

| Prüfung | Ergebnis |
|---|---|
| Konkurrierender Zugriff | Blockiert, HTTP 412 |
| Lock-Freigabe | Erfolgreich |
| State-Versionierung und isolierter Restore | Bestanden |
| Produktive State-Migration | Ressourcen und Outputs identisch |
| Terraform-Plan nach Migration | No changes |

Die Migration erfolgte am 21.12.2026. Lineage und Seriennummer wurden beim State-Transfer neu gesetzt. Frühere gespeicherte Terraform-Pläne dürfen nicht weiterverwendet werden.

Der bisherige Ceph-State und das geschützte lokale Backup bleiben als Sicherung erhalten.

### AWS-Kostenkontrolle

Das Learner Lab besitzt ein Budget von 50 USD.

- Nur den benötigten State-Bucket dauerhaft behalten.
- Temporäre Testressourcen vollständig entfernen.
- Budget kontrollieren und nach der Arbeit End Lab verwenden.
- Produktiven State niemals im Rahmen einer Testbereinigung löschen.

Der temporäre Testbucket wurde nach erfolgreicher Prüfung gelöscht.

Gemeinsamer Teamzugriff und langfristige AWS-Verfügbarkeit sind noch zu bestätigen.

## 5. SSH und cloud-init

IP-Adressen ermitteln:

```bash
terraform output
```

Control Plane:

```bash
ssh ubuntu@<FLOATING-IP>
```

Worker über Jump Host:

```bash
ssh -J ubuntu@<FLOATING-IP> ubuntu@<WORKER-IP>
```

Voraussetzungen sind Hochschul-VPN, ein autorisierter Schlüssel und eine passende Security-Group-Regel.

### VPN-Zugang

Die externe SSH-Freigabe erfolgt ausschließlich über die Security Group `smartaccess-vpn-ssh` an cp01. Das konfigurierte Quellnetz ist `10.248.0.0/19`. Worker werden über den Jump Host erreicht.

### SSH-Schlüsselverwaltung

Wegen `ignore_changes = [user_data]` werden Änderungen an `team_ssh_public_keys` nicht automatisch auf bestehende VMs übertragen.

Bei Schlüsseländerungen müssen autorisierte Administratoren die `authorized_keys` aller drei VMs und die Terraform-Konfiguration aktualisieren sowie den Zugriff beziehungsweise dessen Entzug prüfen.

Das Löschen eines OpenStack-Keypairs allein entzieht keinen bestehenden VM-Zugang.

### cloud-init prüfen

```bash
cloud-init status --long
hostname
sysctl net.ipv4.ip_forward
lsmod
```

SSH und Hostnamen wurden nach dem Neuaufbau erfolgreich geprüft. Cloud-init, IPv4-Forwarding sowie `overlay` und `br_netfilter` wurden beim vorherigen Deployment geprüft.

## 6. Wartung und Rückbau

Vor Infrastrukturänderungen einen Terraform-Plan prüfen.

Apply und Destroy ausschließlich nach Teamfreigabe ausführen. Für reguläre Reviews ist kein Neuaufbau erforderlich.

Container-Updates werden durch Healthchecks, Funktionstests und Sicherheitsprüfungen kontrolliert.

## 7. Monitoring und Datensicherung

| Bereich | Status |
|---|---|
| Containerverwaltung | Docker Compose lokal, RKE2 in der Cloud |
| Healthchecks | midPoint, Keycloak, PostgreSQL |
| Metriken | Keycloak, Port 9000 |
| Logging | Docker Compose Logs |
| Monitoring | Kubernetes Metrics Server aktiv; Prometheus und Grafana geplant |
| Cluster-Backups | Lokale etcd-Snapshots aktiv |
| Anwendungsbackups | Manuelle PostgreSQL-Backups und isolierte Restore-Tests erfolgreich durchgeführt |

Persistente Docker-Volumes ersetzen keine Backups.

## 8. Testnachweise – Phase 5

| Prüfung | Ergebnis |
|---|---|
| Terraform apply und Rückbau | Bestanden |
| SSH und cloud-init | Bestanden |
| S3-Versionierung | Bestanden |
| Reproduktion macOS und Windows | No changes |
| Reproduktionsdauer | Windows ca. 70 Minuten; Ziel ca. 30 Minuten offen |
| CIDR-Validierung | Positiv- und Negativtest bestanden |
| Plattformübergreifende Lockdatei | Aktualisiert |
| Isolierte Testressource | Erfolgreich entfernt |


Nachweise: [Pull Request #15](https://github.com/HarrisTane/smartaccess/pull/15).

### Infrastruktur-Neuaufbau – 15.12.2026

Bei der Untersuchung eines SSH-Problems wurden ein leerer Remote State und fehlende SmartAccess-Ressourcen in CloudServ4 festgestellt. Die Ursache ist ungeklärt.

| Prüfung | Ergebnis |
|---|---|
| Terraform Apply | 20 Ressourcen erstellt |
| OpenStack-VMs | Alle drei ACTIVE |
| Terraform Plan | No changes |
| SSH cp01 | Bestanden |
| SSH Worker über Jump Host | Bestanden |
| SSH Teammitglieder | Bestanden |

Die Ursache des früheren Infrastrukturverlusts ist weiterhin ungeklärt.

## 9. Kubernetes-Betrieb – Phase 6

### Installation

Voraussetzungen sind Hochschul-VPN, SSH-Zugang, sudo und Zugriff auf die benötigten Container-Registries.

Die versionierten Dateien befinden sich unter `k8s/rke2/`:

- `install.sh`: Installation der RKE2-Version `v1.37.3+rke2r1`.
- `server.yaml`: Konfiguration der Control Plane.
- `agent.yaml`: Konfiguration der Worker.

Die Dateien aus einem aktuellen Checkout geschützt auf die jeweiligen VMs übertragen.

Auf cp01:

```bash
bash install.sh server
sudo mkdir -p /etc/rancher/rke2
sudo install -m 0600 -o root -g root server.yaml /etc/rancher/rke2/config.yaml
sudo systemctl enable --now rke2-server.service
```

Auf jedem Worker:

```bash
bash install.sh agent
sudo mkdir -p /etc/rancher/rke2
sudo install -m 0600 -o root -g root agent.yaml /etc/rancher/rke2/config.yaml
```

Für jeden Worker einen eigenen kurzlebigen Bootstrap-Token auf cp01 erzeugen und geschützt in `/etc/rancher/rke2/join-token` auf dem jeweiligen Worker ablegen (`0600`, `root:root`). Tokens nicht in Protokollen ausgeben.

Anschließend auf dem Worker:

```bash
sudo systemctl enable --now rke2-agent.service
```

Token-Verwaltung auf cp01:

```bash
sudo rke2 token create --ttl 1h --description <WORKER-NAME>
sudo rke2 token list
sudo rke2 token delete <TOKEN-ID>
```

Token-Ausgaben vertraulich behandeln und nicht in Testprotokolle übernehmen. Nach erfolgreichem Beitritt den jeweiligen Bootstrap-Token löschen.

### Cluster-Zugriff

Der administrative Zugriff erfolgt über Hochschul-VPN und SSH-Tunnel mit aktiver TLS-Zertifikatsprüfung.

Voraussetzung ist ein lokal installiertes `kubectl`.

Bei vorhandener kubeconfig zuerst den lokalen Port im Feld `server` prüfen. Für `https://127.0.0.1:16443` lautet die Weiterleitung `127.0.0.1:16443:127.0.0.1:6443`. Die Beispiele unten verwenden lokal Port `6443`. Bei einem separaten SSH-Schlüssel die passende Identität mit `-i` und `-o IdentitiesOnly=yes` auswählen. Eine funktionierende kubeconfig weiterverwenden und den Tunnel während der Sitzung offen lassen.

macOS/Linux:

```bash
mkdir -p ~/.kube
umask 077
ssh ubuntu@10.32.6.176 "sudo cat /etc/rancher/rke2/rke2.yaml" > ~/.kube/smartaccess-rke2.yaml
chmod 600 ~/.kube/smartaccess-rke2.yaml
ssh -N -L 6443:127.0.0.1:6443 ubuntu@10.32.6.176
```

In einem zweiten Terminal:

```bash
export KUBECONFIG="$HOME/.kube/smartaccess-rke2.yaml"
kubectl get nodes
```

Windows PowerShell:

```powershell
New-Item -ItemType Directory -Force $HOME\.kube | Out-Null
ssh ubuntu@10.32.6.176 "sudo cat /etc/rancher/rke2/rke2.yaml" | Out-File -Encoding ascii $HOME\.kube\smartaccess-rke2.yaml
ssh -N -L 6443:127.0.0.1:6443 ubuntu@10.32.6.176
```

In einem zweiten PowerShell-Fenster:

```powershell
$env:KUBECONFIG = "$HOME\.kube\smartaccess-rke2.yaml"
kubectl get nodes
```

Die lokale kubeconfig enthält administrative Zugangsdaten. Sie muss außerhalb des Repositories und vor fremden Zugriffen geschützt gespeichert werden. Unter Windows sind die Dateiberechtigungen entsprechend einzuschränken.

Nach der Administration den Tunnel beenden und die temporäre kubeconfig entfernen, sofern sie nicht weiterhin benötigt wird.

### Cluster-Prüfung

Auf cp01:

```bash
sudo /var/lib/rancher/rke2/bin/kubectl --kubeconfig /etc/rancher/rke2/rke2.yaml get nodes
sudo /var/lib/rancher/rke2/bin/kubectl --kubeconfig /etc/rancher/rke2/rke2.yaml get pods -n kube-system
```

Bei Startproblemen den jeweiligen RKE2-Dienst und dessen Logs mit `systemctl` und `journalctl` prüfen. Bei Netzwerkproblemen Canal, CoreDNS, Pods und Service-Endpunkte kontrollieren.

### Worker-Wiederherstellung

Die Neuinstallation von worker02 wurde am 18.12.2026 erfolgreich getestet.

Vorgehen ausschließlich im abgestimmten Wartungsfenster:

1. Betroffenen Worker kontrolliert aus dem Cluster nehmen.
2. RKE2 auf dem Worker deinstallieren.
3. Versionierte Installationsdateien erneut bereitstellen.
4. RKE2-Agent und Konfiguration wie oben installieren.
5. Kurzlebigen Bootstrap-Token bereitstellen und Agent starten.
6. Status `Ready` prüfen und Bootstrap-Token löschen.

Für das kontrollierte Entfernen eines Workers stehen `kubectl drain` und `kubectl delete node` zur Verfügung. Die Deinstallation erfolgt über `/usr/local/bin/rke2-uninstall.sh`.

Das Deinstallationsskript entfernt auch die lokale RKE2-Konfiguration. Vor einer Neuinstallation müssen vorhandene Anwendungsdaten und persistente Volumes berücksichtigt werden.

worker02 war nach etwa 2,5 Minuten wieder `Ready`. Die Neuinstallation der Control Plane wurde wegen des Risikos eines Datenverlusts nicht getestet.

### etcd-Backup und Wiederherstellung

Manuelle Snapshots können auf cp01 erstellt werden:

```bash
sudo rke2 etcd-snapshot save
```

Speicherort: `/var/lib/rancher/rke2/server/db/snapshots/`.

Die Snapshot-Dateien gehören `root:root` und besitzen den Modus `0600`.

Am 20.12.2026 wurden fünf regelmäßige Snapshots und ein manueller Abnahme-Snapshot festgestellt.

Für eine Wiederherstellung sind der passende Snapshot und der zugehörige Server-Token erforderlich. Die Wiederherstellung erfolgt im abgestimmten Wartungsfenster nach der offiziellen RKE2-Anleitung. Anschließend API, etcd und Nodes prüfen.

Ein tatsächlicher Restore wurde nicht durchgeführt. Lokale Snapshots schützen nicht vor dem Verlust des VM-Datenträgers.

Referenz: [RKE2 Backup und Restore](https://docs.rke2.io/datastore/backup_restore).

## 10. Testnachweise – Phase 6

Die Live-Tests wurden auf der am 15.12.2026 neu bereitgestellten Infrastruktur durchgeführt. Der zugehörige SSH-Fix wurde mit PR #19 in `main` integriert (`f0dda23`). Der Phase-6-Branch basierte ursprünglich auf `9bfe080`.

| Prüfung | Ergebnis | Datum |
|---|---|---|
| RKE2-Installation | Drei Nodes Ready | 16.12.2026 |
| Pod-Kommunikation, DNS und ClusterIP | Bestanden | 16.12.2026 |
| Automatischer Wiederanlauf nach VM-Neustart | Bestanden | 16.12.2026 |
| kubectl über VPN und TLS | macOS und Windows bestanden | 16.12.2026 |
| GHCR-Image-Abruf | Bestanden | 16.12.2026 |
| Manueller etcd-Snapshot | Bestanden | 16.12.2026 |
| Kurzlebige Bootstrap-Tokens | Bestanden | 17.12.2026 |
| Worker-Neuinstallation | Bestanden | 18.12.2026 |
| Unabhängige Cluster-Prüfung | Drei Nodes Ready, API und etcd gesund | 20.12.2026 |
| Canal und CoreDNS | Drei Canal-Pods, zwei CoreDNS-Pods betriebsbereit | 20.12.2026 |
| Security Groups | Vorgesehene Zugriffsregeln bestätigt | 20.12.2026 |
| kubeconfig | TLS-Prüfung nicht deaktiviert, Rechte 0600 | 20.12.2026 |
| Traefik | HostPorts 80/443, keine entsprechende externe Security-Group-Freigabe | 20.12.2026 |
| StorageClass | Noch nicht eingerichtet, vorgesehen für Phase 7 | 20.12.2026 |

### Ressourcenmessung vom 20.12.2026

| Node | CPU-Auslastung | RAM belegt | RAM-Auslastung |
|---|---:|---:|---:|
| cp01 | 8 % | 2640 MiB | 33 % |
| worker01 | 2 % | 1199 MiB | 15 % |
| worker02 | 4 % | 576 MiB | 14 % |

Freier Speicherplatz auf den Root-Dateisystemen laut Prüfung vom 16.12.2026: cp01 70 GB, worker01 71 GB und worker02 32 GB.

Die Messung erfolgte vor der Bereitstellung der IAM-Anwendungen. Die ergänzenden Ergebnisse aus Phase 7 sind im folgenden Abschnitt dokumentiert.

Die CI-Ausführungen für Commit `39a50bb` waren erfolgreich.

Nachweise:

- [Issue #18](https://github.com/HarrisTane/smartaccess/issues/18)
- [Pull Request #20](https://github.com/HarrisTane/smartaccess/pull/20)
- [CI Pull Request](https://github.com/HarrisTane/smartaccess/actions/runs/50388349433)
- [CI Push](https://github.com/HarrisTane/smartaccess/actions/runs/50388339597)

## 11. Helm und Cloud-Deployment – Phase 7

Stand 22.12.2026 – Issue #22

### 11.1 Voraussetzungen

Für die Bereitstellung werden ein funktionsfähiger RKE2-Cluster und ein administrativer Kubernetes-Zugang benötigt.

| Komponente | Getestete Version |
|---|---|
| RKE2 | v1.37.3+rke2r1 |
| Helm | 4.3.2 |
| kubectl | 1.36.1 |
| Local Path Provisioner | 0.0.37 |
| PostgreSQL | 16 |
| Keycloak | 26.8.4 |
| midPoint | 4.11.0 |
| Traefik | 3.7.19 laut Helm-Release |

Die folgenden Beispiele beziehen sich auf macOS und werden im Hauptverzeichnis des Repositories ausgeführt.

Der Hochschul-VPN-Zugang und der SSH-Tunnel zur Kubernetes-API müssen entsprechend Abschnitt 9 eingerichtet sein.

Voraussetzungen prüfen:

    export KUBECONFIG="$HOME/.kube/smartaccess-rke2.yaml"
    kubectl get nodes -o wide
    helm version
    kubectl version --client
    helm list -A

Alle drei Kubernetes-Nodes müssen den Status `Ready` aufweisen.

### 11.2 Verzeichnisstruktur

| Verzeichnis | Inhalt |
|---|---|
| `k8s/helm/local-path-provisioner/` | Konfiguration des Speicher-Provisioners |
| `k8s/helm/postgresql/` | Gemeinsames Datenbank-Chart |
| `k8s/helm/keycloak/` | Keycloak Deployment und Service |
| `k8s/helm/midpoint/` | midPoint Deployment, Initialisierung und PVC |
| `k8s/helm/network-policies/` | Einschränkung der Netzwerkkommunikation |
| `k8s/helm/ingress/` | HTTPS-Routing über Traefik |

### 11.3 Persistenten Speicher bereitstellen

Der Local Path Provisioner wird aus dem offiziellen Rancher-Repository mit einer festen Version installiert.

    STORAGE_DIR="$(mktemp -d)"
    git clone --depth 1 --branch v0.0.37 https://github.com/rancher/local-path-provisioner.git "$STORAGE_DIR/local-path-provisioner"

Verwendeter Upstream-Commit:

`49b2be8e26d6d34c9afaa21fa33108d2e82f8955`

Installation:

    helm upgrade --install smartaccess-storage "$STORAGE_DIR/local-path-provisioner/deploy/chart/local-path-provisioner" --namespace local-path-storage --create-namespace -f k8s/helm/local-path-provisioner/values.yaml

Überprüfung:

    kubectl -n local-path-storage get pods -o wide
    kubectl get storageclass smartaccess-local

| Eigenschaft | Wert |
|---|---|
| StorageClass | smartaccess-local |
| Reclaim Policy | Retain |
| Volume Binding Mode | WaitForFirstConsumer |
| allowVolumeExpansion | `true` (am 24.12.2026 beobachtet) |
| Node | smartaccess-worker01 |
| Speicherpfad | /opt/local-path-provisioner |

Die Volumes liegen auf dem lokalen Datenträger von worker01. Die Reclaim-Policy `Retain` schützt vor automatischer Löschung des PersistentVolume beim Entfernen eines PVC.

Der Ausfall des Datenträgers kann weiterhin zu Datenverlust führen. Die Erweiterung eines bestehenden Volumes wurde mit diesem Provisioner nicht getestet.

### 11.4 Namespace und Installationsreihenfolge

Für eine neue Umgebung wird der Namespace einmalig angelegt.

    kubectl create namespace smartaccess

Für eine Erstinstallation nach Abschnitt 11.3 in dieser Reihenfolge vorgehen. Die Abschnitte 11.10 und 11.11 werden vorgezogen.

1. Nach dem Anlegen des Namespace die Datenbank- und Admin-Secrets vorbereiten (11.10).
2. TLS-Zertifikate und TLS-Secret vorbereiten (11.11). Danach ins Hauptverzeichnis des Repositories zurückkehren.
3. Beide PostgreSQL-Instanzen bereitstellen und prüfen (11.5).
4. NetworkPolicies installieren (11.6).
5. Keycloak und midPoint bereitstellen (11.7 und 11.8) und den Betriebszustand prüfen (11.9).
6. Ingress einrichten (11.12), Zugriff vorbereiten (11.13) und HTTPS testen (11.14).
7. Backup, isolierten Restore und Persistenz prüfen (11.15 bis 11.17).

### 11.5 PostgreSQL bereitstellen

Für beide Anwendungen wird dasselbe Helm-Chart mit getrennten Konfigurationsdateien verwendet.

Charts validieren:

    helm lint k8s/helm/postgresql -f k8s/helm/postgresql/values-keycloak.yaml
    helm lint k8s/helm/postgresql -f k8s/helm/postgresql/values-midpoint.yaml

Keycloak-Datenbank:

    helm upgrade --install keycloak-db k8s/helm/postgresql -n smartaccess -f k8s/helm/postgresql/values-keycloak.yaml

midPoint-Datenbank:

    helm upgrade --install midpoint-db k8s/helm/postgresql -n smartaccess -f k8s/helm/postgresql/values-midpoint.yaml

Bereitstellung prüfen:

    kubectl -n smartaccess rollout status statefulset/keycloak-db --timeout=5m
    kubectl -n smartaccess rollout status statefulset/midpoint-db --timeout=5m
    kubectl -n smartaccess get pvc
    kubectl -n smartaccess get svc

| Datenbank | Benutzer | Speicher | Port |
|---|---|---|---|
| keycloak | keycloak | 5 GiB | 5432 |
| midpoint | midpoint | 10 GiB | 5432 |

Die Anwendungsbenutzer besitzen keine Superuser-, CREATEDB- oder CREATEROLE-Berechtigungen.

### 11.6 Netzwerkregeln installieren

    helm lint k8s/helm/network-policies
    helm upgrade --install network-policies k8s/helm/network-policies -n smartaccess
    kubectl -n smartaccess get networkpolicy

Die Konfiguration enthält vier NetworkPolicies für die beiden Datenbanken und Anwendungen.

### 11.7 Keycloak bereitstellen

Das verwendete Keycloak-Image stammt aus der GitHub Container Registry und wird über einen festen SHA-256-Digest referenziert.

    helm lint k8s/helm/keycloak
    helm upgrade --install keycloak k8s/helm/keycloak -n smartaccess --timeout 10m
    kubectl -n smartaccess rollout status deployment/keycloak --timeout=10m

Die Anwendung verwendet PostgreSQL, aktivierte Health Checks und Metrics sowie die konfigurierte HTTPS-Adresse.

### 11.8 midPoint bereitstellen

    helm lint k8s/helm/midpoint
    helm upgrade --install midpoint k8s/helm/midpoint -n smartaccess --timeout 15m
    kubectl -n smartaccess rollout status deployment/midpoint --timeout=15m

Drei Init-Container übernehmen die Datenbankvorbereitung.

| Init-Container | Aufgabe |
|---|---|
| check-db | Datenbankzustand prüfen |
| init-midpoint | Native Repository- und Audit-Schemata bei leerer Datenbank erstellen |
| verify-db | Vorhandensein und Version der Schemata überprüfen |

Bei midPoint 4.11.0 befinden sich die verwendeten Tabellen im PostgreSQL-Schema `midpoint`.

| Eigenschaft | Erwarteter Wert |
|---|---|
| schemaChangeNumber | 67 |
| schemaAuditChangeNumber | 16 |

Bei einer bereits initialisierten Datenbank wird die erneute Schemaerstellung übersprungen.

Bei einem Versionswechsel müssen die Schema-Prüfungen und das erforderliche Upgrade-Verfahren erneut bewertet werden.

### 11.9 Betriebszustand prüfen

    kubectl -n smartaccess get pods -o wide
    kubectl -n smartaccess get services
    kubectl -n smartaccess get pvc
    kubectl -n smartaccess get networkpolicy
    helm list -n smartaccess
    kubectl top nodes
    kubectl -n smartaccess top pods

Alle vier Anwendungs- und Datenbank-Pods müssen den Status `Running` und die Bereitschaft `1/1` erreichen.

### 11.10 Kubernetes Secrets vorbereiten

Die folgenden Schritte zur Secret-Erstellung gelten ausschließlich für eine neue Umgebung.

Bei einer bestehenden Installation werden die vorhandenen Secrets weiterverwendet.

Voraussetzungen:

- Aktiver Kubernetes-Zugang.
- Vorhandener Namespace `smartaccess`.
- Python 3 und kubectl.
- Berechtigung zur Erstellung von Secrets.

Benötigte Secrets:

| Secret | Schlüssel |
|---|---|
| keycloak-db-secret | postgres-password, password |
| midpoint-db-secret | postgres-password, password |
| keycloak-admin-secret | username, password |
| midpoint-admin-secret | password |
| smartaccess-tls | tls.crt, tls.key |

Vorhandene Secrets überprüfen:

    kubectl -n smartaccess get secrets

Für eine neue Umgebung können die Anwendungs- und Datenbankzugänge mit folgendem Python-Beispiel erzeugt werden.

    python3 -c '
    import json
    import secrets
    import string
    import subprocess

    def password():
        alphabet = string.ascii_letters + string.digits
        while True:
            value = "".join(secrets.choice(alphabet) for _ in range(32))
            if (any(c.isupper() for c in value)
                and any(c.islower() for c in value)
                and any(c.isdigit() for c in value)):
                return value

    entries = {
        "keycloak-db-secret": {
            "postgres-password": password(),
            "password": password()
        },
        "midpoint-db-secret": {
            "postgres-password": password(),
            "password": password()
        },
        "keycloak-admin-secret": {
            "username": "admin",
            "password": password()
        },
        "midpoint-admin-secret": {
            "password": password()
        }
    }

    for name in entries:
        result = subprocess.run(
            ["kubectl", "-n", "smartaccess", "get", "secret", name,
             "--ignore-not-found", "-o", "name"],
            capture_output=True, text=True, check=True
        )
        if result.stdout.strip():
            raise SystemExit("Secret bereits vorhanden: " + name)

    for name, data in entries.items():
        obj = {
            "apiVersion": "v1",
            "kind": "Secret",
            "metadata": {"name": name, "namespace": "smartaccess"},
            "type": "Opaque",
            "stringData": data
        }
        subprocess.run(
            ["kubectl", "create", "-f", "-"],
            input=json.dumps(obj), text=True, check=True
        )
    '

Die Passwörter werden unabhängig voneinander erzeugt und bei der Erstellung nicht im Terminal ausgegeben.

Die initialen Administratorpasswörter sind nach der Einrichtung über die jeweiligen Administrationsoberflächen zu ändern und sicher aufzubewahren.

#### Besonderheit bei midPoint

Das initiale Administratorpasswort muss die Standard-Passwortrichtlinie von midPoint erfüllen.

- Mindestens acht Zeichen.
- Mindestens ein Großbuchstabe.
- Mindestens ein Kleinbuchstabe.
- Mindestens eine Ziffer.

Bei einem ungültigen initialen Passwort kann die Anwendung einen erfolgreichen Health Check liefern, obwohl das Administratorkonto nicht erstellt wurde.

Die Existenz des Kontos kann überprüft werden:

    kubectl -n smartaccess exec midpoint-db-0 -- psql -U midpoint -d midpoint -c "SELECT nameorig FROM midpoint.m_user WHERE lower(nameorig) = 'administrator';"

Bei einem bereits bestehenden Administratorkonto bewirkt eine Änderung des initialen Secrets keine automatische Passwortänderung.

### 11.11 TLS-Zertifikate vorbereiten

Die Testumgebung verwendet eine projektinterne Zertifizierungsstelle.

| Eigenschaft | Konfiguration |
|---|---|
| CA-Schlüssel | RSA 4096 Bit, passwortgeschützt |
| Server-Schlüssel | RSA 3072 Bit |
| CA-Gültigkeit | 365 Tage |
| Serverzertifikat | 180 Tage |
| Signaturalgorithmus | SHA-256 mit RSA |
| Kubernetes Secret | smartaccess-tls |

Die Zertifikatserstellung erfolgt einmalig durch die zuständige Person. Andere Teammitglieder benötigen für die Zertifikatsprüfung ausschließlich das öffentliche CA-Zertifikat.

Private Schlüssel werden außerhalb des Repositories gespeichert.

#### Zertifizierungsstelle für eine neue Umgebung erstellen

Die folgenden Befehle setzen ein neues, leeres TLS-Verzeichnis voraus.

    umask 077
    mkdir -p "$HOME/.smartaccess"
    mkdir "$HOME/.smartaccess/tls" && cd "$HOME/.smartaccess/tls"

Bei einem bereits vorhandenen TLS-Verzeichnis die bestehenden Zertifikate prüfen und die Neuerstellung überspringen.

    openssl genpkey -algorithm RSA -aes-256-cbc -pkeyopt rsa_keygen_bits:4096 -out smartaccess-ca.key

    openssl req -x509 -new -key smartaccess-ca.key -sha256 -days 365 -out smartaccess-ca.crt -subj "/C=DE/O=SmartAccess/CN=SmartAccess Internal CA" -addext "basicConstraints=critical,CA:TRUE,pathlen:0" -addext "keyUsage=critical,keyCertSign,cRLSign" -addext "subjectKeyIdentifier=hash"

Die Passphrase der Zertifizierungsstelle muss getrennt vom privaten Schlüssel sicher verwahrt werden.

#### Serverzertifikat erstellen

    openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:3072 -out smartaccess-tls.key

    openssl req -new -key smartaccess-tls.key -out smartaccess-tls.csr -subj "/C=DE/O=SmartAccess/CN=keycloak.smartaccess.test"

Die Datei `smartaccess-tls.ext` enthält folgende Erweiterungen:

    basicConstraints=critical,CA:FALSE
    keyUsage=critical,digitalSignature,keyEncipherment
    extendedKeyUsage=serverAuth
    subjectKeyIdentifier=hash
    authorityKeyIdentifier=keyid,issuer
    subjectAltName=DNS:keycloak.smartaccess.test,DNS:midpoint.smartaccess.test

Serverzertifikat signieren:

    openssl x509 -req -in smartaccess-tls.csr -CA smartaccess-ca.crt -CAkey smartaccess-ca.key -CAcreateserial -out smartaccess-tls.crt -days 180 -sha256 -extfile smartaccess-tls.ext

Zertifikat und DNS-Namen überprüfen:

    openssl verify -CAfile smartaccess-ca.crt -purpose sslserver -verify_hostname keycloak.smartaccess.test smartaccess-tls.crt

    openssl verify -CAfile smartaccess-ca.crt -purpose sslserver -verify_hostname midpoint.smartaccess.test smartaccess-tls.crt

Beide Prüfungen müssen mit `OK` abgeschlossen werden.

TLS-Secret einmalig anlegen:

    kubectl -n smartaccess create secret tls smartaccess-tls --cert=smartaccess-tls.crt --key=smartaccess-tls.key

    kubectl -n smartaccess get secret smartaccess-tls

Der private CA-Schlüssel wird nicht in Kubernetes gespeichert.

Die Zertifikatslaufzeiten müssen überwacht und die Zertifikate rechtzeitig erneuert werden. Bei einer Erneuerung ist die Vertrauensstellung der Clients erneut zu prüfen.

### 11.12 Traefik Ingress bereitstellen

Nach der Zertifikatserstellung in das Hauptverzeichnis des Repositories zurückkehren.

Der vorhandene RKE2-Traefik-Controller wird weiterverwendet.

Voraussetzungen prüfen:

    kubectl get ingressclass
    kubectl -n kube-system get service rke2-traefik
    kubectl -n smartaccess get secret smartaccess-tls

Installation:

    helm lint k8s/helm/ingress

    helm upgrade --install smartaccess-ingress k8s/helm/ingress -n smartaccess

    kubectl -n smartaccess get ingress

Erwartete Ingress-Ressourcen:

| Name | Host | Backend |
|---|---|---|
| keycloak-ingress | keycloak.smartaccess.test | keycloak:8080 |
| midpoint-ingress | midpoint.smartaccess.test | midpoint:8080 |

Die TLS-Terminierung erfolgt über den Traefik-EntryPoint `websecure`.

Keycloak verwendet den vollständigen externen HTTPS-Hostname und X-Forwarded-Header. midPoint berücksichtigt die weitergeleiteten Proxy-Header.

### 11.13 Administrativer HTTPS-Zugriff

Voraussetzungen für Teammitglieder:

1. Hochschul-VPN verbinden.
2. SSH-Tunnel zur Kubernetes-API gemäß Abschnitt 9 starten.
3. Persönliche beziehungsweise autorisierte kubeconfig verwenden.
4. Öffentliches Projektzertifikat über einen vertrauenswürdigen Kanal beziehen und dessen Fingerabdruck überprüfen.
5. Lokale Namensauflösung konfigurieren.
6. Portweiterleitung zum Traefik-Service starten.

Lokale Host-Einträge unter macOS und Linux in `/etc/hosts` beziehungsweise unter Windows in der Hosts-Datei ergänzen:

    127.0.0.1 keycloak.smartaccess.test
    127.0.0.1 midpoint.smartaccess.test

Portweiterleitung starten:

    export KUBECONFIG="$HOME/.kube/smartaccess-rke2.yaml"

    kubectl -n kube-system port-forward --address 127.0.0.1 service/rke2-traefik 18443:443

Die Portweiterleitung muss während des Zugriffs aktiv bleiben.

| Anwendung | URL |
|---|---|
| Keycloak | https://keycloak.smartaccess.test:18443/admin/ |
| midPoint | https://midpoint.smartaccess.test:18443/midpoint/ |

Für den Browserzugriff muss das Projektzertifikat über die Zertifikatsverwaltung des jeweiligen Betriebssystems oder Browsers als vertrauenswürdig eingerichtet werden.

Auf dem getesteten macOS-System wurde das Serverzertifikat für SSL im persönlichen Schlüsselbund hinterlegt.

Die Zertifikatsprüfung darf nicht deaktiviert werden.

### 11.14 HTTPS-Funktionstests

Die folgenden Prüfungen verwenden das öffentliche CA-Zertifikat und setzen eine aktive Portweiterleitung voraus.

Keycloak OIDC Discovery:

    curl -fsS --noproxy '*' --cacert "$HOME/.smartaccess/tls/smartaccess-ca.crt" --resolve keycloak.smartaccess.test:18443:127.0.0.1 https://keycloak.smartaccess.test:18443/realms/master/.well-known/openid-configuration

Erwarteter Issuer:

    https://keycloak.smartaccess.test:18443/realms/master

midPoint Health Check:

    curl -fsS --noproxy '*' --cacert "$HOME/.smartaccess/tls/smartaccess-ca.crt" --resolve midpoint.smartaccess.test:18443:127.0.0.1 https://midpoint.smartaccess.test:18443/midpoint/actuator/health

Erwartetes Ergebnis:

    {"status":"UP"}

Die Anmeldung an beiden Administrationsoberflächen wurde am 22.12.2026 über HTTPS erfolgreich durchgeführt.

Nach Abschluss der Administration wird die Portweiterleitung beendet.

### 11.15 Datenbank-Backups

Für beide PostgreSQL-Datenbanken werden logische Sicherungen im PostgreSQL-Custom-Format erstellt.

Die Sicherungen werden außerhalb des Git-Repositories gespeichert.

Voraussetzungen:

- Aktiver Kubernetes-Zugang.
- Laufende PostgreSQL-Pods.
- Ausreichender lokaler Speicherplatz.
- Berechtigung für kubectl exec.

Backup-Verzeichnis mit eingeschränkten Zugriffsrechten erstellen:

    umask 077
    BACKUP_DIR="$HOME/.smartaccess/backups/$(date +%Y%m%d-%H%M%S)"
    mkdir -p "$BACKUP_DIR"
    cd "$BACKUP_DIR"

Beide Datenbanken sichern und die Lesbarkeit der Archive prüfen:

    (
      set -e
      set -o pipefail

      for app in keycloak midpoint
      do
        kubectl -n smartaccess exec "${app}-db-0" \
          -c postgresql -- \
          pg_dump -U postgres -d "$app" -Fc \
          > "${app}.dump.partial"

        test -s "${app}.dump.partial"

        kubectl -n smartaccess exec -i "${app}-db-0" \
          -c postgresql -- \
          pg_restore --file=/dev/null \
          < "${app}.dump.partial"

        mv "${app}.dump.partial" "${app}.dump"
      done

      shasum -a 256 keycloak.dump midpoint.dump > SHA256SUMS
      shasum -a 256 -c SHA256SUMS
    )

Erwartete Dateien:

| Datei | Inhalt |
|---|---|
| keycloak.dump | Logische Sicherung der Keycloak-Datenbank |
| midpoint.dump | Logische Sicherung der midPoint-Datenbank |
| SHA256SUMS | SHA-256-Prüfsummen beider Archive |

Die Sicherungsdateien enthalten sensible Informationen. Zugriff und Aufbewahrung müssen entsprechend geschützt werden.

Die Prüfsummen ermöglichen die Erkennung von Veränderungen gegenüber den gespeicherten Referenzwerten. Sie ersetzen keine Verschlüsselung.

**Windows:** Das unabhängige Review bestätigte Backup und Restore mit Git Bash und Docker Desktop. Dabei war `MSYS_NO_PATHCONV=1` gesetzt. Ob dies erforderlich ist, wurde nicht geprüft. Den Zugriff auf das Backup-Verzeichnis vor dem Export über die Windows-Dateiberechtigungen einschränken. `umask 077` allein genügt unter Windows nicht.

### 11.16 Isolierter Restore-Test

Die Wiederherstellung wird in einer separaten PostgreSQL-16-Instanz mit Docker durchgeführt.

Die produktiven Datenbanken im Kubernetes-Cluster bleiben unverändert.

Voraussetzungen:

- Docker Engine oder Docker Desktop.
- Verfügbare PostgreSQL-16-Container-Images.
- Backup-Verzeichnis mit beiden Dumps und SHA256SUMS.
- Ausführung innerhalb des zu prüfenden Backup-Verzeichnisses.

Prüfsummen validieren und temporäre Testumgebung erstellen:

    (
      set -e
      set -o pipefail

      shasum -a 256 -c SHA256SUMS

      container="smartaccess-restore-$(date +%s)"
      password="$(openssl rand -hex 32)"

      docker run -d \
        --name "$container" \
        --network none \
        --tmpfs /var/lib/postgresql/data:rw,size=1g \
        -e POSTGRES_PASSWORD="$password" \
        postgres:16-alpine

      trap 'docker rm -fv "$container" >/dev/null 2>&1 || true' EXIT

      for i in {1..60}
      do
        if docker exec "$container" \
          pg_isready -h 127.0.0.1 -U postgres >/dev/null 2>&1
        then
          break
        fi
        sleep 2
      done

      docker exec "$container" \
        pg_isready -h 127.0.0.1 -U postgres

      for app in keycloak midpoint
      do
        docker exec "$container" \
          psql -U postgres -v ON_ERROR_STOP=1 \
          -c "CREATE ROLE $app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;"

        docker exec "$container" \
          createdb -U postgres -O "$app" "$app"

        docker exec -i "$container" \
          pg_restore -U postgres \
          --exit-on-error \
          --single-transaction \
          -d "$app" < "${app}.dump"
      done

      docker exec "$container" \
        psql -U keycloak -d keycloak \
        -v ON_ERROR_STOP=1 \
        -c "SELECT count(*) AS realms FROM public.realm;"

      docker exec "$container" \
        psql -U midpoint -d midpoint \
        -v ON_ERROR_STOP=1 \
        -c "SELECT count(*) AS administrators FROM midpoint.m_user WHERE lower(nameorig) = 'administrator';"

      docker exec "$container" \
        psql -U midpoint -d midpoint \
        -v ON_ERROR_STOP=1 \
        -c "SELECT name, value FROM midpoint.m_global_metadata WHERE name IN ('schemaChangeNumber','schemaAuditChangeNumber');"
    )

Die temporäre Testinstanz wird nach Abschluss automatisch entfernt. Die ursprünglichen Sicherungsdateien bleiben erhalten.

#### Ergebnisse vom 22.12.2026

| Prüfung | Ergebnis |
|---|---|
| Keycloak-Backup | Erfolgreich, 232 KiB |
| midPoint-Backup | Erfolgreich, 828 KiB |
| SHA-256-Prüfung | Beide Archive erfolgreich geprüft |
| Keycloak-Restore | Erfolgreich |
| midPoint-Restore | Erfolgreich |
| Keycloak-Realm | 1 Realm vorhanden |
| midPoint-Administrator | 1 Administratorkonto vorhanden |
| Repository-Schema | Version 67 |
| Audit-Schema | Version 16 |

Die Wiederherstellung wurde mit PostgreSQL 16 Alpine unter Docker Desktop 29.10.2 auf macOS mit Apple Silicon durchgeführt. Das verwendete Container-Image lief unter linux/amd64.

Die erfolgreiche Wiederherstellung der Datenbanken wurde durch SQL-Abfragen bestätigt.

Eine vollständige Wiederherstellung der gesamten Anwendungsumgebung einschließlich Kubernetes Secrets, Zertifikaten und midPoint Home war nicht Bestandteil dieses Tests.

### 11.17 Persistenzprüfung

Die Persistenz der Datenbanken wurde durch kontrollierte Neustarts der jeweiligen StatefulSets überprüft.

Vor einem erneuten Test sind aktuelle Sicherungen zu erstellen. Während des Neustarts kann die betroffene Anwendung kurzzeitig nicht verfügbar sein.

Ausgangszustand erfassen:

    kubectl -n smartaccess get pods -o custom-columns='NAME:.metadata.name,UID:.metadata.uid,STATUS:.status.phase'

    kubectl -n smartaccess get pvc

Keycloak-Realm überprüfen:

    kubectl -n smartaccess exec keycloak-db-0 -- psql -U keycloak -d keycloak -c "SELECT id, name FROM public.realm;"

midPoint-Administrator überprüfen:

    kubectl -n smartaccess exec midpoint-db-0 -- psql -U midpoint -d midpoint -c "SELECT oid, nameorig FROM midpoint.m_user WHERE lower(nameorig) = 'administrator';"

Die Datenbanken werden nacheinander neu gestartet. Vor dem zweiten Neustart muss die erste Datenbank wieder betriebsbereit sein.

Keycloak-Datenbank:

    kubectl -n smartaccess rollout restart statefulset/keycloak-db
    kubectl -n smartaccess rollout status statefulset/keycloak-db --timeout=5m
    kubectl -n smartaccess wait --for=condition=Ready pod/keycloak-db-0 --timeout=3m

midPoint-Datenbank:

    kubectl -n smartaccess rollout restart statefulset/midpoint-db
    kubectl -n smartaccess rollout status statefulset/midpoint-db --timeout=5m
    kubectl -n smartaccess wait --for=condition=Ready pod/midpoint-db-0 --timeout=3m

Anschließend werden die vorherigen SQL-Abfragen sowie die Prüfung der Pod-UIDs und PVC-Zuordnungen wiederholt.

#### Abnahmekriterien

- Die UID des jeweiligen Datenbank-Pods hat sich geändert.
- Die Zuordnung zum PersistentVolume ist unverändert.
- Der Keycloak-Realm besitzt weiterhin dieselbe ID.
- Das midPoint-Administratorkonto besitzt weiterhin dieselbe OID.
- Beide Datenbanken sind wieder betriebsbereit.
- Die Anwendungen erreichen erneut den Status Ready.

#### Ergebnisse vom 22.12.2026

| Prüfung | Keycloak | midPoint |
|---|---|---|
| Datenbank-Pod neu erstellt | Erfolgreich | Erfolgreich |
| Pod-UID geändert | Ja | Ja |
| PersistentVolume unverändert | Ja | Ja |
| Geprüfte Objekt-ID unverändert | Ja | Ja |
| Datenbank erreichbar | Ja | Ja |
| Anwendung Ready | Ja | Ja |

Zusätzlich wurde die Persistenz der StorageClass mit einem separaten Test-PVC überprüft. Ein Writer-Pod schrieb Testdaten, die von einem anschließend erstellten Reader-Pod erfolgreich gelesen wurden.

Die temporären Testressourcen wurden anschließend entfernt.

### 11.18 Fehlerdiagnose

#### Allgemeine Überprüfung

    kubectl -n smartaccess get pods -o wide
    kubectl -n smartaccess get events --sort-by='.metadata.creationTimestamp'
    kubectl -n smartaccess get pvc
    kubectl -n smartaccess get ingress
    kubectl -n smartaccess get networkpolicy
    helm list -n smartaccess

#### midPoint Init-Container

    kubectl -n smartaccess logs deployment/midpoint -c check-db --tail=40
    kubectl -n smartaccess logs deployment/midpoint -c init-midpoint --tail=60
    kubectl -n smartaccess logs deployment/midpoint -c verify-db --tail=40

#### Bekannte Fehler aus der Implementierung

| Fehlerbild | Ursache | Behebung |
|---|---|---|
| Init:CrashLoopBackOff bei verify-db | Falsches PostgreSQL-Schema | Tabellen im Schema midpoint prüfen |
| midPoint-Login trotz Health-Status UP nicht möglich | Initiales Passwort erfüllt die Passwortrichtlinie nicht | Richtlinienkonformes Passwort bei der Initialisierung verwenden |
| kubectl verbindet sich mit localhost:8080 | Fehlende kubeconfig im neuen Terminal | KUBECONFIG korrekt setzen |
| Falscher Keycloak-Issuer | Veraltete lokale Hostname-Konfiguration | Externe HTTPS-Adresse konfigurieren |
| Zertifikatsprüfung schlägt fehl | Fehlende Vertrauensstellung oder falscher DNS-Name | Zertifikat und DNS-Zuordnung überprüfen |

Protokolle sind vor der Weitergabe auf Passwörter, Tokens und andere sensible Informationen zu prüfen.

## 12. Testnachweise – Phase 7

Testdatum 22.12.2026

### 12.1 Implementierungsstand

| Commit | Inhalt |
|---|---|
| `c62e237` | Local Path Provisioner und StorageClass |
| `474c4e7` | Persistente PostgreSQL-Datenbanken |
| `35dd170` | Keycloak Helm-Chart |
| `32e849b` | midPoint Helm-Chart und Schema-Initialisierung |
| `79b079c` | Datenbank-NetworkPolicies |
| `3b9c070` | HTTPS, Traefik und Anwendungs-NetworkPolicies |

### 12.2 Funktionstests

| Prüfung | Ergebnis |
|---|---|
| Helm-Chart-Validierung | Erfolgreich |
| Kubernetes Server Dry Run | Erfolgreich |
| Local Path Provisioner | Erfolgreich |
| StorageClass und PVC-Bindung | Erfolgreich |
| Getrennte Datenbankbenutzer | Erfolgreich |
| Keycloak-Datenbankverbindung | Erfolgreich |
| midPoint Repository und Audit | Erfolgreich |
| Keycloak Health und Metrics | Erfolgreich |
| midPoint Health | Erfolgreich |
| Keycloak OIDC Discovery | Erfolgreich |
| Keycloak-Admin-Anmeldung über HTTPS | Erfolgreich |
| midPoint-Admin-Anmeldung über HTTPS | Erfolgreich |
| TLS-Zertifikatsprüfung beider DNS-Namen | Erfolgreich |
| Datenbankzugriff der zugehörigen Anwendung | Erfolgreich |
| Anwendungsübergreifender Datenbankzugriff | Timeout wie erwartet |
| Nicht autorisierter Pod zu Keycloak | Timeout wie erwartet |
| Nicht autorisierter Pod zu midPoint | Timeout wie erwartet |
| Nicht autorisierter Pod zu Keycloak PostgreSQL | Timeout wie erwartet |
| Nicht autorisierter Pod zu midPoint PostgreSQL | Timeout wie erwartet |
| DNS-Auflösung aller vier Services | Erfolgreich |
| Entfernung des temporären Test-Pods | Erfolgreich |
| Datenbank-Persistenz nach Pod-Neustart | Erfolgreich |
| Datenbank-Backups | Erfolgreich |
| Isolierter Datenbank-Restore | Erfolgreich |

#### Ergänzende Prüfungen vom 24.12.2026

Stand `362107c`, Helm 4.3.2, kubectl 1.36.1. Die Prüfungen liefen gegen den bestehenden Cluster.

| Prüfung | Beobachtung |
|---|---|
| Betriebszustand | Alle vier Hauptcontainer meldeten `started=true` und `ready=true` bei jeweils null Neustarts. Alle drei Probe-Typen waren konfiguriert. Zum Prüfzeitpunkt waren keine Warning-Events im Namespace sichtbar. Ein Ausfall wurde nicht simuliert. |
| Persistenz | Alle drei PVCs waren gebunden, alle PVs hatten die Richtlinie `Retain`. Der Neustarttest vom 22.12. ist in Abschnitt 11.17 dokumentiert. |
| Lokale Helm-Prüfung | `helm lint` und `helm template` waren für alle sechs Release-Konfigurationen erfolgreich. |
| Server-Side Apply im Dry Run | Services, ConfigMaps, der midPoint-Home-PVC, das Keycloak-Deployment, vier NetworkPolicies und beide Ingress-Ressourcen bestanden die Prüfung. |

Beim bestehenden StatefulSet `keycloak-db` meldete der API-Server einen Konflikt mit Helm für `spec.volumeClaimTemplates`. Der Create-Dry-Run unter separaten Namen war für beide Datenbank-StatefulSets erfolgreich. Dabei ergänzte der Server unter anderem `volumeMode: Filesystem` und `status.phase: Pending` im Template. Die tatsächlichen PVCs waren gebunden.

Beim midPoint-Deployment betraf der Konflikt die CPU-Limits von `init-midpoint` und `midpoint`. Chart und Helm-Manifest enthielten `2000m`, der Cluster zeigte `2`. Mit der gleichwertigen Darstellung `2` im temporär gerenderten Manifest war der Dry Run erfolgreich.

Die Dry Runs änderten keine Cluster-Ressourcen. Ein vollständiger Neuaufbau und ein Helm-Upgrade wurden damit nicht nachgewiesen.

### 12.3 Ressourcenverbrauch

Momentaufnahme bei laufenden Anwendungen am 22.12.2026:

| Node | CPU-Auslastung | RAM-Auslastung |
|---|---:|---:|
| smartaccess-cp01 | 9 % | 33 % |
| smartaccess-worker01 | 4 % | 35 % |
| smartaccess-worker02 | 3 % | 32 % |

| Anwendung | CPU | RAM |
|---|---:|---:|
| Keycloak | 6m | 562 MiB |
| Keycloak PostgreSQL | 12m | 40 MiB |
| midPoint | 22m | 1474 MiB |
| midPoint PostgreSQL | 7m | 57 MiB |

Die Messwerte zeigen die Ressourcennutzung während der Funktionsprüfung. Eine Bewertung unter produktiver Last steht noch aus.

### 12.4 Offene Punkte und Einschränkungen

- [Unabhängiges Review vom 23.12.2026](https://github.com/HarrisTane/smartaccess/pull/24#pullrequestreview-6479139816) mit fachlicher Freigabe. Der Beitrag wurde als `COMMENTED` erfasst. Den aktuellen Freigabestatus in PR #24 prüfen.
- Automatisierte und verschlüsselte externe Datensicherung.
- Vollständige Wiederherstellung einschließlich midPoint Home und Kubernetes Secrets.
- Langfristige Verwaltung und Erneuerung der Zertifikate.
- Hochverfügbarkeit und redundante Speicherung als mögliche Erweiterungen.

## 13. Weiterführende Dokumentation

- [Architektur](architecture.md)
- [Entwicklung](development.md)
- [Sicherheit](security.md)
- [CI/CD](ci-cd.md)
- [Technische Entscheidungen](decisions.md)

## 14. Lokale IAM-Bereitstellung – Phase 8

Die lokale Initialisierung erfolgt über die Skripte
unter `app/scripts/`.

Voraussetzungen sind Docker Compose, Git, Python 3 mit lxml,
unzip und eine lokal geschützte `.env`.

Der gepatchte Connector muss vor dem ersten Containerstart
bereitgestellt werden.

Das Setup importiert Keycloak-Realm, MFA, Gruppen, Clients,
midPoint-Schema, Rollen, Testidentitäten, Ressource und
OIDC-Sicherheitsrichtlinie. Die Connector-OID wird dynamisch
ermittelt. Client Secrets werden zur Laufzeit übernommen.

Testnachweise vom 25.–26.12.2026:

| Prüfung | Ergebnis |
|---|---|
| Connector-Build | Bestanden |
| Attribut-Provisionierung | Bestanden |
| Kontoerstellung und Löschung | Bestanden |
| Deaktivierung und Reaktivierung | Bestanden |
| Isolierte Datenbankinitialisierung | Bestanden |
| Automatisierter IAM-Import | Bestanden nach Skriptkorrekturen |
| Automatische Kontenverknüpfung | 13/13 |
| Funktionale IAM-Tests | Originalinstallation bestanden |
| Wiederherstellung der Originalinstallation | Bestanden |

Der vollständige Setup-Durchlauf ohne Zwischenkorrekturen
steht nach der Synchronisation noch aus.

Die lokale Automatisierung ist noch nicht auf Kubernetes
übertragen. Bestehende Cluster-Ressourcen und Secrets dürfen
durch lokale Tests nicht verändert werden.

Details: [Entwicklung](development.md) und
[IAM-Datenmodell](iam-model.md).

## Finaler lokaler IAM-Abnahmenachweis

Testdatum: 26.12.2026

Testprojekt: `smartaccess-iam-test-final-20261226135414`

| Pruefung | Ergebnis |
|---|---|
| Keycloak-Version | 26.8.4 |
| midPoint-Version | 4.11.1 |
| Isolierte Neuinstallation | Bestanden |
| Keycloak-Initialisierung | Bestanden |
| midPoint-Initialisierung | Bestanden |
| Anwendungsrollen | 3 |
| Technische Basisrolle | 1 |
| Fachrollen | 3 |
| Eindeutige Identity IDs | 13/13 |
| Kontenverknuepfungen | 13/13 |
| Rollenverteilung | USER 2, APPROVER 9, ADMIN 2 |
| IAM-Sicherheitsaudit | 0 Pruefhinweise |
| Secret-Scan | 81 Dateien ohne erkannte Treffer |
| Git-Historienpruefung | 207 Blobs ohne erkannte Treffer |
| Wiederherstellung der Originalinstallation | Bestanden |

Erfolgsmarker:

- KEYCLOAK INIT SUCCESS
- MIDPOINT INIT SUCCESS
- IAM FUNCTIONAL TEST SUCCESS
- SMARTACCESS IAM SETUP SUCCESS
- FINAL IAM INSTALLATION SUCCESS

Der Test verwendete einen bereits gebauten Connector,
dessen ZIP-Integritaet erfolgreich geprueft wurde.

Die Testumgebung wurde anschliessend gestoppt.
Die Originalinstallation blieb erhalten und wurde
erfolgreich wieder gestartet.

Der Nachweis gilt fuer die lokale Docker-Umgebung,
nicht fuer eine vollstaendige IAM-Installation im Cluster.


## Abnahme des erweiterten IAM-Datenmodells

Testdatum: 26.12.2026

Testprojekt: smartaccess-iam-test-extended-20261226180344

| Prüfung | Ergebnis |
|---|---|
| Isolierte Neuinstallation | Bestanden |
| Einzelberechtigungen | 90/90 |
| Fachrollen | 15/15 |
| Anwendungsrollen | 4/4 |
| Organisationsobjekte | 4/4 |
| Manager-Beziehungen | 3/3 |
| Organisationsmitglieder | 11 |
| Identity IDs | 16/16 |
| Kontenverknüpfungen | 16/16 |
| Sicherheits-Audit | 0 Prüfhinweise |
| Secret-Scan | 86 Dateien ohne erkannte Treffer |
| Originalinstallation wiederhergestellt | Bestanden |

Erfolgsmarker: EXTENDED IAM MODEL SUCCESS.

Der Test bestätigt das Datenmodell und die vorhandene
IAM-Integration. Die zweistufige Genehmigung und
Rollenoptimierung sind noch nicht implementiert.
