# Betrieb

## Lokale Umgebung

Start, Stopp, Healthchecks und Fehleranalyse:
[Entwicklung](development.md).

Persistente Volumes enthalten die Datenbanken,
das midPoint-Home und den Initialisierungszustand.

Volumes ersetzen kein Backup.

## Cloud-Infrastruktur

Terraform verwaltet drei Ubuntu-24.04-VMs:

- Eine Control Plane und zwei Worker.
- Insgesamt 10 vCPU und 20 GiB RAM.
- Privates Subnetz, Router und Security Group.
- Floating IP für die Control Plane.
- Remote-State und cloud-init.

Die Infrastruktur wurde bereitgestellt und geprüft.
Der aktuelle Ressourcenstand ist vor Änderungen
über Terraform und OpenStack zu kontrollieren.

Zugangsdaten und Terraform-State nicht versionieren.
Vor Infrastrukturänderungen den Plan prüfen.

## Wartung

Vor Updates Daten und Konfiguration sichern.
Danach Healthchecks und relevante Funktionen prüfen.

## Noch offen

- Vollständige Cloud-Betriebsabnahme.
- Zentrales Monitoring mit Prometheus und Grafana.
- Automatisierte Backups und Restore-Tests.
- Automatisierte Update- und Rollback-Verfahren.
