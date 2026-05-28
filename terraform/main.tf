# Minimal setup: enable the APIs the scaffold needs and create the demo dataset.
# This is intentionally small. Production deployment (Cloud Run, service
# accounts, slot reservations) is out of scope for a scaffold — see ARCHITECTURE.md.
#
#   terraform init
#   terraform apply -var="project_id=YOUR_PROJECT"

variable "project_id" {
  type        = string
  description = "GCP project to deploy into."
}

variable "region" {
  type    = string
  default = "us-central1"
}

variable "dataset_id" {
  type    = string
  default = "demo"
}

provider "google" {
  project = var.project_id
  region  = var.region
}

resource "google_project_service" "apis" {
  for_each = toset([
    "bigquery.googleapis.com",
    "aiplatform.googleapis.com",
  ])
  service            = each.value
  disable_on_destroy = false
}

resource "google_bigquery_dataset" "demo" {
  dataset_id = var.dataset_id
  location   = "US"
  depends_on = [google_project_service.apis]
}
