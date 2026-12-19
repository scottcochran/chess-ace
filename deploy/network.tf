# A network of its own, with one public subnet. Nothing else is in it.

data "aws_availability_zones" "here" {
  state = "available"
}

locals {
  zone = data.aws_availability_zones.here.names[0]
}

# No flow logs: one server with two open ports, whose own log records every request.
#trivy:ignore:AVD-AWS-0178
resource "aws_vpc" "ace" {
  cidr_block           = "10.20.0.0/24"
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = { Name = "ace" }
}

resource "aws_internet_gateway" "ace" {
  vpc_id = aws_vpc.ace.id

  tags = { Name = "ace" }
}

resource "aws_subnet" "public" {
  vpc_id            = aws_vpc.ace.id
  cidr_block        = "10.20.0.0/26"
  availability_zone = local.zone
  # The server is reached at one fixed address (aws_eip.ace), not one handed out at launch.
  map_public_ip_on_launch = false

  tags = { Name = "ace-public" }
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.ace.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.ace.id
  }

  tags = { Name = "ace-public" }
}

resource "aws_route_table_association" "public" {
  subnet_id      = aws_subnet.public.id
  route_table_id = aws_route_table.public.id
}

# The network's default group allows nothing, so that nothing joins it by accident.
resource "aws_default_security_group" "closed" {
  vpc_id = aws_vpc.ace.id

  tags = { Name = "ace-default-closed" }
}

resource "aws_security_group" "web" {
  name        = "ace-web"
  description = "HTTPS, and HTTP for the redirect and the certificate. No SSH."
  vpc_id      = aws_vpc.ace.id

  tags = { Name = "ace-web" }
}

# Open to the internet on purpose: it is a website.
#trivy:ignore:AVD-AWS-0107
resource "aws_vpc_security_group_ingress_rule" "https" {
  security_group_id = aws_security_group.web.id
  description       = "HTTPS from anywhere. Sign-in decides who gets further."
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
}

#trivy:ignore:AVD-AWS-0107
resource "aws_vpc_security_group_ingress_rule" "http" {
  security_group_id = aws_security_group.web.id
  description       = "HTTP from anywhere: Caddy redirects it to HTTPS, and the certificate authority checks the name here."
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = 80
  to_port           = 80
}

# Outward: the model providers, Lichess, the image registry, Let's Encrypt and AWS's own services, all over HTTPS.
# The users choose among fixed providers, so the server calls no address a user gives (ADR 21).
#trivy:ignore:AVD-AWS-0104
resource "aws_vpc_security_group_egress_rule" "https" {
  security_group_id = aws_security_group.web.id
  description       = "HTTPS outward"
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
}

resource "aws_eip" "ace" {
  domain = "vpc"

  tags = { Name = "ace" }

  depends_on = [aws_internet_gateway.ace]
}

resource "aws_route53_record" "ace" {
  zone_id = var.zone_id
  name    = var.name
  type    = "A"
  ttl     = 300
  records = [aws_eip.ace.public_ip]
}
