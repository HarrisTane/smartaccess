# IAM-Datenmodell

## Anwendungsrollen

| Keycloak | midPoint | Verantwortung |
|---|---|---|
| USER | SMARTACCESS_USER | Zugriffsanträge |
| MANAGER | SMARTACCESS_MANAGER | Organisatorische Genehmigung |
| APPROVER | SMARTACCESS_APPROVER | Fachliche Genehmigung |
| ADMIN | SMARTACCESS_ADMIN | Eingeschränkte IAM-Verwaltung |

Alle vier Anwendungsrollen erben die technische Basisrolle
SMARTACCESS_SELF_SERVICE. Anwendungsrollen sind nicht
selbst beantragbar und vergeben keine Fachberechtigungen.

Genehmigungsautorisierungen werden erst in Phase 9 aktiviert.

## Berechtigungskatalog und hierarchisches RBAC

| Bereich | Einzelberechtigungen | Fachrollen |
|---|---:|---:|
| IT | 30 | 5 |
| Finanzen | 30 | 5 |
| Personal | 30 | 5 |
| Gesamt | 90 | 15 |

Einzelberechtigungen repräsentieren simulierte Lizenzen,
Anwendungen, Ordner und Datenzugriffe. Fachrollen bündeln
Einzelberechtigungen über midPoint-Inducements.

Der zentrale Katalog befindet sich unter
app/midpoint/catalog/catalog.json.

Die generierten Rollen besitzen deterministische OIDs.
Es entstehen keine echten Lizenzkosten.

## Organisation

Die native midPoint-Organisationshierarchie umfasst eine
übergeordnete Organisation und drei Teams.

| Team | Teamleiter |
|---|---|
| IT | it-manager |
| Finanzen | finance-manager |
| Personal | hr-manager |

Organisatorische Zuständigkeit und fachliche
Genehmigungsberechtigung sind voneinander getrennt.

Die Organisation wird unter
app/midpoint/organization/organization.json definiert.

## Fachliche Regeln

| ID | Regel | Anforderung |
|---|---|---|
| R01 | RBAC | Anwendungsrollen, Fachrollen und Einzelberechtigungen trennen. |
| R02 | Organisation und Katalog | Eindeutige Zuständigkeiten und Berechtigungsmetadaten. |
| R03 | Anträge | Einzelberechtigungen und Fachrollen mit Begründung beantragen. |
| R04 | Gültigkeit | Befristete Zuweisungen und erneute Genehmigung bei Verlängerung. |
| R05 | Rollenoptimierung | Ab 80 Prozent Abdeckung Fachrolle empfehlen; Zusatzrechte ausdrücklich genehmigen. |
| R06 | Genehmigung | Zwei aufeinanderfolgende Stufen: Teamleiter und Fachgenehmiger. |
| R07 | Stellvertretung | Autorisierte, zeitlich begrenzte Stellvertretung. |
| R08 | SoD | Selbstgenehmigungsverbot, unterschiedliche Genehmiger, Bereichstrennung und Least Privilege. |
| R09 | Provisionierung | Nur genehmigte Rechte vergeben; Mehrfachzuweisungen berücksichtigen. |
| R10 | Auditierung | Anträge, Empfehlungen, Entscheidungen und Berechtigungsänderungen nachvollziehbar protokollieren. |

Die technische Workflow-Durchsetzung folgt in Phase 9.
Konkrete Gültigkeitsgrenzen und statische SoD-Konflikte
werden vor der Workflow-Implementierung festgelegt.

## Identitäten und Integration

16 synthetische Testidentitäten:

- 2 USER
- 3 MANAGER
- 9 APPROVER
- 2 ADMIN

Keycloak und midPoint verwenden eine gemeinsame UUID v4
als identityId. Die systemweite Erzwingung von Eindeutigkeit
und Unveränderlichkeit bleibt gesondert nachzuweisen.

Keycloak übernimmt SSO, OIDC und MFA.
midPoint verwaltet Identitäten, Organisationen und Rollen.

Die Resource SmartAccess-Keycloak verwendet den
gepatchten OpenStandia Connector 2.0.0.

## Abgrenzung der Phasen

- Phase 8: Identitäts-, Organisations- und Rollenmodell.
- Phase 9: Self-Service, 80-Prozent-Rollenoptimierung,
  zweistufige Genehmigung und technische SoD-Durchsetzung.
- Phase 10: Zielberechtigungen provisionieren, konsolidieren
  und nach Ablauf automatisch entziehen.

## Implementierungsstand

Das erweiterte Datenmodell wurde am 26.12.2026
in einer isolierten Neuinstallation erfolgreich getestet.

Die Originalinstallation mit dem bisherigen Modell
wurde nicht migriert.
