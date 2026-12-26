provider "openstack" {
  # Authentifizierung über lokale OS_*-Umgebungsvariablen
  # oder eine lokal konfigurierte OpenStack-Cloud.
  # Keine Zugangsdaten im Terraform-Code speichern.

  auth_url = "https://private-cloud.informatik.hs-fulda.de:5000/v3/"

  endpoint_overrides = {
    identity = "https://private-cloud.informatik.hs-fulda.de:5000/v3/"
  }
}