resource "openstack_networking_secgroup_v2" "nodes" {
  name                 = "${var.project_name}-nodes"
  description          = "Security Group for SmartAccess nodes"
  delete_default_rules = true
}

# Separate Security Group für den VPN-Zugang
resource "openstack_networking_secgroup_v2" "vpn_ssh" {
  name                 = "${var.project_name}-vpn-ssh"
  description          = "SSH access from university VPN"
  delete_default_rules = true
}

# SSH aus dem Hochschul-VPN
resource "openstack_networking_secgroup_rule_v2" "ssh" {
  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "tcp"
  port_range_min    = 22
  port_range_max    = 22
  remote_ip_prefix  = var.ssh_allowed_cidr
  security_group_id = openstack_networking_secgroup_v2.vpn_ssh.id
}

# Interne RKE2-TCP-Kommunikation
resource "openstack_networking_secgroup_rule_v2" "rke2_tcp" {
  for_each = toset(["6443", "9345", "10250"])

  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "tcp"
  port_range_min    = tonumber(each.value)
  port_range_max    = tonumber(each.value)
  remote_group_id   = openstack_networking_secgroup_v2.nodes.id
  security_group_id = openstack_networking_secgroup_v2.nodes.id
}

# Interne Flannel-VXLAN-Kommunikation
resource "openstack_networking_secgroup_rule_v2" "flannel" {
  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "udp"
  port_range_min    = 8472
  port_range_max    = 8472
  remote_group_id   = openstack_networking_secgroup_v2.nodes.id
  security_group_id = openstack_networking_secgroup_v2.nodes.id
}

# Ausgehende IPv4-Verbindungen
resource "openstack_networking_secgroup_rule_v2" "egress" {
  direction         = "egress"
  ethertype         = "IPv4"
  remote_ip_prefix  = "0.0.0.0/0"
  security_group_id = openstack_networking_secgroup_v2.nodes.id
}

resource "openstack_networking_secgroup_rule_v2" "ssh_internal" {
  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "tcp"
  port_range_min    = 22
  port_range_max    = 22
  security_group_id = openstack_networking_secgroup_v2.nodes.id
  remote_group_id   = openstack_networking_secgroup_v2.nodes.id
}
