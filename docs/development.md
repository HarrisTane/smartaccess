# Lokale Entwicklung

## Voraussetzungen

Git, Docker mit Compose, Bash, unzip und shasum.
Windows kann eine geeignete WSL-Umgebung verwenden.

Eintrag in der lokalen Hosts-Datei:

    127.0.0.1 keycloak.smartaccess.test

## Installation

    git clone https://github.com/HarrisTane/smartaccess.git
    cd smartaccess/app
    cp .env.example .env

Individuelle Zugangsdaten in `.env` eintragen.
Bei bestehenden Installationen die bisherige `.env`
und den Compose-Projektnamen beibehalten.

### Connector bauen

    bash midpoint/connectors/build-connector.sh
    cp midpoint/connector-build/connector-keycloak-2.0.0.jar midpoint/connectors/

Die JAR-Datei muss vor dem ersten midPoint-Start
vorhanden sein.

### Anwendungen starten

    docker compose config --quiet
    docker compose up --build -d
    docker compose ps -a

| Dienst | Adresse |
|---|---|
| midPoint | http://localhost:8080/midpoint/ |
| Keycloak | http://keycloak.smartaccess.test:8081/admin/ |
| Health | http://localhost:9000/health/ready |
| Metrics | http://localhost:9000/metrics |

Bootstrap-Administratoren: `administrator` in midPoint
und `admin` in Keycloak. Passwörter gemäß `.env`.

Eine spätere Änderung der `.env` ändert bereits
gespeicherte Administratorpasswörter nicht automatisch.

## IAM-Ersteinrichtung

Die vollständige Neuinstallation aus diesen Vorlagen
ist noch nicht getestet.

1. Keycloak-Realm aus `keycloak/realm/` importieren.
2. Beide Clients, identityId-Mapper und Client Scopes
   prüfen. Für midpoint-provisioning den Scope
   kc-admin-api und die Rollen aus
   provisioning-service-account-roles.json zuweisen.
3. Neue Client Secrets erzeugen.
4. midPoint-Schema und Rollen aus `midpoint/schema/`
   und `midpoint/roles/` importieren.
5. OIDC-Vorlage unter `midpoint/security/` mit dem
   SSO-Client-Secret vervollständigen. Lokalen
   administrativen Anmeldeweg erhalten.
6. Resource-Vorlage unter `midpoint/resources/` mit
   Provisioning-Secret und lokaler Connector-OID
   vervollständigen. Verbindung testen.
7. Testidentitäten beider Systeme einmalig importieren,
   korrelieren und verknüpfen.

Vervollständigte Secret-haltige Vorlagen bleiben
außerhalb des Repositories.

## Prüfung

    docker compose ps -a
    curl -fsS http://localhost:9000/health/ready
    curl -fsS http://localhost:8080/midpoint/actuator/health

Datenbanken und Anwendungen müssen bereit sein.
db-check und midpoint-init müssen mit Exitcode 0 enden.

## Lokale Verwaltung

    docker compose stop
    docker compose start
    docker compose logs --tail=100 midpoint keycloak

`docker compose down` erhält benannte Volumes.
`docker compose down -v` löscht persistente Daten
und darf nicht ungeprüft verwendet werden.

## Automatisierte IAM-Neuinstallation

Voraussetzungen:

- Docker und Docker Compose.
- Git, Python 3, lxml und unzip.
- Lokale app/.env auf Basis der Beispielkonfiguration.
- Lokale Namensaufloesung fuer keycloak.smartaccess.test.
- Freie Ports 8080, 8081 und 9000.

Aus dem Verzeichnis app:

```bash
export COMPOSE_PROJECT_NAME=smartaccess-iam-test-local
bash scripts/setup-iam.sh
python3 scripts/audit-iam.py
```

Der Projektname muss eindeutig sein. Das Setup akzeptiert
nur isolierte Testprojekte ohne vorhandene Container
oder Volumes. Bestehende Installationen werden nicht
automatisch ueberschrieben.

Das Setup baut bei Bedarf den gepatchten Connector und
initialisiert beide IAM-Systeme einschliesslich aller
Testidentitaeten und Kontenverknuepfungen.

Passwoerter fuer interaktive Testbenutzer und deren
TOTP-Registrierung erfolgen separat. Client-Secrets
werden waehrend der Initialisierung bezogen und nicht
im Repository gespeichert.


## Erweitertes IAM-Datenmodell generieren

Aus dem Verzeichnis app:

```bash
python3 scripts/generate-catalog.py
python3 scripts/generate-organization.py
python3 scripts/validate-iam.py
```

Katalog und Organisationsmodell sind versioniert.
Die vollständige Integration erfolgt über setup-iam.sh.
