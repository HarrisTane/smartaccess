# Technische Entscheidungen

| Entscheidung | Begründung |
|---|---|
| Keycloak statt Microsoft Entra ID | Selbst hostbarer Identity Provider |
| midPoint als führendes System | Zentrale Identity Governance |
| Getrennte Datenbanken | Unabhängige Datenhaltung |
| UUID v4 als identityId | Systemübergreifende Korrelation |
| SMARTACCESS_-Präfix | Vermeidung von Systemrollenkonflikten |
| Keycloak-Multi-Stage-Image | Gezielte Sicherheitskorrekturen |
| Terraform mit Remote-State | Gemeinsame Infrastrukturverwaltung |
| OpenStandia Connector 2.0.0 mit Patch | Vollständige Benutzerattribute |

## Connector-Patch

Die ursprüngliche Benutzersuche verwendet
briefRepresentation=true. Dadurch fehlt identityId.

Der Patch setzt den Parameter an beiden betroffenen
Suchstellen auf false.

Patch, Quellcode-Revision und Build-Skript liegen unter
`app/midpoint/connectors/`.

Ein Neubau wurde erfolgreich durchgeführt.
Byteidentische Builds und die Upstream-Tests sind
nicht nachgewiesen.
