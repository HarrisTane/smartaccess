# SmartAccess – Betrieb und Wartung

## 1. Aktueller Betrieb

midPoint, Keycloak und zwei getrennte PostgreSQL-Datenbanken werden lokal über Docker Compose betrieben.

Die OpenStack-Infrastruktur mit drei Ubuntu-24.04-VMs wurde über Terraform und cloud-init bereitgestellt. RKE2, Helm und das Cloud-Deployment sind geplant.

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
| `ssh_allowed_cidr` | `openstack security group rule list smartaccess-vpn-ssh --long` |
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

SSH, Hostnamen, cloud-init, IPv4-Forwarding sowie `overlay` und `br_netfilter` wurden auf allen drei VMs erfolgreich geprüft.

## 6. Wartung und Rückbau

Vor Infrastrukturänderungen einen Terraform-Plan prüfen.

Apply und Destroy ausschließlich nach Teamfreigabe ausführen. Für reguläre Reviews ist kein Neuaufbau erforderlich.

Container-Updates werden durch Healthchecks, Funktionstests und Sicherheitsprüfungen kontrolliert.

## 7. Monitoring und Datensicherung

| Bereich | Status |
|---|---|
| Containerverwaltung | Docker Compose |
| Healthchecks | midPoint, Keycloak, PostgreSQL |
| Metriken | Keycloak, Port 9000 |
| Logging | Docker Compose Logs |
| Monitoring | Prometheus und Grafana geplant |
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

Die reguläre SmartAccess-Infrastruktur wurde bei den zusätzlichen Backend-Tests nicht verändert.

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
| SSH Teammitglieder | Bestätigung ausstehend |

Historische State-Versionen wurden untersucht, aber nicht wiederhergestellt. Das State-Locking-Problem aus Issue #17 bleibt offen.

## 9. Weiterführende Dokumentation

- [Architektur](architecture.md)
- [Entwicklung](development.md)
- [Sicherheit](security.md)
- [CI/CD](ci-cd.md)
- [Technische Entscheidungen](decisions.md)