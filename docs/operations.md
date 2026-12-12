# SmartAccess – Betrieb und Wartung

## 1. Aktueller Betrieb

midPoint, Keycloak und zwei getrennte PostgreSQL-Datenbanken werden lokal über Docker Compose betrieben. Die OpenStack-Infrastruktur mit drei Ubuntu-24.04-VMs wurde über Terraform und cloud-init bereitgestellt.

RKE2, Helm und das Cloud-Deployment der IAM-Anwendungen sind noch geplant.

## 2. Voraussetzungen

- Git, Terraform >= 1.17 und < 2.0
- OpenStack CLI, AWS CLI und SSH
- Hochschul-VPN und Zugriff auf CloudServ4
- Eigene OpenStack- und S3-Zugangsdaten
- Eigener privater SSH-Schlüssel für den VM-Zugang

### OpenStack-Zugang

In Horizon unter **Identität → Applikations-Zugangsdaten** eigene Application Credentials für CloudServ4 erstellen.

Die Zugangsdaten lokal als Umgebungsvariablen setzen.

macOS/Linux:

```bash
export OS_AUTH_TYPE=v3applicationcredential
export OS_AUTH_URL=https://private-cloud.informatik.hs-fulda.de:5000/v3/
export OS_APPLICATION_CREDENTIAL_ID="<ID>"
export OS_APPLICATION_CREDENTIAL_SECRET="<SECRET>"
```

Windows PowerShell:

```powershell
$env:OS_AUTH_TYPE="v3applicationcredential"
$env:OS_AUTH_URL="https://private-cloud.informatik.hs-fulda.de:5000/v3/"
$env:OS_APPLICATION_CREDENTIAL_ID="<ID>"
$env:OS_APPLICATION_CREDENTIAL_SECRET="<SECRET>"
```

Bei Zertifikatsproblemen das erforderliche Hochschul-CA-Zertifikat lokal konfigurieren. Die TLS-Prüfung nicht deaktivieren.

### S3-Zugang

Mit einer dafür berechtigten OpenStack-Anmeldung im Projekt CloudServ4 eigene EC2-Credentials erstellen:

```bash
openstack ec2 credentials create
```

Access Key und Secret Key lokal setzen.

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

Zugangsdaten, private Schlüssel, State-Dateien und lokale Terraform-Konfigurationen dürfen nicht versioniert werden.

## 3. Terraform und Reproduzierbarkeit

Die Terraform-Konfiguration befindet sich unter `infra/`.

```bash
cd infra
```

macOS/Linux:

```bash
cp terraform.tfvars.example terraform.tfvars
```

Windows PowerShell:

```powershell
Copy-Item terraform.tfvars.example terraform.tfvars
```

### Terraform-Variablen ermitteln

Für die Reproduktion müssen die Werte der bestehenden Infrastruktur verwendet werden.

| Variable | Ermittlung |
|---|---|
| `project_name` | `smartaccess` |
| `node_names` | `cp01`, `worker01`, `worker02` |
| `private_subnet_cidr` | `10.77.0.0/24` |
| `external_network_id` | `openstack network show ext_net` |
| `image_id` | `openstack server show smartaccess-cp01` |
| `node_flavor_ids` | `openstack server show <VM-NAME>` und `openstack flavor list` |
| `ssh_keypair_name` | `openstack server show smartaccess-cp01` |
| `dns_nameservers` | `openstack subnet show smartaccess-subnet` |
| `ssh_allowed_cidr` | `openstack security group rule list smartaccess-nodes --long` |
| `team_ssh_public_keys` | Abgestimmte öffentliche Team-Schlüssel |

Weitere verfügbare Ressourcen können mit `openstack image list`, `openstack flavor list` und `openstack keypair list` ermittelt werden.

Das vorhandene SSH-Keypair und die bestehende SSH-Freigabe für den Reproduktionsplan nicht eigenständig ändern. Abweichungen können Infrastrukturänderungen verursachen.

### Reproduktionsprüfung

```bash
terraform init
terraform fmt -check
terraform validate
terraform plan -detailed-exitcode
terraform output
```

Erwartetes Ergebnis: `No changes` (Exit Code 0).

Exit Code 1 bedeutet einen Fehler, Exit Code 2 geplante Änderungen.

Für die Reproduktionsprüfung ist kein `terraform apply` erforderlich.

## 4. Remote State und Wiederherstellung

| Eigenschaft | Konfiguration |
|---|---|
| Bucket | `smartaccess-cloudserv4-tfstate` |
| State-Key | `smartaccess/terraform.tfstate` |
| Region | `us-east-1` |
| Endpoint | `https://s3.private-cloud.informatik.hs-fulda.de` |
| Path-Style | Aktiviert |
| Versionierung | Aktiviert |
| Locking | `use_lockfile = true` |

Alle Teammitglieder verwenden denselben Remote State. Es darf kein separater State für dieselben Cloud-Ressourcen angelegt werden.

Vorhandene State-Versionen anzeigen:

```bash
aws s3api list-object-versions --bucket smartaccess-cloudserv4-tfstate --prefix smartaccess/terraform.tfstate --endpoint-url https://s3.private-cloud.informatik.hs-fulda.de --region us-east-1
```

Bei einer notwendigen Wiederherstellung:

1. Sämtliche Terraform-Vorgänge stoppen.
2. Aktuellen State geschützt sichern.
3. Geeignete Objektversion auswählen und mit der tatsächlichen Infrastruktur abgleichen.
4. State nach Teamfreigabe wiederherstellen.
5. Übereinstimmung mit `terraform plan` kontrollieren.

Ein regulärer Plan mit aktiviertem Locking war erfolgreich. Der konkurrierende Locking-Test und ein vollständiger Restore-Test stehen noch aus. Beide Tests sollen mit einem isolierten Test-State erfolgen.

## 5. SSH und cloud-init

Aktuelle IP-Adressen ermitteln:

```bash
terraform output
```

Zugang zur Control Plane:

```bash
ssh ubuntu@<FLOATING-IP>
```

Zugang zu den Workern über die Control Plane:

```bash
ssh -J ubuntu@<FLOATING-IP> ubuntu@<WORKER-IP>
```

Voraussetzungen sind Hochschul-VPN, ein autorisierter SSH-Schlüssel und eine passende Security-Group-Regel.

### SSH-Schlüsselverwaltung

Neue Team-Schlüssel werden für zukünftige VMs über `team_ssh_public_keys` konfiguriert.

Wegen `ignore_changes = [user_data]` werden Änderungen nicht automatisch auf bestehende VMs übertragen.

Bei Aufnahme oder Entzug eines Teammitglieds müssen autorisierte Administratoren:

- Die öffentlichen Schlüssel in `~ubuntu/.ssh/authorized_keys` auf allen drei VMs aktualisieren.
- Die lokale Terraform-Konfiguration für zukünftige VMs entsprechend anpassen.
- Den verbleibenden administrativen Zugang sicherstellen.
- Den erfolgreichen Zugriff beziehungsweise dessen Entzug überprüfen.

Das Löschen eines OpenStack-Keypairs allein entzieht keinen bestehenden VM-Zugang. Bereits aktive Sitzungen sind bei Bedarf gesondert zu beenden.

### cloud-init

Prüfung auf den VMs:

```bash
cloud-init status --long
hostname
sysctl net.ipv4.ip_forward
lsmod
```

SSH, Hostnamen, cloud-init, IPv4-Forwarding sowie die Kernelmodule `overlay` und `br_netfilter` wurden auf allen drei VMs erfolgreich geprüft.

## 6. Wartung und Rückbau

Vor Infrastrukturänderungen immer `terraform plan` ausführen und die Auswirkungen kontrollieren.

`terraform apply` und `terraform destroy` dürfen ausschließlich nach Teamabstimmung ausgeführt werden. Für reguläre Reviews ist kein Neuaufbau erforderlich.

Container-Updates werden über Healthchecks, Funktionstests und Sicherheitsprüfungen kontrolliert.

## 7. Monitoring und Datensicherung

| Bereich | Aktueller Stand |
|---|---|
| Containerverwaltung | Docker Compose |
| Healthchecks | midPoint, Keycloak und PostgreSQL |
| Metriken | Keycloak über Port 9000 |
| Logging | Docker Compose Logs |
| Monitoring | Prometheus und Grafana geplant |
| Anwendungsbackups | Automatisierung und Restore-Tests ausstehend |

Persistente Docker-Volumes ersetzen keine Backups.

## 8. Testnachweise – Phase 5

| Prüfung | Ergebnis |
|---|---|
| Terraform apply und Rückbau | Erfolgreich getestet |
| SSH und cloud-init | Auf allen drei VMs erfolgreich |
| S3-Versionierung | 22 Versionen am 10.12.2026 nachgewiesen |
| Reproduktion macOS ARM64 | Terraform 1.17.2, No changes |
| Reproduktion Windows | Terraform 1.17.3, No changes |
| Reproduktionsdauer | Windows: ca. 70 Minuten; Ziel ca. 30 Minuten noch offen |
| Konkurrierendes Locking | Offen |
| State-Restore | Offen |

Review und weitere Nachweise: [Pull Request #15](https://github.com/HarrisTane/smartaccess/pull/15).

## 9. Weiterführende Dokumentation

- [Architektur](architecture.md)
- [Entwicklung](development.md)
- [Sicherheit](security.md)
- [CI/CD](ci-cd.md)
- [Technische Entscheidungen](decisions.md)