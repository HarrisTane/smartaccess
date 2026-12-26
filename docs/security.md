# SmartAccess – Sicherheitskonzept

## 1. Überblick

SmartAccess ist ein IAM-Self-Service-Portal für zeitlich befristete Zugriffsrechte. Das Sicherheitskonzept basiert auf Least Privilege, RBAC, Separation of Duties und Nachvollziehbarkeit.

Die lokale IAM-Umgebung, die OpenStack-Infrastruktur und der RKE2-Kubernetes-Cluster sind eingerichtet. Keycloak und midPoint sind über Helm im Kubernetes-Cluster bereitgestellt. Die fachlichen IAM-Prozesse stehen noch aus.

## 2. IAM-Sicherheit

Anforderungen an das Zielsystem:

- **RBAC und Least Privilege:** Zugriff ausschließlich über erforderliche Rollen und Berechtigungen.
- **Separation of Duties:** Keine Selbstgenehmigung von Zugriffsanträgen.
- **Zeitliche Begrenzung:** Automatischer Entzug abgelaufener Berechtigungen.
- **Auditierung:** Nachvollziehbare Protokollierung aller Anträge, Entscheidungen und Berechtigungsänderungen.

Die grundlegende RBAC- und MFA-Implementierung wurde in Phase 8 lokal getestet. Genehmigungstrennung, befristete Fachberechtigungen und die vollständige Workflow-Auditierung stehen noch aus.

## 3. Container- und CI-Sicherheit

Lokal umgesetzt:

- Keycloak 26.8.4 als Multi-Stage-Image mit Eclipse Temurin 21 Alpine.
- Basisimages mit festen SHA-256-Digests.
- Aktualisierung der Betriebssystempakete beim Image-Build.
- Non-Root-Ausführung mit UID und GID 1000.
- Getrennte PostgreSQL-Datenbanken.
- Funktionsfähiger, lesbarer Java-Truststore.
- Lokale Anwendungsports auf `127.0.0.1` beschränkt.

Automatisierte Sicherheitsprüfungen:

- Prüfung der Benutzerrechte und des Java-Truststores.
- Trivy-Scan der Betriebssystempakete und Java-Bibliotheken.
- Blockierung aller HIGH- und CRITICAL-Befunde ohne Sicherheitsausnahmen.
- Minimale Workflow-Berechtigungen.

Der lokale Scan des vollständigen Keycloak-Images meldet 0 HIGH- und 0 CRITICAL-Befunde.

Die angepasste GitHub-Pipeline wurde auf dem Phase-7-Branch erfolgreich ausgeführt.

## 4. OpenStack- und Netzwerksicherheit

- Drei Ubuntu-24.04-VMs in einem privaten Netzwerk.
- Floating IP ausschließlich für die Control Plane.
- SSH über Hochschul-VPN und SSH-Schlüssel.
- Passwortbasierte SSH-Anmeldung deaktiviert.
- VPN-SSH ausschließlich über `smartaccess-vpn-ssh` an cp01.
- Konfiguriertes Quellnetz: `10.248.0.0/19`, abgeleitet aus der VPN-Routing-Tabelle.
- Worker-Zugriff über cp01 als Jump Host.
- Individuelle SSH-Schlüssel bei gemeinsamem Linux-Konto `ubuntu`.
- Die ausschließliche Zuordnung des CIDR zum VPN-Adresspool ist noch nicht offiziell bestätigt.
- CIDR-Validierung verhindert ungültige IPv4-Netze und vollständige IPv4-Freigaben.
- Interne SSH- und RKE2-Kommunikation über Security-Group-Regeln.

SSH wurde nach dem Neuaufbau am 15.12.2026 erfolgreich getestet. Die SSH-Zugänge aller Teammitglieder wurden bestätigt. Cloud-init und CIDR-Validierung wurden beim vorherigen Deployment geprüft.

Die SSH-Schlüsselverwaltung ist in [operations.md](operations.md) dokumentiert.

## 5. Zugangsdaten und Terraform-State

- Individuelle OpenStack- und temporäre AWS-Zugangsdaten.
- Aktive TLS-Zertifikatsprüfung.
- AWS-S3-Backend mit Versionierung und SSE-S3-Verschlüsselung.
- Öffentlicher Bucket-Zugriff vollständig blockiert.
- Technisch geprüftes State-Locking mit `use_lockfile = true`.
- Geschützte State-Backups außerhalb des Repositories.
- Keine Zugangsdaten, privaten Schlüssel, `.env`-Dateien, `terraform.tfvars`, States oder gespeicherten Terraform-Pläne im Repository.

Konkurrierende Terraform-Ausführungen wurden erfolgreich blockiert. State-Versionierung und isolierter Restore wurden nachgewiesen.

Der gemeinsame AWS-Teamzugriff und die langfristige Verfügbarkeit des Learner Labs stehen noch aus.

Betriebsverfahren: [operations.md](operations.md).

## 6. Kubernetes-Sicherheit

### Netzwerkfreigaben

Die interne Kommunikation ist über die Security Group `smartaccess-nodes` auf deren Mitglieder beschränkt.

| Port | Protokoll | Verwendung |
|---|---|---|
| 22 | TCP | Internes SSH |
| 6443 | TCP | Kubernetes-API |
| 9345 | TCP | RKE2 Supervisor |
| 10250 | TCP | Kubelet |
| 8472 | UDP | Flannel VXLAN |

Die tatsächlichen Security Groups und deren Zuordnung wurden am 20.12.2026 unabhängig geprüft.

- Die Kubernetes-API ist nicht allgemein extern freigegeben.
- Calico-Port 9099 lauscht ausschließlich auf localhost.
- Traefik verwendet HostPorts 80 und 443. Dafür bestehen keine eingehenden Security-Group-Freigaben.
- Weitere Freigaben erfolgen ausschließlich bei nachgewiesenem Bedarf.

### Administrativer Zugriff

- Zugriff über Hochschul-VPN und SSH-Tunnel.
- Aktive TLS-Zertifikatsprüfung.
- Server-kubeconfig mit Dateimodus `0600` und Eigentümer `root:root`.
- Lokale kubeconfig-Dateien geschützt außerhalb des Repositories speichern.
- Temporäre Zugangsdaten nach ihrer Verwendung entfernen.

Die administrative kubeconfig besitzt weitreichende Cluster-Berechtigungen und darf nicht an gewöhnliche Anwendungsbenutzer weitergegeben werden.

### Bootstrap-Tokens

Für den Beitritt der Worker werden individuelle, kurzlebige Bootstrap-Tokens verwendet.

- Geschützte Übertragung ohne Ausgabe in Protokollen.
- Speicherung mit Dateimodus `0600` und Eigentümer `root:root`.
- Löschen der Bootstrap-Tokens nach erfolgreichem Beitritt.

Der Wiederanlauf beider Worker nach dem Löschen ihrer Bootstrap-Tokens wurde erfolgreich getestet.

### Cluster-Backups

Die lokalen etcd-Snapshots besitzen den Dateimodus `0600` und gehören `root:root`.

Snapshots und Server-Tokens müssen vor unberechtigtem Zugriff geschützt werden. Lokale Snapshots allein schützen nicht vor einem Verlust des VM-Datenträgers.

Installations-, Zugriffs- und Wiederherstellungsverfahren sind in [operations.md](operations.md) dokumentiert.

## 7. Sicherheit des Cloud-Deployments – Phase 7

Stand 22.12.2026 – Issue #22

### HTTPS und TLS

Der administrative Anwendungszugriff erfolgt über das Hochschul-VPN, einen SSH-Tunnel zur Kubernetes-API und eine lokale Portweiterleitung zum Traefik-Service.

| Anwendung | HTTPS-Adresse |
|---|---|
| Keycloak | `https://keycloak.smartaccess.test:18443/admin/` |
| midPoint | `https://midpoint.smartaccess.test:18443/midpoint/` |

- Traefik übernimmt die TLS-Terminierung.
- Beide Ingress-Ressourcen verwenden den EntryPoint `websecure`.
- Eine projektinterne Zertifizierungsstelle signiert das Serverzertifikat.
- Das Serverzertifikat enthält beide DNS-Namen als Subject Alternative Names.
- Das TLS-Secret `smartaccess-tls` enthält das Serverzertifikat und den zugehörigen privaten Schlüssel.
- Der private Schlüssel der Zertifizierungsstelle verbleibt außerhalb des Clusters und des Repositories.
- Die Zertifikatsprüfung wurde für beide DNS-Namen erfolgreich durchgeführt.
- Für den Anwendungszugriff wurden keine zusätzlichen externen OpenStack-Ports freigegeben.

Die Anmeldung an beiden Administrationsoberflächen über HTTPS wurde erfolgreich getestet.

Die Kommunikation zwischen Traefik und den internen Anwendungsdiensten erfolgt über HTTP. Eine durchgängige TLS-Verschlüsselung innerhalb des Clusters ist noch nicht umgesetzt.

#### SHA-256-Fingerabdruck der internen CA

Stand: 25.12.2026

Zertifikat: `smartaccess-ca.crt`

SHA-256-Fingerabdruck:

    F9:72:4E:6B:98:42:39:25:C2:B3:DB:C5:C8:77:F4:51:AC:83:19:A3:20:F0:8D:57:9A:EB:DB:29:66:4B:0C:D7

Lokale Überprüfung:

    openssl x509 -in "$HOME/.smartaccess/tls/smartaccess-ca.crt" -noout -fingerprint -sha256

Den Fingerabdruck des separat erhaltenen CA-Zertifikats
vor der Verwendung mit dem dokumentierten Wert vergleichen.

Bei einem Zertifikatswechsel ist der Fingerabdruck zu
aktualisieren und erneut unabhängig zu prüfen.

Private Schlüssel und Passphrasen dürfen nicht im
Repository gespeichert werden.

### Kubernetes Secrets

Die Helm-Charts referenzieren bestehende Kubernetes Secrets. Die Zugangsdaten werden außerhalb der versionierten Helm-Werte bereitgestellt.

| Secret | Verwendung |
|---|---|
| `keycloak-db-secret` | PostgreSQL-Zugangsdaten für Keycloak |
| `midpoint-db-secret` | PostgreSQL-Zugangsdaten für midPoint |
| `keycloak-admin-secret` | Initialer administrativer Zugang zu Keycloak |
| `midpoint-admin-secret` | Initialer administrativer Zugang zu midPoint |
| `smartaccess-tls` | TLS-Serverzertifikat und privater Schlüssel |

Passwörter, private Schlüssel und Secret-Inhalte dürfen weder im Repository noch in Pull Requests oder Testprotokollen veröffentlicht werden.

Die initialen Administratorpasswörter müssen die jeweiligen Passwortrichtlinien erfüllen. Eine nachträgliche Änderung eines Bootstrap-Secrets aktualisiert ein bereits bestehendes Administratorkonto nicht automatisch.

Eine automatisierte Secret-Rotation und die Verschlüsselung der Kubernetes Secrets im Datenspeicher sind noch zu prüfen.

### Netzwerksegmentierung

Die Anwendungen und Datenbanken verwenden interne ClusterIP-Services.

Vier Kubernetes NetworkPolicies im Namespace `smartaccess` beschränken den eingehenden Datenverkehr.

| NetworkPolicy | Erlaubte Quelle | Ziel | Port |
|---|---|---|---|
| `keycloak-db-ingress` | Keycloak | Keycloak PostgreSQL | 5432/TCP |
| `midpoint-db-ingress` | midPoint | midPoint PostgreSQL | 5432/TCP |
| `keycloak-ingress` | Traefik | Keycloak | 8080/TCP |
| `midpoint-ingress` | Traefik | midPoint | 8080/TCP |

Die Traefik-Regeln kombinieren Namespace- und Pod-Selektoren. Die Datenbankregeln verwenden anwendungsspezifische Pod-Labels innerhalb des Namespace `smartaccess`.

Die Regeln beschränken den eingehenden Pod-Verkehr. Eine allgemeine Einschränkung des ausgehenden Netzwerkverkehrs ist noch nicht eingerichtet.

### Ergebnisse der Netzwerkprüfungen

| Verbindung | Ergebnis |
|---|---|
| Keycloak zu Keycloak PostgreSQL | Erfolgreich |
| Keycloak zu midPoint PostgreSQL | Timeout wie erwartet |
| midPoint zu midPoint PostgreSQL | Erfolgreich |
| midPoint zu Keycloak PostgreSQL | Timeout wie erwartet |
| Traefik zu Keycloak | HTTPS-Zugriff erfolgreich |
| Traefik zu midPoint | HTTPS-Zugriff erfolgreich |

Am 22.12.2026 wurde ein zusätzlicher Negativtest mit einem temporären Pod ohne passende Freigabe-Labels im Namespace `smartaccess` durchgeführt.

| Ziel | DNS-Auflösung | TCP-Verbindung |
|---|---|---|
| keycloak:8080 | Erfolgreich | Timeout wie erwartet |
| midpoint:8080 | Erfolgreich | Timeout wie erwartet |
| keycloak-db:5432 | Erfolgreich | Timeout wie erwartet |
| midpoint-db:5432 | Erfolgreich | Timeout wie erwartet |

Alle vier Verbindungsversuche wurden wie erwartet durch Zeitüberschreitung beendet. Die DNS-Auflösung funktionierte für alle vier Services.

Der Test-Pod wurde anschließend erfolgreich entfernt.

### Datenbanksicherheit

- Zwei getrennte PostgreSQL-16-Instanzen.
- Separate Datenbankbenutzer für Keycloak und midPoint.
- Anwendungsbenutzer ohne SUPERUSER-, CREATEDB- und CREATEROLE-Berechtigungen.
- Verbindung der Anwendungen über die jeweils zugehörigen Datenbank-Secrets.
- Keine direkte externe Veröffentlichung der PostgreSQL-Services.
- Getrennte persistente Volumes mit der Reclaim-Policy `Retain`.

### Datensicherung und Wiederherstellung

Am 22.12.2026 wurden beide PostgreSQL-Datenbanken mit pg_dump im Custom-Format gesichert.

- Ablage der Sicherungen außerhalb des Git-Repositories.
- Dateiberechtigungen `0600`.
- Integritätsprüfung mittels SHA-256.
- Erfolgreiche Wiederherstellung beider Datenbanken in einer isolierten PostgreSQL-16-Instanz ohne Netzwerkzugriff.
- Prüfung des Keycloak-Realm, des midPoint-Administratorkontos und der Schema-Versionen.
- Erfolgreiche Persistenzprüfung nach kontrollierten Neustarts beider Datenbank-Pods.

Die erstellten Datenbank-Dumps sind nicht separat verschlüsselt. Sie enthalten schützenswerte Anwendungsdaten und müssen entsprechend gesichert werden.

Die Datenbank-Backups umfassen weder das vollständige midPoint-Home-Verzeichnis noch Kubernetes Secrets oder private TLS-Schlüssel.

### Verbleibende Risiken

- Lokale Datenspeicherung mit Abhängigkeit von worker01.
- Keine Hochverfügbarkeit der Datenbanken und Anwendungen.
- Manuelle Zertifikatserneuerung und Verwaltung der Vertrauensstellung.
- Fehlende automatische Secret-Rotation.
- Keine vollständige interne TLS-Verschlüsselung.
- Fehlende automatisierte und verschlüsselte externe Datensicherung.
- Vollständige Wiederherstellung der gesamten Anwendungsumgebung noch nicht getestet.

## 8. Offene Sicherheitsmaßnahmen

- Gemeinsamen AWS-Teamzugriff und langfristige Backend-Verfügbarkeit sicherstellen.
- Weiteres Betriebssystem-Hardening und kontrollierte Updates.
- Erweiterte Secret-Verwaltung, Zugriffskontrolle und automatische Rotation.
- Interne TLS-Verschlüsselung und zusätzliche Netzwerkprüfungen.
- Externe Cluster-Backups, automatisierte Anwendungsbackups und regelmäßige Restore-Tests.
- Sicherheitsprüfung der IAM-Workflows und Audit-Protokollierung.

## 9. Weiterführende Dokumentation

- [Architektur](architecture.md)
- [Betrieb und Terraform](operations.md)
- [CI/CD](ci-cd.md)
- [Technische Entscheidungen](decisions.md)

## 10. Lokale IAM-Sicherheit – Phase 8

### Authentifizierung

- Keycloak-Selbstregistrierung deaktiviert.
- Brute-Force-Schutz aktiviert.
- MFA über TOTP für alle SmartAccess-Anwendungsrollen konfiguriert.
- Gültiger OTP-Code und Ablehnung eines falschen Codes getestet.
- OIDC-Anmeldung an midPoint lokal erfolgreich getestet.

### Autorisierung

USER und APPROVER erhalten den Self-Service-Zugang.
Administrative Benutzerlisten waren für beide Rollen
über direkte GUI-Aufrufe nicht zugänglich (HTTP 403).

SMARTACCESS_ADMIN besitzt administrative Lesezugriffe
und eingeschränkte Schreibrechte für Vorname, Nachname,
Anzeigename und E-Mail-Adresse normaler Benutzer und Genehmiger.

Andere SmartAccess-Administratoren und technische
Administratorkonten sind von dieser Schreibautorisierung
ausgeschlossen. Die entsprechenden GUI-Prüfungen waren erfolgreich.

identityId und fremde Passwortfelder waren in den
geprüften Benutzeroberflächen schreibgeschützt.

Der Provisionierungsclient besitzt die Clientrollen
manage-users, view-realm und view-clients in realm-management.

### Secrets und Tests

Client Secrets werden nicht in den XML-Templates gespeichert.
Die lokale Initialisierung übernimmt sie zur Laufzeit.

Die statischen Prüfungen der IAM-Dateien und bekannter
Token- und Schlüsselmuster waren erfolgreich.

### Verbleibende Sicherheitsprüfungen

- Negative Backend-Autorisierungstests und Rollenzuweisungen.
- Prüfung alternativer Anmeldewege und lokaler Passwortvergabe.
- Ablösung des temporären Keycloak-Bootstrap-Administrators.
- Prüfung der administrativen Leseautorisierungen.
- Vollständige Überprüfung der Service-Account-Berechtigungen.
- OIDC und MFA in der neu bereitgestellten Umgebung.
- IAM-Kommunikation und TLS-Vertrauen im Kubernetes-Cluster.
- Aktualisierung und erneute Bewertung der Image-Sicherheitsbefunde.
- Vollständiger Secret-Scan einschliesslich Git-Historie.

Die lokale Konfigurationsprüfung ersetzt keine vollständige
Sicherheitsabnahme.

## Abschliessendes IAM-Hardening

- TOTP-MFA fuer USER, APPROVER und ADMIN.
- Exakte Redirect-URI des OIDC-Clients.
- Keine Wildcard-Redirects der SmartAccess-Clients.
- Direct Access Grants und Implicit Flow deaktiviert.
- Provisionierungsclient ohne interaktive Anmeldung.
- Keine effektive realm-admin-Rolle des Service Accounts.
- Eingeschraenkte Self-Service-Basisrolle.
- Lokale GUI-, REST- und Actuator-Authentifizierungssequenzen
  durch requireAssignmentTarget auf Superuser beschraenkt.
- Technischer REST-Wiederherstellungszugang erfolgreich geprueft.

Die GUI-Negativtests lieferten HTTP 403 fuer gesperrte
Self-Service-Seiten. SSO und MFA wurden fuer alle drei
Anwendungsrollen praktisch bestaetigt.

Verbleibende Einschraenkungen:

- Sichtbare Dashboard-Elemente koennen auf gesperrte Seiten
  verweisen. Die Darstellung wird nachrangig bereinigt.
- Separate Negativtests der lokalen Authentifizierungswege
  und vollstaendige Backend-Autorisierungstests stehen aus.
- Die Secret-Scans sind musterbasierte Pruefungen und
  garantieren keine vollstaendige Geheimnisfreiheit.
- Die lokale IAM-Konfiguration ist noch nicht vollstaendig
  in das Kubernetes-Deployment integriert.
