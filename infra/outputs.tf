output "node_private_ips" {
  description = "Private IP-Adressen der SmartAccess-Nodes."

  value = {
    for name, port in openstack_networking_port_v2.node :
    name => port.all_fixed_ips[0]
  }
}

output "node_names" {
  description = "Namen der drei virtuellen Maschinen."

  value = {
    for name, node in openstack_compute_instance_v2.node :
    name => node.name
  }
}

output "private_network_id" {
  description = "ID des privaten SmartAccess-Netzwerks."
  value       = openstack_networking_network_v2.private.id
}

output "router_id" {
  description = "ID des SmartAccess-Routers."
  value       = openstack_networking_router_v2.main.id
}
