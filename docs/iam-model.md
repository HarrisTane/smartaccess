# IAM-Datenmodell

## Anwendungsrollen

| Keycloak | midPoint | Aufgabe |
|---|---|---|
| USER | SMARTACCESS_USER | Zugriffsanträge |
| APPROVER | SMARTACCESS_APPROVER | Genehmigungen |
| ADMIN | SMARTACCESS_ADMIN | IAM-Verwaltung |

Anwendungsrollen sind nicht selbst beantragbar und
vergeben keine automatischen Fachberechtigungen.

Keycloak verwendet die Gruppen Users, Approvers und
Admins unter `/SmartAccess`. Approvers enthält IT,
Finance und HR mit jeweils Primary und Deputies.

## Fachrollen

| Rolle | Bereich |
|---|---|
| ACCESS_IT | IT |
| ACCESS_FINANCE | Finanzen |
| ACCESS_HR | Personal |

Zielmodell: eine Genehmigungsstufe je Bereich,
ein Hauptgenehmiger und zwei bis drei Stellvertreter.
Selbstgenehmigungen sind ausgeschlossen.

Die technische Durchsetzung folgt in Phase 9,
die zeitlich begrenzte Vergabe in Phase 10.

## Identitäten

Die identityId ist eine gemeinsame UUID v4 in
Keycloak und midPoint.

Benutzer können sie in Keycloak nicht selbst bearbeiten.
Die systemweite Erzwingung von Eindeutigkeit und
Unveränderlichkeit ist noch nicht nachgewiesen.

## Integration

| Client | Zweck |
|---|---|
| midpoint | OIDC mit identityId-Claim |
| midpoint-provisioning | Konten-Provisionierung |

Resource: `SmartAccess-Keycloak`.

Übertragen werden Benutzername, Vorname, Nachname,
E-Mail, identityId und Kontostatus.

## Testidentitäten

13 synthetische Benutzer: zwei Antragsteller,
drei Hauptgenehmiger, sechs Stellvertreter und
zwei Administratoren.

Konfiguration: `app/keycloak/test-data/` und
`app/midpoint/test-data/`.

## Lokale Testergebnisse

| Test | Ergebnis |
|---|---|
| OIDC-Anmeldung | Bestanden |
| UUID-Korrelation | 13/13 |
| Kontenverknüpfung | 13/13 |
| Attribut-Provisionierung | Bestanden |
| Deaktivierung und Reaktivierung | Bestanden |
| Kontoerstellung über Projection | Bestanden |
| Kontolöschung | Bestanden |
| Automatisierter Connector-Neubau | Bestanden |

Offen: rollenbasierte Kontoerstellung, Gruppen-
Provisionierung, fachliche Autorisierung und
Neuinstallation aus den Exportvorlagen.

## Technische Self-Service-Basisrolle

Die drei SmartAccess-Anwendungsrollen erben die gemeinsame
technische Rolle `SMARTACCESS_SELF_SERVICE`.

Die Basisrolle ist nicht bestellbar und wird nicht direkt
an Benutzer vergeben. Sie ersetzt die Vererbung der
integrierten midPoint-Rolle `End user`.

Gemeinsame Autorisierungen:

- Eigenes Profil und eigene Konten lesen.
- Eigene Antraege und zugehoerige Informationen lesen.
- Keine lokale Passwortaenderung.
- Keine selbststaendige Fachrollenzuweisung.

Die anwendungsspezifischen ADMIN-Autorisierungen bleiben
in `SMARTACCESS_ADMIN` definiert.

Die drei fachlichen Anwendungsrollen bleiben unveraendert.
Die Antrags- und Genehmigungsfunktion wird in Phase 9
freigegeben und abgesichert.
