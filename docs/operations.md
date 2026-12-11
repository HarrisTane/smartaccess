# SmartAccess – Betrieb und Wartung

## 1. Überblick

Dieses Dokument beschreibt den Betrieb, die Überwachung und die Wartung von SmartAccess.

Aktueller Stand: Keycloak und midPoint werden lokal über Docker Compose betrieben. Die OpenStack-Infrastruktur mit drei Ubuntu-VMs wurde über Terraform bereitgestellt. RKE2 und das Cloud-Deployment der IAM-Anwendungen sind noch geplant.

Die konkreten Installations- und Startbefehle befinden sich in der [Entwicklungsanleitung](development.md).

## 2. Aktueller Betrieb

Die lokale Umgebung besteht aus Evolveum midPoint, Keycloak und zwei getrennten PostgreSQL-Datenbanken.

Folgende Betriebsfunktionen sind eingerichtet:

| Funktion | Beschreibung |
|---|---|
| Containerverwaltung | Start, Stopp und Neustart über Docker Compose |
| Datenhaltung | Getrennte PostgreSQL-Datenbanken mit persistenten Docker-Volumes |
| Healthchecks | PostgreSQL-Healthchecks sowie Keycloak Liveness und Readiness |
| Metrics | Keycloak stellt Metriken für eine spätere Monitoring-Integration bereit |
| Protokollierung | Containerlogs können über Docker Compose eingesehen werden |
| Initialisierung | Automatische Prüfung und Vorbereitung der midPoint-Datenbank |

Die Anwendungen sind derzeit ausschließlich für den lokalen Entwicklungsbetrieb konfiguriert.

## 3. Überwachung und Fehleranalyse

Der Zustand der Anwendungen kann über die Containerstatusanzeige, Health-Endpunkte und Logs überprüft werden.

Wichtige Prüfungen:

- **Keycloak:** `/health/live`, `/health/ready` und `/metrics` über Port 9000
- **midPoint:** Erreichbarkeit und Health-Endpunkt über Port 8080
- **PostgreSQL:** Container-Healthchecks und Datenbanklogs

Bei Fehlern werden zunächst Containerstatus und Logs überprüft. Anschließend können Datenbankverbindung, Konfiguration und Anwendungsbereitschaft untersucht werden.

Ein zentrales Monitoring mit **Prometheus und Grafana** ist noch geplant.

## 4. Datenhaltung und Wiederherstellung

Die Daten von midPoint und Keycloak werden in getrennten Docker-Volumes gespeichert.

Diese Volumes bleiben bei einem normalen `docker compose down` erhalten. Sie ersetzen jedoch **kein Backup**.

Für den späteren Betrieb sind vorgesehen:

- Regelmäßige, automatisierte Datenbank-Backups
- Sicherung notwendiger Anwendungskonfigurationen
- Dokumentierte Aufbewahrungs- und Wiederherstellungsverfahren
- Regelmäßige Restore-Tests

**Status:** Eine vollständige Backup- und Restore-Strategie wurde noch nicht implementiert und nachgewiesen.

## 5. Wartung und Updates

Änderungen an Container-Images, Datenbanken und Konfigurationen sollen kontrolliert durchgeführt werden.

Vor wichtigen Updates sind die Auswirkungen auf bestehende Daten und Schnittstellen zu prüfen. Nach Änderungen müssen mindestens Containerstatus, Healthchecks und die wichtigsten Anwendungsfunktionen erneut überprüft werden.

Container-Images werden über die CI auf bekannte Sicherheitslücken untersucht.

Eine automatisierte Update- und Rollback-Strategie ist noch nicht umgesetzt.

## 6. Cloud-Infrastruktur und geplanter Cloud-Betrieb

### Bereitgestellte Infrastruktur

Die Infrastruktur wird über Terraform im OpenStack-Projekt `CloudServ4` verwaltet.

Bereitgestellt wurden drei Ubuntu-24.04-VMs, ein privates Netzwerk (`10.77.0.0/24`), ein Router, Security Groups sowie eine Floating IP für den Control-Plane-Knoten.

### Terraform-Betrieb

Die Terraform-Konfiguration befindet sich unter `infra/`.

```bash
cd infra
cp terraform.tfvars.example terraform.tfvars
```

Vor der Verwendung müssen die projektspezifischen Variablen und die OpenStack-Application-Credentials lokal konfiguriert werden. Zugangsdaten dürfen nicht versioniert werden.

```bash
terraform init
terraform fmt -check
terraform validate
terraform plan
terraform apply
```

Der Terraform-State wird im S3-kompatiblen Bucket `smartaccess-cloudserv4-tfstate` verwaltet. Das Backend wurde erfolgreich initialisiert und der State enthält die bereitgestellten Ressourcen.

Das Backend verwendet `use_lockfile = true`. Ein regulärer Terraform-Plan mit Locking war erfolgreich. Ein konkurrierender Locking-Test wurde noch nicht durchgeführt. Parallele Terraform-Schreibvorgänge sind bis dahin zu vermeiden.

### Reproduzierbarkeit und Zugangsdaten

Voraussetzungen für ein Teammitglied:

- Terraform >= 1.17 und < 2.0
- Git, SSH und Zugriff auf das Hochschul-VPN
- OpenStack-Zugriff auf das Projekt CloudServ4
- Eigene OpenStack Application Credentials
- Eigene S3-Zugangsdaten für den bestehenden State-Bucket
- Vorhandenes OpenStack-SSH-Keypair

Terraform verwendet den OpenStack-Provider 3.5.x.
Die Provider-Versionen werden über die Lockdatei fixiert.

#### OpenStack-Authentifizierung

Die Authentifizierung erfolgt über lokale OS_*-Umgebungsvariablen
für OpenStack Application Credentials. Die Identity-URL lautet:

    https://private-cloud.informatik.hs-fulda.de:5000/v3/

Die Zugangsdaten dürfen nicht in Git gespeichert oder
in öffentlichen Logs ausgegeben werden.

#### S3-Backend

Terraform verwendet folgende Backend-Konfiguration:

- Bucket: smartaccess-cloudserv4-tfstate
- Key: smartaccess/terraform.tfstate
- Region: us-east-1
- Endpoint: https://s3.private-cloud.informatik.hs-fulda.de
- Path-Style-Zugriff: aktiviert
- Lockfile: aktiviert

Für das S3-Backend werden lokal AWS_ACCESS_KEY_ID und
AWS_SECRET_ACCESS_KEY gesetzt. Diese Zugangsdaten sind
von den OpenStack Application Credentials zu unterscheiden.

Der Bucket und seine Berechtigungen müssen bereits existieren.
Ein neues Teammitglied muss den vorhandenen Remote State
verwenden und darf keinen unabhängigen State für dieselben
OpenStack-Ressourcen anlegen.

#### Infrastruktur reproduzieren

Vom Repository-Hauptverzeichnis aus:

    cd infra
    cp terraform.tfvars.example terraform.tfvars

In terraform.tfvars werden die tatsächlichen CloudServ4-Werte
eingetragen: externe Netzwerk-ID, Image-ID, Flavor-IDs,
SSH-Keypair, erlaubte VPN-Quelladresse und weitere Variablen.

Nach der sicheren lokalen Einrichtung beider Zugangssätze:

    terraform init
    terraform fmt -check
    terraform validate
    terraform plan
    terraform output

Der Plan muss bei unveränderter Infrastruktur
"No changes" anzeigen.

Ein terraform apply darf nur nach Teamabstimmung erfolgen.
Bei bereits vorhandener Infrastruktur ist kein erneutes
Deployment notwendig.

Die angegebenen Schritte sind eine Reproduktionsanleitung.
Ein unabhängiger Durchlauf durch ein anderes Teammitglied
innerhalb von etwa 30 Minuten ist noch nicht nachgewiesen.

#### State-Versionen und Wiederherstellung

Die vorhandenen S3-Objektversionen können mit AWS CLI
ermittelt werden:

    aws s3api list-object-versions --bucket smartaccess-cloudserv4-tfstate --prefix smartaccess/terraform.tfstate --endpoint-url https://s3.private-cloud.informatik.hs-fulda.de

Vor einer Wiederherstellung müssen alle Terraform-Schreibvorgänge
gestoppt, der aktuelle State gesichert, die richtige Objektversion
ausgewählt und die OpenStack-Ressourcen abgeglichen werden.

Die Wiederherstellung darf erst nach Teamfreigabe erfolgen.
Anschließend wird die Übereinstimmung mit terraform plan geprüft.

Ein vollständiger Restore-Test wurde noch nicht durchgeführt.

### SSH-Zugang

Der Control-Plane-Knoten ist über die Floating IP `10.32.6.248` erreichbar:

```bash
ssh ubuntu@10.32.6.248
```

Voraussetzungen sind eine aktive Hochschul-VPN-Verbindung, der passende private SSH-Schlüssel und eine Security-Group-Regel für die aktuelle VPN-Quelladresse.

Die VPN-Adresse kann sich ändern. In diesem Fall ist `ssh_allowed_cidr` in der lokalen `terraform.tfvars` anzupassen und die Änderung kontrolliert über Terraform anzuwenden.

### SSH-Zugang zu den Workern

Beide Worker wurden erfolgreich über die Control Plane als
SSH-Jump-Host erreicht:

    ssh -J ubuntu@10.32.6.248 ubuntu@10.77.0.208
    ssh -J ubuntu@10.32.6.248 ubuntu@10.77.0.165

Die IP-Adressen entsprechen dem zuletzt bestätigten Stand.
Nach einer Neuerstellung können sie sich ändern.
Aktuelle Adressen liefert `terraform output` im Verzeichnis `infra/`.

### Terraform-State und Wiederherstellung

Der State liegt im S3-Bucket `smartaccess-cloudserv4-tfstate`
unter `smartaccess/terraform.tfstate`.

Die Bucket-Versionierung ist aktiviert.
Am 10.12.2026 wurden 22 State-Versionen nachgewiesen.

Für eine Wiederherstellung müssen zunächst parallele
Terraform-Änderungen gestoppt und der aktuelle State
gesichert werden. Eine frühere Version darf nur nach
Teamabstimmung und Abgleich mit den tatsächlichen
OpenStack-Ressourcen wiederhergestellt werden.

Anschließend ist `terraform plan` auszuführen.
Ein vollständiger Restore wurde noch nicht praktisch getestet.

### cloud-init

Cloud-init bereitet das Betriebssystem für die spätere RKE2-Installation vor.

Auf allen drei VMs wurden SSH, Hostname, cloud-init ohne Fehler, IPv4-Forwarding sowie die Kernelmodule `overlay` und `br_netfilter` erfolgreich geprüft.

Die cloud-init-Vorlage wurde nach einer Schema-Warnung korrigiert. Für bestehende VMs werden Änderungen an `user_data` über Terraform nicht automatisch angewendet.

### Wartung und Rückbau

Vor Infrastrukturänderungen:

```bash
terraform plan
```

Die geplanten Änderungen müssen vor dem Anwenden geprüft werden.

Ein vollständiger Rückbau erfolgt bei Bedarf über `terraform destroy`. **Dieser Befehl löscht die von Terraform verwalteten Cloud-Ressourcen und darf nur nach Abstimmung mit dem Team ausgeführt werden.**


Für den späteren Cloud-Betrieb sind folgende Technologien vorgesehen:

| Bereich | Geplante Lösung |
|---|---|
| Orchestrierung | RKE2 / Kubernetes |
| Deployment | Helm und GitHub Actions |
| Umgebungen | `dev` und `staging` |
| Monitoring | Prometheus und Grafana |
| Datensicherung | Automatisierte Backups und Restore-Tests |
| Betriebssicherheit | Hardening, kontrollierte Updates und Betriebstests |

Diese Funktionen werden erst nach erfolgreicher Implementierung und Prüfung als umgesetzt dokumentiert.

## 7. Weiterführende Dokumentation

- [Entwicklung](development.md) – Installation, Start und Fehlerbehebung
- [Architektur](architecture.md) – Komponenten und Systemaufbau
- [CI/CD](ci-cd.md) – Automatisierte Tests und Veröffentlichung
- [Sicherheit](security.md) – Sicherheitsmaßnahmen und Risiken

Dieses Dokument wird erweitert, sobald zusätzliche Betriebsfunktionen tatsächlich implementiert und getestet wurden.