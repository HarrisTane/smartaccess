terraform {
  backend "s3" {
    bucket       = "smartaccess-cloudserv4-terraform-state-20261221"
    key          = "smartaccess/terraform.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true
  }
}
