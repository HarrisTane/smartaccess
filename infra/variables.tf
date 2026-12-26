variable "project_name" {
  description = "Namenspräfix für die SmartAccess-Ressourcen."
  type        = string
  default     = "smartaccess"
}

variable "node_names" {
  description = "Namen der drei geplanten Kubernetes-Nodes."
  type        = list(string)
  default     = ["cp01", "worker01", "worker02"]
}


variable "ssh_allowed_cidr" {
  description = "Erlaubtes IPv4-Quellnetz für SSH-Zugriffe."
  type        = string
  nullable    = false

  validation {
    condition     = try(cidrnetmask(var.ssh_allowed_cidr) != "0.0.0.0", false)
    error_message = "Ein gültiges IPv4-CIDR ohne vollständige Netzfreigabe ist erforderlich."
  }
}


variable "private_subnet_cidr" {
  description = "CIDR des privaten SmartAccess-Subnetzes."
  type        = string
}

variable "dns_nameservers" {
  description = "DNS-Server für die VMs."
  type        = list(string)
  default     = []
}

variable "external_network_id" {
  description = "ID des externen OpenStack-Netzwerks."
  type        = string
}

variable "image_id" {
  description = "OpenStack-Image-ID für alle drei Linux-VMs."
  type        = string
}

variable "ssh_keypair_name" {
  description = "Name eines vorhandenen OpenStack-SSH-Keypairs."
  type        = string
}

variable "node_flavor_ids" {
  description = "OpenStack-Flavor-ID je Node."
  type        = map(string)
}

variable "team_ssh_public_keys" {
  description = "Zusätzliche öffentliche SSH-Schlüssel der Teammitglieder."
  type        = list(string)
  default     = []
}