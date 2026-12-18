# Phase 6 – RKE2-Kubernetes-Cluster

## Architektur und Voraussetzungen

Der Cluster läuft in OpenStack CloudServ4 auf drei Ubuntu-24.04-VMs:
`smartaccess-cp01` (10.77.0.102), `smartaccess-worker01` (10.77.0.242)
und `smartaccess-worker02` (10.77.0.127). Die Control Plane betreibt
embedded etcd. Eine einzelne Control Plane bietet keine Hochverfügbarkeit.

RKE2-Version: `v1.37.3+rke2r1`. CNI: Canal. Pod-CIDR: `10.42.0.0/16`.
Service-CIDR: `10.43.0.0/16`. OpenStack-Subnetz: `10.77.0.0/24`.

Voraussetzungen sind Hochschul-VPN, ein autorisierter SSH-Schlüssel,
sudo auf den VMs und Zugriff auf die benötigten Container-Registries.
Die Worker werden per SSH über `cp01` erreicht.

## Installation und Zugriff

1. `k8s/rke2/install.sh`, `server.yaml` und `agent.yaml` bei Bedarf lokal
   entsprechend der Ziel-VM bereitstellen. Auf `cp01` das Skript mit
   `server` ausführen und `server.yaml` als
   `/etc/rancher/rke2/config.yaml` mit `root:root` und Modus `0600`
   installieren. Danach `rke2-server.service` aktivieren und starten.
2. Auf beiden Workern das Skript mit `agent` ausführen und `agent.yaml`
   mit denselben Dateirechten als `/etc/rancher/rke2/config.yaml`
   installieren. Für jeden Worker auf `cp01` einen eigenen Bootstrap-Token
   mit `rke2 token create` erstellen und ihn über SSH-stdin in
   `/etc/rancher/rke2/join-token` auf dem jeweiligen Worker speichern
   (`root:root`, `0600`). Danach `rke2-agent.service` aktivieren und starten. Die Tokens sind kurzlebig zu wählen (zum Beispiel `--ttl 1h`) und nach dem Beitritt mit `rke2 token delete` zu löschen. Ein beigetretener Worker bleibt auch ohne Token im Cluster und startet nach einem Neustart von `rke2-agent` wieder (getestet am 17.12.2026, Tokens beider Worker gelöscht).
3. Für administratives `kubectl` vom Mac einen SSH-Tunnel über das VPN
   zur Loopback-Adresse des API-Servers auf `cp01` verwenden.
   Die RKE2-kubeconfig bei Bedarf temporär lokal mit Modus `0600`
   ablegen, die TLS-Prüfung aktiv lassen und die Datei nach dem Test
   entfernen. Tokens, private Schlüssel und echte kubeconfigs gehören
   weder ins Repository noch in veröffentlichte Testausgaben.

Bei Verbindungsfehlern zuerst SSH und den Dienststatus prüfen. Für
Startfehler die Logs der betroffenen RKE2-Systemd-Unit mit `journalctl`
prüfen. Bei Netzwerkfehlern den Status von Canal, CoreDNS, Pods und
Service-Endpunkten mit `kubectl` kontrollieren.

## Prüfnachweise vom 16.12.2026

Infrastructure-Basis: `9bfe080`. Die Installation und Tests erfolgten
auf dem laufenden Cluster. Das versionierte Installationsskript bildet
die verwendete Installation ab und wurde lokal mit `bash -n` geprüft.

| Prüfung | Befehl oder Methode | Ergebnis |
|---|---|---|
| Nodes und Systemkomponenten | `kubectl get nodes`, `kubectl get pods -n kube-system` und Status von Canal/CoreDNS | 3 Nodes `Ready`, API und etcd liefen, Canal `3/3`, CoreDNS `2/2` |
| Netzwerk und DNS | Temporäre Pods auf unterschiedlichen Workern, `nslookup` und HTTP per `wget` | Pod-zu-Pod-HTTP und DNS funktionierten. HTTP über den DNS-Namen eines `ClusterIP`-Service funktionierte ebenfalls. Test-Namespaces wurden gelöscht. |
| Administrativer Zugriff | `kubectl get nodes` auf dem Mac über VPN und SSH-Tunnel mit TLS-Prüfung | Alle drei Nodes wurden angezeigt. |
| Neustart | Kontrollierter Neustart der VMs nacheinander, `uptime -s`, `systemctl is-active` und `kubectl wait` | Neue Boot-Zeit auf allen drei VMs. RKE2 startete selbstständig. Alle Nodes waren nach dem Neustart von `cp01` wieder `Ready`. |
| Registry | Temporärer Pod auf `worker01` mit `imagePullPolicy: Always` | `ghcr.io/harristane/smartaccess-keycloak:280ed3d880ca0e126b4aa714f257ae39dfe97511` konnte abgerufen werden. Der Test-Namespace wurde gelöscht. |
| Netzwerkfreigaben | `openstack port show` und `openstack security group rule list` | Nur `cp01` besitzt eine Floating IP. Die dafür zusätzlich zugewiesene Gruppe erlaubt eingehend nur SSH aus `10.248.0.0/19`. Die Gruppe der Nodes begrenzt die internen eingehenden Cluster-Regeln auf Gruppenmitglieder. Für `9099/TCP` wurde keine Regel festgestellt. Der Abgleich mit den Canal-Anforderungen bleibt offen. |

## etcd-Backup und Wiederherstellung

Ein manueller Snapshot wurde mit `rke2 etcd-snapshot save` auf `cp01`
erstellt. Er liegt unter `/var/lib/rancher/rke2/server/db/snapshots/`,
umfasst 21.196.832 Bytes und hat die Rechte `0600 root:root`. Die beim
Snapshot gemeldeten Warnungen betrafen Optionen aus der Serverkonfiguration.
RKE2 meldete anschließend, dass der Snapshot gespeichert wurde.

Für eine Wiederherstellung den passenden Snapshot und den zugehörigen
Server-Token geschützt bereithalten. Im abgestimmten Wartungsfenster den
RKE2-Server stoppen, den einzelnen Server gemäß der offiziellen
RKE2-Anleitung aus dem Snapshot wiederherstellen und nach dem Start
API, etcd und den Status aller Nodes überprüfen. Auf dem laufenden Cluster
wurde keine Wiederherstellung durchgeführt. Der lokale Snapshot allein
deckt einen Verlust des VM-Datenträgers nicht ab.

[Offizielle RKE2-Anleitung zu Backup und Restore](https://docs.rke2.io/datastore/backup_restore)

## Ressourcen und Übergabe an Phase 7

| Node | vCPU | RAM verfügbar | Freier Platz auf dem Root-Dateisystem |
|---|---:|---:|---:|
| cp01 | 4 | 6,2 GiB | 70 G |
| worker01 | 4 | 7,0 GiB | 71 G |
| worker02 | 2 | 3,2 GiB | 32 G |

Die Werte sind eine Momentaufnahme nach der RKE2-Installation. Für die
Helm-Bereitstellung muss das Team die Ressourcenanforderungen der Workloads
prüfen und ein persistentes Storage-Konzept für PostgreSQL festlegen.
Die freie Kapazität der Root-Dateisysteme belegt noch keine verfügbare
StorageClass. Registry-Zugriff und Cluster-Netzwerk wurden nachgewiesen.

## Mitinstallierte Komponenten

RKE2 hat zusätzlich zu Canal und CoreDNS weitere Komponenten im Namespace `kube-system` installiert (Stand 17.12.2026, `kubectl get pods -n kube-system`):

- `rke2-traefik`: Ingress-Controller, läuft als Pod auf allen drei Nodes.
- `rke2-metrics-server`: liefert die Werte für `kubectl top nodes`.
- `rke2-snapshot-controller`: Grundlage für Volume-Snapshots.
- `rke2-coredns-rke2-coredns-autoscaler`: passt die Anzahl der CoreDNS-Pods an.
- `cloud-controller-manager`, `kube-proxy`: Standardkomponenten.

Diese Komponenten belegen Arbeitsspeicher, vor allem auf `worker02`. Zu prüfen: welche Ports Traefik auf den Nodes belegt und ob er für SmartAccess gebraucht wird oder abgeschaltet werden kann.
## Worker neu installieren (getestet am 18.12.2026 mit worker02)

Diese Schritte wurden von vorne bis hinten auf `worker02` ausgeführt. Danach war der Node nach etwa 2,5 Minuten wieder `Ready`. Nicht getestet ist die Neuinstallation der Control Plane (`install.sh server`), sie würde den Cluster und etcd zerstören.

1. Node aus dem Cluster nehmen (auf `cp01`):

   ```bash
   sudo /var/lib/rancher/rke2/bin/kubectl --kubeconfig /etc/rancher/rke2/rke2.yaml drain smartaccess-worker02 --ignore-daemonsets --delete-emptydir-data
   sudo /var/lib/rancher/rke2/bin/kubectl --kubeconfig /etc/rancher/rke2/rke2.yaml delete node smartaccess-worker02
   ```

2. RKE2 auf dem Worker deinstallieren. Das Skript löscht auch `/etc/rancher/rke2`, also `config.yaml` und `join-token`:

   ```bash
   sudo /usr/local/bin/rke2-uninstall.sh
   ```

3. Installationsskript und Konfiguration holen und RKE2 installieren (nach dem Merge den Branchnamen `feat/phase-6-rke2-cluster` in der Adresse durch `main` ersetzen):

   ```bash
   curl -fsSL -o install.sh https://raw.githubusercontent.com/HarrisTane/smartaccess/feat/phase-6-rke2-cluster/k8s/rke2/install.sh
   curl -fsSL -o agent.yaml https://raw.githubusercontent.com/HarrisTane/smartaccess/feat/phase-6-rke2-cluster/k8s/rke2/agent.yaml
   bash install.sh agent
   ```

4. Konfiguration ablegen (auf dem Worker):

   ```bash
   sudo mkdir -p /etc/rancher/rke2
   sudo install -m 0600 -o root -g root agent.yaml /etc/rancher/rke2/config.yaml
   ```

5. Kurzlebiges Token auf `cp01` erzeugen und ohne Anzeige per SSH auf den Worker legen (vom Admin-Rechner aus, das Token wird nie ausgegeben):

   ```bash
   ssh ubuntu@10.32.6.176 "sudo rke2 token create --ttl 1h --description smartaccess-worker02" | ssh -J ubuntu@10.32.6.176 ubuntu@10.77.0.127 "sudo tee /etc/rancher/rke2/join-token > /dev/null && sudo chmod 0600 /etc/rancher/rke2/join-token && sudo chown root:root /etc/rancher/rke2/join-token"
   ```

6. Dienst starten (auf dem Worker) und nach etwa zwei Minuten auf `cp01` prüfen:

   ```bash
   sudo systemctl enable --now rke2-agent.service
   sudo /var/lib/rancher/rke2/bin/kubectl --kubeconfig /etc/rancher/rke2/rke2.yaml get nodes
   ```

7. Token löschen (auf `cp01`). Die Kennung, die ersten sechs Zeichen der ersten Spalte, steht in der Ausgabe von `sudo rke2 token list`:

   ```bash
   sudo rke2 token delete KENNUNG
   ```