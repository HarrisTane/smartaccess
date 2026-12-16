# kubectl von einem Windows-Rechner

Voraussetzungen: Hochschul-VPN, autorisierter SSH-Schlüssel und `kubectl`.

1. Zugangsdatei von `cp01` außerhalb des Repositorys ablegen. Sie enthält einen privaten Schlüssel und darf nie ins Repository oder in Protokolle:

   ```powershell
   New-Item -ItemType Directory -Force $HOME\.kube | Out-Null
   ssh ubuntu@10.32.6.176 "sudo cat /etc/rancher/rke2/rke2.yaml" | Out-File -Encoding ascii $HOME\.kube\smartaccess-rke2.yaml
   ```

   `-Encoding ascii` ist in Windows PowerShell 5.1 nötig, sonst kann `kubectl` die Datei nicht lesen.

2. SSH-Tunnel zum API-Server öffnen und das Fenster offen lassen:

   ```powershell
   ssh -N -L 6443:127.0.0.1:6443 ubuntu@10.32.6.176
   ```

3. In einem zweiten Fenster `kubectl` benutzen:

   ```powershell
   $env:KUBECONFIG = "$HOME\.kube\smartaccess-rke2.yaml"
   kubectl get nodes
   ```

Der API-Server (Port 6443) ist nicht öffentlich freigegeben, der Zugriff läuft nur durch den Tunnel. Die TLS-Prüfung ist aktiv: Die Datei enthält `certificate-authority-data` und kein `insecure-skip-tls-verify`. Getestet am 16.12.2026 mit `kubectl v1.36.1` gegen den Cluster `v1.37.3+rke2r1`, alle drei Nodes waren `Ready`.

Nach dem Test den Tunnel mit `Strg+C` beenden. Die Datei im Benutzerordner liegt nur lokal und ist nie Teil des Repositorys.