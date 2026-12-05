# SmartAccess – Sicherheitskonzept

## 1. Überblick

SmartAccess ist ein IAM-Self-Service-Portal zur Verwaltung zeitlich befristeter Zugriffsrechte. Sicherheit ist ein zentraler Bestandteil der Architektur, da das System Identitäten, Berechtigungen und Genehmigungsentscheidungen verarbeitet.

Das Sicherheitskonzept unterscheidet zwischen **bereits implementierten technischen Maßnahmen** und **geplanten IAM-Sicherheitsfunktionen**.

## 2. IAM-Sicherheitsprinzipien

Für SmartAccess gelten folgende Anforderungen:

| Prinzip | Umsetzung im Zielsystem |
|---|---|
| **Least Privilege** | Benutzer erhalten nur die erforderlichen Berechtigungen. |
| **RBAC** | Berechtigungen werden über definierte Rollen verwaltet. |
| **Separation of Duties** | Kritische Aufgaben und Zuständigkeiten werden getrennt. |
| **Keine Selbstgenehmigung** | Benutzer dürfen eigene Zugriffsanträge nicht genehmigen. |
| **Zeitliche Begrenzung** | Genehmigte Berechtigungen werden nach Ablauf automatisch entzogen. |
| **Auditierung** | Anträge, Entscheidungen und Berechtigungsänderungen werden nachvollziehbar protokolliert. |

Diese Anforderungen sind für das Zielsystem vorgesehen. Ihre vollständige technische Durchsetzung und Prüfung stehen noch aus.

## 3. Container- und CI-Sicherheit

Das eigene Keycloak-Image wird über **GitHub Actions** gebaut und mit **Trivy** auf bekannte Schwachstellen untersucht.

Bereits umgesetzt und getestet:

- Automatische Sicherheitsprüfung des Container-Images.
- Nicht ausgenommene HIGH- und CRITICAL-Schwachstellen führen zum Fehlschlagen des Security-Jobs.
- Aktualisierung der SQLite-Bibliothek auf `3.34.1-12.el9_9`.
- Erfolgreiche RPM-Integritätsprüfung sowie Keycloak-, PostgreSQL-, Health- und Metrics-Tests.
- Minimale GitHub-Berechtigungen; `packages: write` ist auf den Veröffentlichungsjob beschränkt.

Die Image-Veröffentlichung ist so konfiguriert, dass sie nur nach erfolgreichen Tests und Sicherheitsprüfungen bei einem Push auf `main` erfolgen kann. Eine erfolgreiche Veröffentlichung nach GHCR ist noch nachzuweisen.

## 4. Dokumentierte Sicherheitsausnahme

Für **`CVE-2026-91403`** besteht eine gezielte Ausnahme in [`.trivyignore`](../.trivyignore).

Der OpenJDK-Befund wurde von Trivy weiterhin mit `will_not_fix` gemeldet. Die Ausnahme berücksichtigt die dokumentierte Red-Hat-Mitigation.

Die CI überprüft dafür:

- Das CA-Paket `ca-certificates-2026.2.92_v9.0.319-90.3.el9_8`.
- Die korrekte Verknüpfung des Java-Truststores mit dem zentralen CA-Truststore.
- Das Vorhandensein einer nicht leeren Truststore-Datei.

Andere nicht ausgenommene HIGH- und CRITICAL-Befunde bleiben blockierend.

**Restrisiko:** Diese Prüfungen belegen die vorgesehenen technischen Voraussetzungen der Mitigation, aber keine vollständige Unbedenklichkeit. Bei Änderungen des Basisimages, der Paketversion oder neuen Herstellerinformationen muss die Ausnahme erneut bewertet werden.

## 5. Zugangsdaten und Datenschutz

Für die lokale Entwicklung und die CI gelten folgende Regeln:

- Zugangsdaten werden nicht im Repository oder im Container-Image gespeichert.
- Lokale Passwörter werden über eine nicht versionierte `.env`-Datei bereitgestellt.
- Die CI verwendet ausschließlich isolierte Testzugangsdaten.
- Passwörter und vertrauliche Informationen dürfen nicht in veröffentlichten Logs, Issues oder Pull Requests erscheinen.
- Die lokalen Anwendungsports sind auf `127.0.0.1` beschränkt.

Diese Maßnahmen beziehen sich auf die derzeitige Entwicklungsumgebung. Für den späteren Cloud-Betrieb sind insbesondere HTTPS, sichere Secret-Verwaltung und weitere Zugriffsbeschränkungen umzusetzen.

## 6. Noch offene Sicherheitsmaßnahmen

Mit der Erweiterung von SmartAccess müssen insbesondere folgende Sicherheitsfunktionen implementiert und überprüft werden:

- Rollen- und Berechtigungsprüfungen einschließlich des Ausschlusses von Selbstgenehmigungen.
- Automatische Entziehung abgelaufener Zugriffsrechte.
- Audit-Protokollierung sicherheitsrelevanter Aktionen.
- Absicherung der Kommunikation zwischen den Komponenten.
- Hardening, Sicherheits- und Betriebstests für die Cloud-Umgebung.

## 7. Weiterführende Dokumentation

- [CI/CD](ci-cd.md) – Automatisierte Builds, Tests und Sicherheitsprüfungen.
- [Architektur](architecture.md) – Komponenten und geplantes Zusammenspiel.
- [Entwicklung](development.md) – Lokale Konfiguration und Zugangsdaten.
- [Technische Entscheidungen](decisions.md) – Architekturentscheidungen und Begründungen.

Dieses Sicherheitskonzept wird erweitert, wenn neue Sicherheitsmaßnahmen tatsächlich implementiert oder bestehende Risiken neu bewertet werden.