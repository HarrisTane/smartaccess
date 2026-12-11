# SmartAccess – Sicherheitskonzept

## 1. Überblick

SmartAccess ist ein IAM-Self-Service-Portal für zeitlich befristete Zugriffsrechte. Das Sicherheitskonzept basiert auf **Least Privilege, RBAC, Separation of Duties und Nachvollziehbarkeit**.

Die lokale IAM-Umgebung und die OpenStack-Infrastruktur sind eingerichtet. Die fachlichen IAM-Prozesse und der Kubernetes-Betrieb stehen noch aus.

## 2. IAM-Sicherheit

Für das Zielsystem gelten folgende Anforderungen:

- **RBAC und Least Privilege:** Zugriff ausschließlich über erforderliche Rollen und Berechtigungen.
- **Separation of Duties:** Trennung zwischen Antragstellung und Genehmigung; keine Selbstgenehmigung.
- **Zeitliche Begrenzung:** Automatischer Entzug abgelaufener Zugriffsrechte.
- **Auditierung:** Nachvollziehbare Protokollierung aller Anträge, Entscheidungen und Berechtigungsänderungen.

**Status:** Diese fachlichen Sicherheitsfunktionen sind geplant und noch nicht vollständig implementiert.

## 3. Container- und CI-Sicherheit

Bereits umgesetzt:

- Eigenes Keycloak-Multi-Stage-Image mit getrennten PostgreSQL-Datenbanken.
- GitHub Actions für Build, Tests und Sicherheitsprüfungen.
- Trivy-Scan mit blockierenden HIGH- und CRITICAL-Befunden, soweit keine dokumentierte Ausnahme besteht.
- Minimale Berechtigungen für GitHub-Actions-Workflows.
- Lokale Anwendungsports auf `127.0.0.1` beschränkt.

**Dokumentierte Ausnahme:** `CVE-2026-91403` ist in `.trivyignore` gezielt ausgenommen. Technische Mitigationsprüfungen sind implementiert; das Restrisiko bleibt bestehen und muss bei Updates erneut bewertet werden.

## 4. OpenStack- und Netzwerksicherheit

Die Cloud-Infrastruktur wird in `CloudServ4` über Terraform verwaltet.

- Drei Ubuntu-24.04-VMs in einem privaten Netzwerk (`10.77.0.0/24`).
- Nur die Control Plane besitzt eine Floating IP.
- SSH-Zugriff über Hochschul-VPN und SSH-Keypair; passwortbasierte SSH-Anmeldung ist deaktiviert.
- Externer SSH-Zugriff ist auf die konfigurierte VPN-Quelladresse beschränkt. Eine zusätzliche interne Security-Group-Regel erlaubt SSH zwischen den SmartAccess-Knoten.
- Interne Security-Group-Regeln für die spätere RKE2-Kommunikation: TCP 6443, 9345, 10250 und UDP 8472.
- Cloud-init bereitet Kernelmodule und Netzwerkeinstellungen vor.

**Status:** SSH und cloud-init wurden auf allen drei VMs erfolgreich geprüft.

## 5. Zugangsdaten und Terraform-State

- OpenStack-Zugriff über Application Credentials mit aktivierter TLS-Zertifikatsprüfung.
- S3-kompatibler Remote State im privaten Bucket `smartaccess-cloudserv4-tfstate`.
- S3-Lese-, Schreib- und Löschzugriffe erfolgreich getestet. Die Bucket-Versionierung ist aktiviert; 22 State-Versionen wurden nachgewiesen.
- Zugangsdaten, lokale `.env`-Dateien, `terraform.tfvars` und gespeicherte Terraform-Pläne dürfen nicht versioniert werden.
- State-Locking ist mit `use_lockfile = true` konfiguriert, aber noch nicht abschließend verifiziert.

Bis zur bestätigten Locking-Funktion dürfen keine parallelen Terraform-Schreibvorgänge erfolgen.

## 6. Offene Sicherheitsmaßnahmen

- Nachweis der wirksamen Terraform-State-Sperre.
- Weiteres Betriebssystem-Hardening und kontrollierte Updates.
- Sichere Secret-Verwaltung im Kubernetes-Cluster.
- Verschlüsselte Kommunikation und Zugriffskontrollen für Cloud-Anwendungen.
- Automatisierte Backups und Restore-Tests.
- Sicherheitsprüfung der IAM-Workflows und Audit-Protokollierung.

Diese Maßnahmen werden erst nach erfolgreicher Umsetzung und Prüfung als abgeschlossen gekennzeichnet.

## 7. Weiterführende Dokumentation

- [Architektur](architecture.md)
- [Betrieb und Terraform](operations.md)
- [CI/CD](ci-cd.md)
- [Technische Entscheidungen](decisions.md)
