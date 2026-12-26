# Eigener Netzwerkport für jeden Node

resource "openstack_networking_port_v2" "node" {
  for_each = toset(var.node_names)

  name       = "${var.project_name}-${each.key}-port"
  network_id = openstack_networking_network_v2.private.id

  admin_state_up = true
  security_group_ids = concat(
    [openstack_networking_secgroup_v2.nodes.id],
    each.key == "cp01" ? [
      openstack_networking_secgroup_v2.vpn_ssh.id
    ] : []
  )

  fixed_ip {
    subnet_id = openstack_networking_subnet_v2.private.id
  }
}

# Drei virtuelle Maschinen: cp01, worker01, worker02

resource "openstack_compute_instance_v2" "node" {
  for_each = toset(var.node_names)

  lifecycle {
    ignore_changes = [
      user_data
    ]
  }

  name      = "${var.project_name}-${each.key}"
  image_id  = var.image_id
  flavor_id = var.node_flavor_ids[each.key]
  key_pair  = var.ssh_keypair_name

  network {
    port = openstack_networking_port_v2.node[each.key].id
  }

  user_data = templatefile("${path.module}/cloud-init/node.yaml.tftpl", {
    hostname             = "${var.project_name}-${each.key}"
    team_ssh_public_keys = var.team_ssh_public_keys
  })
}
