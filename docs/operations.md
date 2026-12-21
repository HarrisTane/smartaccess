# SmartAccess – Betrieb und Wartung

## 1. Aktueller Betrieb

midPoint, Keycloak und zwei getrennte PostgreSQL-Datenbanken werden lokal über Docker Compose betrieben.

Die OpenStack-Infrastruktur mit drei Ubuntu-24.04-VMs wurde über Terraform und cloud-init bereitgestellt. Der RKE2-Kubernetes-Cluster ist eingerichtet und getestet. Helm und das Cloud-Deployment der IAM-Anwendungen sind geplant.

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
| Anwendungsbackups | Ausstehend |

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

Die Messung erfolgte ohne IAM-Anwendungen. Der tatsächliche Ressourcenbedarf der Anwendungen ist in Phase 7 zu prüfen.

Die CI-Ausführungen für Commit `39a50bb` waren erfolgreich.

Nachweise:

- [Issue #18](https://github.com/HarrisTane/smartaccess/issues/18)
- [Pull Request #20](https://github.com/HarrisTane/smartaccess/pull/20)
- [CI Pull Request](https://github.com/HarrisTane/smartaccess/actions/runs/50388349433)
- [CI Push](https://github.com/HarrisTane/smartaccess/actions/runs/50388339597)

## 11. Weiterführende Dokumentation

- [Architektur](architecture.md)
- [Entwicklung](development.md)
- [Sicherheit](security.md)
- [CI/CD](ci-cd.md)
- [Technische Entscheidungen](decisions.md)
