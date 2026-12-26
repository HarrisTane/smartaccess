# Sicherheit

## IAM

Zielanforderungen: Least Privilege, RBAC,
Separation of Duties, keine Selbstgenehmigung,
befristete Berechtigungen und Auditierung.

Die vollständige technische Durchsetzung steht aus.

## Lokale Maßnahmen

- Keine Selbstregistrierung in Keycloak.
- Brute-Force-Schutz aktiviert.
- identityId nicht durch Benutzer bearbeitbar.
- Lokale Ports ausschließlich an 127.0.0.1.
- Secrets in lokaler Konfiguration, nicht in Git.
- Ausschließlich synthetische Testidentitäten.
- Keine globalen Keycloak-Adminrechte durch
  die fachliche SmartAccess-ADMIN-Rolle vorgesehen.

Der Provisioning-Service-Account besitzt manage-users,
view-realm und view-clients in realm-management.

## Container-Sicherheit

Trivy blockiert nicht ausgenommene HIGH- und
CRITICAL-Befunde. Das Multi-Stage-Image enthält
gezielte Bibliotheks- und Paketkorrekturen.

## Sicherheitsausnahme

CVE-2026-91403 ist in `.trivyignore` dokumentiert.
Die Red-Hat-Mitigation wird durch CA-Paket- und
Java-Truststore-Prüfungen kontrolliert.

Das Restrisiko bleibt bestehen. Bei Image-Updates
oder neuen Herstellerinformationen ist die Ausnahme
erneut zu bewerten.

## Noch offen

HTTPS, MFA, Cloud-Secret-Verwaltung, Ablösung des
temporären Bootstrap-Administrators, Hardening und
vollständige Sicherheitsabnahme.
