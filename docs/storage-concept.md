# Storage-Konzept für PostgreSQL (Entwurf)

## Ist-Stand

Der Cluster hat keine StorageClass (`kubectl get storageclass`: `No resources found`, geprüft am 17.12.2026). Ein Pod mit einer PersistentVolumeClaim für PostgreSQL bliebe deshalb im Status `Pending`.

## Entscheidung für Phase 7

`local-path-provisioner` (Rancher). Die Daten liegen im Verzeichnis `/opt/local-path-provisioner` auf der Systemplatte des Nodes, auf dem der Pod läuft. PostgreSQL wird an `worker01` gebunden, weil dort mehr RAM frei ist (siehe Ressourcenbewertung im PR #20).

Die Standard-StorageClass hat die Reclaim-Policy `Delete`: Wird die Claim gelöscht, werden die Daten gelöscht. Für PostgreSQL ist deshalb eine eigene StorageClass mit `Retain` vorgesehen. Das ist noch nicht getestet.

## Einschränkungen

- Die Daten hängen am Node. Fällt die VM aus oder wird sie neu erstellt, sind die Daten ohne Backup weg.
- Ein Datenbank-Backup (zum Beispiel `pg_dump`, regelmäßig) ist Pflicht und in Phase 7 umzusetzen.
- Die Systemplatten der VMs sind 80 GB (`cp01`, `worker01`) und 40 GB (`worker02`). Für Keycloak und midPoint reicht das voraussichtlich, die Datenmengen sind zu prüfen.

## Ausbaustufe

OpenStack Cinder (CSI): Das Projekt CloudServ4 hat Kontingent für 20 Datenträger und 500 GB, und die Dashboard-Seite für Datenträger ist vorhanden. Ob das Anlegen und Anhängen von Datenträgern in CloudServ4 funktioniert, ist nicht getestet.

## Noch zu klären

- Version von `local-path-provisioner` bei der Installation festlegen.
- Entscheidung: Sara (Umsetzung Phase 6). Harris hat die Wahl der Lösung an die Umsetzung übertragen (WhatsApp, 18.12.2026). Rückmeldungen von Harris und Hassan sind willkommen.