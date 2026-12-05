# SmartAccess – Entwicklung und lokale Installation

Diese Dokumentation beschreibt die Einrichtung, Konfiguration, Ausführung und Überprüfung der lokalen SmartAccess-Entwicklungsumgebung.

SmartAccess verwendet **Evolveum midPoint**, **Keycloak**, **PostgreSQL** und **Docker Compose**.

Die Anleitung bezieht sich auf den jeweils aktuellen, integrierten Projektstand. Entwicklungsarbeiten in anderen Branches können zusätzliche Änderungen enthalten.

Einen allgemeinen Projektüberblick bietet das [Haupt-README](../README.md).

## 1. Voraussetzungen

Für die lokale Entwicklung werden benötigt:

- Git
- Docker Engine beziehungsweise Docker Desktop mit Docker Compose
- Ein Terminal oder eine Entwicklungsumgebung wie Visual Studio Code
- Ausreichend Arbeitsspeicher für die Container

Folgende lokale Ports müssen verfügbar sein:

| Port | Anwendung |
|---|---|
| 8080 | midPoint |
| 8081 | Keycloak |
| 9000 | Keycloak Management, Health und Metrics |

Die veröffentlichten Ports sind in der lokalen Compose-Konfiguration ausschließlich an `127.0.0.1` gebunden.

### Docker prüfen

```bash
docker version
docker compose version
```

Beide Befehle sollten erfolgreich ausgeführt werden.

## 2. Repository vorbereiten

SmartAccess von GitHub klonen:

```bash
git clone https://github.com/HarrisTane/smartaccess.git
cd smartaccess
```

Standardmäßig wird der Hauptbranch `main` ausgecheckt. Dieser enthält den jeweils integrierten Projektstand.

Für die Entwicklung neuer Funktionen kann ein entsprechender Feature-Branch verwendet werden. Die Auswahl richtet sich nach den aktuellen Aufgaben und GitHub-Issues.

Anschließend in das Anwendungsverzeichnis wechseln:

```bash
cd app
```

**Wichtig:** Alle folgenden Docker-Compose-Befehle werden, sofern nicht anders angegeben, im Verzeichnis `app/` ausgeführt.

## 3. Lokale Konfiguration

### 3.1 Umgebungsdatei erstellen

SmartAccess verwendet eine lokale `.env`-Datei zur Konfiguration von Zugangsdaten.

Unter macOS/Linux:

```bash
cp .env.example .env
```

Unter Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Anschließend die Datei `.env` mit einem Editor öffnen und die erforderlichen Passwörter eintragen.

### 3.2 Erforderliche Umgebungsvariablen

| Variable | Beschreibung |
|---|---|
| `POSTGRES_PASSWORD` | Datenbankpasswort für midPoint |
| `MIDPOINT_ADMIN_PASSWORD` | Administratorpasswort für midPoint |
| `KEYCLOAK_DB_PASSWORD` | Datenbankpasswort für Keycloak |
| `KEYCLOAK_ADMIN_PASSWORD` | Administratorpasswort für Keycloak |

Für jede Variable sollte ein eigenes Passwort verwendet werden.

Das midPoint-Administratorpasswort muss die Anforderungen der Anwendung erfüllen. Für lokale Tests empfiehlt sich ein Passwort mit mindestens zwölf Zeichen, Groß- und Kleinbuchstaben, Zahlen und Sonderzeichen.

### 3.3 Zugangsdaten schützen

Die `.env`-Datei darf nicht in Git eingecheckt werden.

Im Verzeichnis `app/` prüfen:

```bash
git check-ignore .env
```

Erwartete Ausgabe:

```text
.env
```

Falls keine Ausgabe erscheint, muss die Git-Ignore-Konfiguration überprüft werden.

Zugangsdaten dürfen nicht in GitHub-Issues, Pull Requests, Screenshots oder veröffentlichten Logs erscheinen.

**Hinweis:** Die `.env.example` dient ausschließlich als Vorlage und darf keine echten Zugangsdaten enthalten.

## 4. Docker-Compose-Umgebung starten

Für lokale Entwicklung und Tests verwenden wir einen einheitlichen, phasenunabhängigen Compose-Projektnamen:

`smartaccess-local`

Dadurch werden die zugehörigen Container, Netzwerke und Volumes unter einem festen Projektnamen verwaltet.

### 4.1 Compose-Konfiguration prüfen

```bash
docker compose -p smartaccess-local config --quiet
```

Bei korrekter Konfiguration beendet sich der Befehl ohne Fehlermeldung.

Damit überprüfen wir die Compose-Konfiguration, ohne Container zu starten.

### 4.2 Keycloak-Image bauen

SmartAccess verwendet ein eigenes Multi-Stage-Dockerfile für Keycloak.

```bash
docker compose -p smartaccess-local build keycloak
```

Das Dockerfile befindet sich unter:

[`app/keycloak/Dockerfile`](../app/keycloak/Dockerfile).

Der Build umfasst folgende Stufen:

| Stage | Aufgabe |
|---|---|
| `builder` | Bereitet Keycloak für PostgreSQL, Health und Metrics vor |
| `original-runtime` | Übernimmt das vorbereitete Keycloak-Dateisystem |
| `updater` | Führt erforderliche Betriebssystem-Paketupdates durch |
| `runtime` | Erstellt das finale Image ohne zusätzliche Paketverwaltungswerkzeuge |

Das Image enthält die zum Build gehörenden Anwendungen und Bibliotheken. Datenbankadressen und Zugangsdaten werden erst beim Containerstart über Docker Compose bereitgestellt.

Weitere Informationen zu Sicherheitsprüfungen stehen unter [Sicherheit](security.md).

### 4.3 Container starten

```bash
docker compose -p smartaccess-local up -d
```

Alternativ können der Image-Build und der Start kombiniert werden:

```bash
docker compose -p smartaccess-local up --build -d
```

### 4.4 Verwendete Dienste

Die aktuelle Compose-Konfiguration umfasst folgende Dienste:

| Dienst | Aufgabe |
|---|---|
| `midpoint-db` | PostgreSQL-Datenbank für midPoint |
| `keycloak-db` | PostgreSQL-Datenbank für Keycloak |
| `db-check` | Prüft den Zustand der midPoint-Datenbank |
| `midpoint-init` | Bereitet das midPoint-Repository vor |
| `midpoint` | IAM-/IGA-Anwendung |
| `keycloak` | Identity Provider |

Die Datenbanken werden vor den abhängigen Anwendungen gestartet und auf ihre Bereitschaft geprüft.

Die Container `db-check` und `midpoint-init` sind für einmalige Vorbereitungsschritte vorgesehen.

## 5. Containerstatus und Healthchecks

### 5.1 Containerstatus prüfen

```bash
docker compose -p smartaccess-local ps -a
```

Erwarteter Zustand nach erfolgreichem Start:

| Container | Erwarteter Zustand |
|---|---|
| `midpoint-db` | Healthy |
| `keycloak-db` | Healthy |
| `db-check` | Exited (0) |
| `midpoint-init` | Exited (0) |
| `midpoint` | Healthy |
| `keycloak` | Up |

Bei Keycloak bedeutet `Up` lediglich, dass der Containerprozess läuft. Die tatsächliche Bereitschaft wird über den Readiness-Endpunkt überprüft.

### 5.2 Keycloak Liveness prüfen

```bash
curl -fsS http://localhost:9000/health/live
```

Erwartet wird HTTP 200 mit dem JSON-Status `UP`.

### 5.3 Keycloak Readiness prüfen

```bash
curl -fsS http://localhost:9000/health/ready
```

Erwartet wird HTTP 200 mit dem JSON-Status `UP`.

Der Readiness-Endpunkt gibt zusätzlich interne Prüfungen aus, beispielsweise zur Keycloak-Initialisierung und Datenbankverbindung.

### 5.4 Keycloak Metrics prüfen

```bash
curl -fsS http://localhost:9000/metrics
```

Erwartet wird HTTP 200 mit Metrikdaten im Prometheus-Format.

### 5.5 midPoint prüfen

Die midPoint-Oberfläche ist erreichbar unter:

http://localhost:8080/midpoint/

Der Health-Endpunkt kann ebenfalls geprüft werden:

```bash
curl -fsS http://localhost:8080/midpoint/actuator/health
```

### 5.6 Laufzeitbenutzer kontrollieren

Keycloak soll nicht als Root-Benutzer laufen.

```bash
docker compose -p smartaccess-local exec -T keycloak id
```

Die ausgegebene Benutzer-ID sollte nicht `0` sein.

### 5.7 midPoint-Initialisierung kontrollieren

```bash
docker compose -p smartaccess-local logs db-check midpoint-init
```

Die Logs zeigen, ob die Datenbank bereits vorhandene Tabellen enthält oder initialisiert werden muss.

## 6. Anmeldung an den Anwendungen

### 6.1 midPoint

Adresse:

http://localhost:8080/midpoint/

Anmeldedaten:

- Benutzername: `administrator`
- Passwort: Wert aus `MIDPOINT_ADMIN_PASSWORD`

Nach erfolgreicher Anmeldung erscheint die midPoint-Oberfläche.

### 6.2 Keycloak

Adresse:

http://localhost:8081/admin/

Anmeldedaten:

- Benutzername: `admin`
- Passwort: Wert aus `KEYCLOAK_ADMIN_PASSWORD`

Nach erfolgreicher Anmeldung erscheint die Keycloak-Administrationsoberfläche.

**Wichtig:** Die Administratorzugangsdaten werden bei der Erstinitialisierung verwendet. Eine spätere Änderung in `.env` ändert bereits gespeicherte Passwörter nicht automatisch.

Die Anwendungen werden aktuell unabhängig voneinander betrieben. Die SmartAccess-spezifische Integration zur automatischen Berechtigungsverwaltung ist noch nicht implementiert.

## 7. Persistenz und Datenhaltung

SmartAccess verwendet Docker-Volumes, um Daten auch beim Neustart oder Neuerstellen von Containern zu erhalten.

### 7.1 Verwendete Volumes

| Volume | Inhalt |
|---|---|
| `midpoint_db_data` | PostgreSQL-Daten von midPoint |
| `keycloak_db_data` | PostgreSQL-Daten von Keycloak |
| `midpoint_home` | Persistente midPoint-Konfiguration und Anwendungsdaten |
| `init_state` | Zustand der Datenbankinitialisierung |

Die konkreten Docker-Volume-Namen werden durch den verwendeten Compose-Projektnamen ergänzt.

### 7.2 Persistenz prüfen

Zum Testen können beispielsweise folgende Testobjekte erstellt werden:

- Ein Testbenutzer in midPoint
- Ein Test-Realm in Keycloak

Anschließend Container entfernen, ohne die Volumes zu löschen:

```bash
docker compose -p smartaccess-local down
```

Container erneut starten:

```bash
docker compose -p smartaccess-local up -d
```

Nach erfolgreichem Start überprüfen, ob die erstellten Testobjekte weiterhin vorhanden sind.

### 7.3 Bestehende Daten beachten

Eine Änderung des Compose-Projektnamens kann dazu führen, dass Docker neue Volumes verwendet.

Bereits vorhandene Daten werden nicht automatisch aus einem anderen Compose-Projekt übernommen.

Bestehende Volumes dürfen daher nicht ungeprüft gelöscht werden.

Eine Datenmigration muss bei Bedarf gesondert geplant und getestet werden.|


## 9. Stoppen, Neustarten und Aktualisieren

### 9.1 Container stoppen

```bash
docker compose -p smartaccess-local stop
```

Die Container bleiben bestehen.

### 9.2 Container erneut starten

```bash
docker compose -p smartaccess-local start
```

### 9.3 Container entfernen, Daten behalten

```bash
docker compose -p smartaccess-local down
```

Die benannten Volumes bleiben erhalten.

### 9.4 Änderungen neu bauen

Nach Änderungen am Dockerfile:

```bash
docker compose -p smartaccess-local up --build -d
```

### 9.5 Wichtiger Hinweis zur Datenlöschung

Der zusätzliche Parameter `-v` bei `docker compose down` entfernt die zugehörigen benannten Volumes.

Dies kann zum Verlust gespeicherter Benutzer, Realms und Datenbankinhalte führen.

Für die normale lokale Entwicklung ist eine Volume-Löschung nicht erforderlich.

Weitere Informationen:

- [CI/CD-Dokumentation](ci-cd.md)
- [Sicherheitsdokumentation](security.md)
- [Team und Zusammenarbeit](team.md)
