# Zusammenarbeit im SmartAccess-Team

- **Person A** – `@HarrisTane`
- **Person B** – `@Sr-Hr20`
- **Person C** – `@newspringh`

Wir arbeiten die Implementierungs-Roadmap in der vereinbarten Reihenfolge ab. Beim Start jeder Phase halten wir im zugehörigen GitHub-Issue fest, wer koordiniert, wer eine Teilaufgabe übernimmt und wer den Pull Request prüft.

| Rolle | Aufgabe |
| --- | --- |
| Koordination | Klärt das Ziel der Phase, pflegt das Issue, übernimmt einen Teil der Umsetzung und führt die Beiträge zusammen. |
| Umsetzung | Übernimmt eine konkrete Teilaufgabe und dokumentiert, wie sie geprüft wurde. |
| Review | Prüft den Pull Request anhand des Issues und stimmt zu oder bittet um Änderungen. |

Wir wechseln die Rollen über die Phasen hinweg, damit alle drei praktisch an verschiedenen Teilen des Projekts arbeiten und Reviews übernehmen.

| Phase | Implementierungsphase | Koordination | Umsetzung | Review |
| --- | --- | --- | --- | --- |
| 01 | Repository und Zusammenarbeit | A | A | B oder C |
| 02 | midPoint lokal mit Docker Compose | A | B | C |
| 03 | Eigenes Multi-Stage-Image | C | A | B |
| 04 | CI-Grundlagen mit GitHub Actions | A | C | B |
| 05 | Terraform und cloud-init | B | A | C |
| 06 | RKE2-Kubernetes-Cluster | C | B | A |
| 07 | Helm und Cloud-Deployment | A | C | B |
| 08 | IAM-Datenmodell und Rollen | B | A | C |
| 09 | Zugriffsanträge und Genehmigungen | C | B | A |
| 10 | Keycloak-Provisionierung und Ablauf | A | C | B |
| 11 | CI/CD vervollständigen (dev und staging) | B | A | C |
| 12 | Prometheus und Grafana | C | B | A |
| 13 | Sicherheit und Betriebstests | A | C | B |
| 14 | End-to-End-Abnahme | B | A | C |
| 15 | Dokumentation und Abgabe | C | B | A |
