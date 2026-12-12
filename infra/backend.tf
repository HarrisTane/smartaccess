terraform {
  backend "s3" {
    bucket = "smartaccess-cloudserv4-tfstate"
    key    = "smartaccess/terraform.tfstate"
    region = "us-east-1"

    endpoints = {
      s3 = "https://s3.private-cloud.informatik.hs-fulda.de"
    }

    use_path_style              = true
    skip_credentials_validation = true
    skip_region_validation      = true
    skip_requesting_account_id  = true
    skip_metadata_api_check     = true

    use_lockfile = true
  }
}
