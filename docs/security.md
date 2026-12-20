# SmartAccess – Sicherheitskonzept

## 1. Überblick

SmartAccess ist ein IAM-Self-Service-Portal für zeitlich befristete Zugriffsrechte. Das Sicherheitskonzept basiert auf Least Privilege, RBAC, Separation of Duties und Nachvollziehbarkeit.

Die lokale IAM-Umgebung, die OpenStack-Infrastruktur und der RKE2-Kubernetes-Cluster sind eingerichtet. Die fachlichen IAM-Prozesse und das Cloud-Deployment der IAM-Anwendungen stehen noch aus.

## 2. IAM-Sicherheit

Anforderungen an das Zielsystem:

- **RBAC und Least Privilege:** Zugriff ausschließlich über erforderliche Rollen und Berechtigungen.
- **Separation of Duties:** Keine Selbstgenehmigung von Zugriffsanträgen.
- **Zeitliche Begrenzung:** Automatischer Entzug abgelaufener Berechtigungen.
- **Auditierung:** Nachvollziehbare Protokollierung aller Anträge, Entscheidungen und Berechtigungsänderungen.

Diese fachlichen Sicherheitsfunktionen sind geplant.

## 3. Container- und CI-Sicherheit

Bereits umgesetzt:

- Keycloak-Multi-Stage-Image und getrennte PostgreSQL-Datenbanken.
- GitHub Actions für Builds, Tests und Sicherheitsprüfungen.
- Trivy-Scan mit blockierenden HIGH- und CRITICAL-Befunden, soweit keine dokumentierte Ausnahme besteht.
- Minimale Workflow-Berechtigungen.
- Lokale Anwendungsports auf `127.0.0.1` beschränkt.

**Dokumentierte Ausnahme:** `CVE-2026-91403` ist in `.trivyignore` gezielt ausgenommen. Technische Mitigationsprüfungen sind implementiert. Das Restrisiko muss bei Updates erneut bewertet werden.

### Befristete SQLite-Ausnahmen – Phase 6

Am 20.12.2026 meldete Trivy zwei HIGH-Schwachstellen im Paket `sqlite-libs` (3.34.1-12.el9_9):

- `CVE-2026-154739`
- `CVE-2026-154740`

Der Scan weist keine korrigierte Paketversion aus. Da Phase 6 ausschließlich den Kubernetes-Cluster betrifft, werden beide Befunde vorübergehend als Sicherheitsausnahmen behandelt.

Die Ausnahmen laufen spätestens am 15.01.2027 ab und müssen vor dem Anwendungsdeployment in Phase 7 erneut bewertet werden. Das Restrisiko bleibt bestehen. Die Teamfreigabe steht aus.

Alle anderen nicht ausgenommenen HIGH- und CRITICAL-Befunde blockieren weiterhin die CI.

## 4. OpenStack- und Netzwerksicherheit

- Drei Ubuntu-24.04-VMs in einem privaten Netzwerk.
- Floating IP ausschließlich für die Control Plane.
- SSH über Hochschul-VPN und SSH-Schlüssel.
- Passwortbasierte SSH-Anmeldung deaktiviert.
- VPN-SSH ausschließlich über `smartaccess-vpn-ssh` an cp01.
- Konfiguriertes Quellnetz: `10.248.0.0/19`, abgeleitet aus der VPN-Routing-Tabelle.
- Worker-Zugriff über cp01 als Jump Host.
- Individuelle SSH-Schlüssel bei gemeinsamem Linux-Konto `ubuntu`.
- Die ausschließliche Zuordnung des CIDR zum VPN-Adresspool ist noch nicht offiziell bestätigt.
- CIDR-Validierung verhindert ungültige IPv4-Netze und vollständige IPv4-Freigaben.
- Interne SSH- und RKE2-Kommunikation über Security-Group-Regeln.

SSH wurde nach dem Neuaufbau am 15.12.2026 erfolgreich getestet. Die SSH-Zugänge aller Teammitglieder wurden bestätigt. Cloud-init und CIDR-Validierung wurden beim vorherigen Deployment geprüft.

Die SSH-Schlüsselverwaltung ist in [operations.md](operations.md) dokumentiert.

## 5. Zugangsdaten und Terraform-State

- Eigene OpenStack Application Credentials und S3-Zugangsdaten.
- Aktivierte TLS-Zertifikatsprüfung.
- Geschützter S3-Remote-State mit aktivierter Versionierung.
- Keine Zugangsdaten, privaten Schlüssel, lokalen `.env`-Dateien, `terraform.tfvars`, State-Dateien oder gespeicherten Terraform-Pläne im Repository.

Der State-Restore wurde am 12.12.2026 mit einem isolierten Test-State erfolgreich nachgewiesen.

### Bekanntes Locking-Risiko

Trotz `use_lockfile = true` wurden konkurrierende Terraform-Ausführungen bei zwei Tests nicht blockiert.

Dadurch besteht das Risiko inkonsistenter State-Daten bei parallelen Zugriffen. Die genaue technische Ursache ist noch ungeklärt. Der Professor wurde informiert.

**Kompensierende Maßnahme:** Ausschließlich abgestimmte, sequenzielle Terraform-Ausführungen und Teamfreigabe für Apply und Destroy.

Die abschließende Teamfreigabe steht aus. Die organisatorische Maßnahme ersetzt kein technisches Locking.

Betriebsverfahren und Testnachweise: [operations.md](operations.md).

## 6. Kubernetes-Sicherheit

### Netzwerkfreigaben

Die interne Kommunikation ist über die Security Group `smartaccess-nodes` auf deren Mitglieder beschränkt.

| Port | Protokoll | Verwendung |
|---|---|---|
| 22 | TCP | Internes SSH |
| 6443 | TCP | Kubernetes-API |
| 9345 | TCP | RKE2 Supervisor |
| 10250 | TCP | Kubelet |
| 8472 | UDP | Flannel VXLAN |

Die tatsächlichen Security Groups und deren Zuordnung wurden am 20.12.2026 unabhängig geprüft.

- Die Kubernetes-API ist nicht allgemein extern freigegeben.
- Calico-Port 9099 lauscht ausschließlich auf localhost.
- Traefik verwendet HostPorts 80 und 443. Dafür bestehen keine eingehenden Security-Group-Freigaben.
- Weitere Freigaben erfolgen ausschließlich bei nachgewiesenem Bedarf.

### Administrativer Zugriff

- Zugriff über Hochschul-VPN und SSH-Tunnel.
- Aktive TLS-Zertifikatsprüfung.
- Server-kubeconfig mit Dateimodus `0600` und Eigentümer `root:root`.
- Lokale kubeconfig-Dateien geschützt außerhalb des Repositories speichern.
- Temporäre Zugangsdaten nach ihrer Verwendung entfernen.

Die administrative kubeconfig besitzt weitreichende Cluster-Berechtigungen und darf nicht an gewöhnliche Anwendungsbenutzer weitergegeben werden.

### Bootstrap-Tokens

Für den Beitritt der Worker werden individuelle, kurzlebige Bootstrap-Tokens verwendet.

- Geschützte Übertragung ohne Ausgabe in Protokollen.
- Speicherung mit Dateimodus `0600` und Eigentümer `root:root`.
- Löschen der Bootstrap-Tokens nach erfolgreichem Beitritt.

Der Wiederanlauf beider Worker nach dem Löschen ihrer Bootstrap-Tokens wurde erfolgreich getestet.

### Cluster-Backups

Die lokalen etcd-Snapshots besitzen den Dateimodus `0600` und gehören `root:root`.

Snapshots und Server-Tokens müssen vor unberechtigtem Zugriff geschützt werden. Lokale Snapshots allein schützen nicht vor einem Verlust des VM-Datenträgers.

Installations-, Zugriffs- und Wiederherstellungsverfahren sind in [operations.md](operations.md) dokumentiert.

## 7. Offene Sicherheitsmaßnahmen

- Technische Behebung des State-Locking-Problems.
- Weiteres Betriebssystem-Hardening und kontrollierte Updates.
- Sichere Secret-Verwaltung im Kubernetes-Cluster.
- Verschlüsselte Kommunikation und Zugriffskontrollen für Cloud-Anwendungen.
- Externe Cluster-Backups, automatisierte Anwendungsbackups und Restore-Tests.
- Sicherheitsprüfung der IAM-Workflows und Audit-Protokollierung.

## 8. Weiterführende Dokumentation

- [Architektur](architecture.md)
- [Betrieb und Terraform](operations.md)
- [CI/CD](ci-cd.md)
- [Technische Entscheidungen](decisions.md)