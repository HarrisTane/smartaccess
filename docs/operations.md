# SmartAccess – Betrieb und Wartung

## 1. Aktueller Betrieb

midPoint, Keycloak und zwei getrennte PostgreSQL-Datenbanken werden lokal über Docker Compose betrieben.

Die OpenStack-Infrastruktur mit drei Ubuntu-24.04-VMs wurde über Terraform und cloud-init bereitgestellt. Der RKE2-Kubernetes-Cluster ist eingerichtet und getestet. Helm und das Cloud-Deployment der IAM-Anwendungen sind geplant.

## 2. Voraussetzungen und Authentifizierung

- Git, Terraform >= 1.17 und < 2.0
- OpenStack CLI, AWS CLI und SSH
- Hochschul-VPN und Zugriff auf CloudServ4
- Eigene OpenStack- und S3-Zugangsdaten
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

### S3

Eigene EC2-Credentials mit einer dafür berechtigten OpenStack-Anmeldung verwalten:

```bash
openstack ec2 credentials list
```

Falls der Abruf wegen des Service-Catalog-TLS-Problems scheitert, den Cloud-Administrator kontaktieren oder bereits vorhandene eigene S3-Zugangsdaten verwenden.

macOS/Linux:

```bash
export AWS_ACCESS_KEY_ID="<ACCESS_KEY>"
export AWS_SECRET_ACCESS_KEY="<SECRET_KEY>"
```

Windows PowerShell:

```powershell
$env:AWS_ACCESS_KEY_ID="<ACCESS_KEY>"
$env:AWS_SECRET_ACCESS_KEY="<SECRET_KEY>"
```

Umgebungsvariablen gelten für die jeweilige Terminal-Sitzung und müssen bei Bedarf erneut geladen werden.

Zugangsdaten, private Schlüssel und State-Dateien dürfen nicht versioniert werden.

## 3. Terraform und Reproduzierbarkeit

Die Terraform-Konfiguration befindet sich unter `infra/`.

Vor jeder Terraform-Ausführung den Zugriff mit dem Team abstimmen.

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
terraform init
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
| Bucket | `smartaccess-cloudserv4-tfstate` |
| State-Key | `smartaccess/terraform.tfstate` |
| Region | `us-east-1` |
| Endpoint | `https://s3.private-cloud.informatik.hs-fulda.de` |
| Path-Style | Aktiviert |
| Versionierung | Aktiviert |
| Locking | Konfiguriert, nicht zuverlässig |

### State-Locking

Am 12.12.2026 schlugen zwei konkurrierende Locking-Tests mit einem isolierten Test-State fehl. Der zweite Terraform-Prozess wurde nicht blockiert. Beim Freigeben der Lockdatei trat HTTP 404 (NoSuchKey) auf.

Eine fehlerhafte Unterstützung bedingter S3-Schreiboperationen wird vermutet. Die genaue Ursache ist noch ungeklärt. Der Professor wurde informiert.

Bis zur technischen Klärung wird folgender Betriebsprozess vorgeschlagen:

- Terraform-Ausführungen vorher im Team abstimmen.
- Keine parallelen Terraform- oder State-Operationen.
- Apply und Destroy nur nach Teamfreigabe.
- Kein `-lock=false` verwenden.
- Bei Locking-Fehlern weitere Zugriffe stoppen.

Die Teamfreigabe dieser Übergangslösung steht noch aus. `use_lockfile = true` bleibt unverändert.

### State-Restore

Vorhandene State-Versionen anzeigen:

```bash
aws s3api list-object-versions --bucket smartaccess-cloudserv4-tfstate --prefix smartaccess/terraform.tfstate --endpoint-url https://s3.private-cloud.informatik.hs-fulda.de --region us-east-1
```

Wiederherstellungsverfahren:

1. Sämtliche Terraform-Ausführungen stoppen.
2. Aktuellen State geschützt sichern.
3. Geeignete frühere S3-Objektversion auswählen.
4. State und tatsächliche Infrastruktur abgleichen.
5. Ausgewählte Version nach Teamfreigabe wiederherstellen.
6. Ergebnis mit Terraform-Plan überprüfen.

Der Restore wurde am 12.12.2026 mit einem isolierten Test-State erfolgreich durchgeführt. Der abschließende Plan ergab `No changes`.

Der Test weist die State-Wiederherstellung nach, nicht die Wiederherstellung tatsächlicher VMs.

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
| Konkurrierendes State-Locking | Zweimal fehlgeschlagen |
| State-Restore | Bestanden, No changes |
| Isolierte Testressource | Erfolgreich entfernt |

Die Backend-Tests waren für einen isolierten Test-State vorgesehen. Ein Zusammenhang mit dem später festgestellten Infrastrukturverlust ist weder bestätigt noch ausgeschlossen.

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

Historische State-Versionen wurden untersucht, aber nicht wiederhergestellt. Das State-Locking-Problem aus Issue #17 bleibt offen.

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