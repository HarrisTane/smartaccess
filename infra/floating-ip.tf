resource "openstack_networking_floatingip_v2" "cp01" {
  pool    = "ext_net"
  port_id = openstack_networking_port_v2.node["cp01"].id

  depends_on = [
    openstack_networking_router_interface_v2.private
  ]
}

output "cp01_floating_ip" {
  value = openstack_networking_floatingip_v2.cp01.address
}
