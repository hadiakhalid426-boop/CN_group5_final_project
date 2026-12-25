# MediConnect - Phase 2 Network Documentation

## Group 5

- Hadia Khalid - BSCS25028
- Mehwish - BSCS25076

## 1. Network Architecture

The project uses two Ubuntu Server 24.04.3 LTS virtual
machines hosted on VirtualBox.

    Windows Host / Browser (192.168.28.1)
                    |
                 HTTP :80
                    |
    VM1: Nginx + Vue.js (192.168.28.10)
                    |
         REST API + WebSocket :8000
                    |
    VM2: FastAPI + Gunicorn (192.168.28.20)
                    |
              Local TCP :5432
                    |
         PostgreSQL (127.0.0.1)

Both VMs use NAT adapters for internet connectivity and
host-only adapters for internal communication.

## 2. IP Addressing Table

| Device | Interface | IP Address | MAC Address |
|---|---|---|---|
| Windows Host | Host-only | 192.168.28.1/24 | 0A:00:27:00:00:2D |
| VM1 Web | enp0s8 | 192.168.28.10/24 | 08:00:27:01:6C:70 |
| VM2 API | enp0s8 | 192.168.28.20/24 | 08:00:27:82:AF:01 |

## 3. Subnet Calculations

- Network address: 192.168.28.0
- Prefix length: /24
- Subnet mask: 255.255.255.0
- Broadcast address: 192.168.28.255
- First usable address: 192.168.28.1
- Last usable address: 192.168.28.254
- Host bits: 32 - 24 = 8
- Total addresses: 2^8 = 256
- Usable addresses: 256 - 2 = 254

The subnet identifier 28 is based on the lower roll
number of the group members, BSCS25028.

## 4. Intended Service Bindings

| Service | Server | Binding |
|---|---|---|
| Nginx | VM1 | TCP 80 |
| FastAPI/Gunicorn | VM2 | 192.168.28.20:8000 |
| PostgreSQL | VM2 | 127.0.0.1:5432 |
| SSH | Both VMs | TCP 22 |

Actual service bindings will be verified after deployment.

## 5. Networking Theory

### Q1. Subnetting and Default Gateway

Both virtual machines belong to the same /24 subnet.
They communicate directly through the host-only network.
ARP resolves destination IP addresses into MAC addresses.

Communication within the same subnet does not require
a default gateway. The NAT interface provides internet
access using its default route.

### Q2. Linux Hostname Resolution

Linux uses the Name Service Switch configuration in
/etc/nsswitch.conf to determine hostname resolution order.

The /etc/hosts file provides local hostname mappings
without requiring an external DNS server.

The intended VM1 mapping is:

    192.168.28.20 api.lab.local

### Q3. Service Binding Addresses

127.0.0.1 restricts a service to the local machine.

0.0.0.0 exposes a service on all available IPv4 interfaces.

192.168.28.20 binds a service specifically to the API
server's host-only interface.

PostgreSQL will use loopback while FastAPI will use the
host-only address.

### Q4. Reverse Proxy and TCP Connections

Nginx accepts browser connections on port 80 and
establishes separate upstream connections to the API
server on port 8000.

X-Real-IP and X-Forwarded-For headers carry original
client information.

WebSocket upgrade headers enable real-time notifications
through the reverse proxy.

### Q5. Browser Communication Through VM1

The web server is the common entry point for the system.
It serves frontend assets and forwards API requests and
WebSocket connections to VM2.

This separates presentation, application and database
responsibilities while simplifying same-origin access.

The database is accessed only by the backend application.
Direct API access restrictions, if required, must be
enforced separately through network or firewall rules.

## 6. Verification Status

- Both Ubuntu virtual machines installed.
- Host-only network configured.
- VM2 to VM1 ping successful with 0% packet loss.
- VM1 SSH connectivity verified.
- Nginx installed and active.
- Deployment configuration files prepared.
- Final deployment and integration evidence pending.

Final screenshots and test results will be added after
deployment verification.

