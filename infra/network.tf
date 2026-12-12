# Privates Netzwerk für die SmartAccess-VMs
resource "openstack_networking_network_v2" "private" {
  name           = "${var.project_name}-private"
  admin_state_up = true
}

# Subnetz mit automatischer IP-Vergabe
resource "openstack_networking_subnet_v2" "private" {
  name            = "${var.project_name}-subnet"
  network_id      = openstack_networking_network_v2.private.id
  cidr            = var.private_subnet_cidr
  ip_version      = 4
  enable_dhcp     = true
  dns_nameservers = var.dns_nameservers
}

# Router zwischen privatem und externem Netzwerk
resource "openstack_networking_router_v2" "main" {
  name                = "${var.project_name}-router"
  external_network_id = var.external_network_id
}

# Verbindung zwischen Router und Subnetz
resource "openstack_networking_router_interface_v2" "private" {
  router_id = openstack_networking_router_v2.main.id
  subnet_id = openstack_networking_subnet_v2.private.id
}
