# MediConnect
## Computer Networks Project - Phase 2

### Group 5

- Hadia Khalid - BSCS25028
- Mehwish - BSCS25076

## 1. Project Overview

MediConnect is a network-based hospital management and
departmental communication system designed to connect
hospital staff through a centralized application.

The system supports five departmental roles:
administration, reception, doctors, laboratory and pharmacy.

Phase 2 extends the Phase 1 backend by introducing a
web-based frontend, departmental dashboards, real-time
notifications and a two-server virtualized deployment.

## 2. Project Objectives

- Develop a functional web-based hospital management system.
- Implement role-based authentication and authorization.
- Enable real-time departmental communication.
- Deploy the application using separate web and API servers.
- Configure static IP addressing and host-only networking.
- Implement an Nginx reverse proxy.
- Restrict PostgreSQL to local backend connections.
- Verify network connectivity and service availability.

## 3. Technologies Used

| Component | Technology |
|---|---|
| Frontend | Vue.js and Vite |
| Backend | FastAPI and Python |
| Database | PostgreSQL 16 |
| Web server | Nginx |
| Application server | Gunicorn and Uvicorn |
| Real-time communication | WebSockets |
| Authentication | JWT |
| Password hashing | bcrypt |
| Encryption | Fernet |
| Virtualization | Oracle VirtualBox |
| Guest OS | Ubuntu Server 24.04.3 LTS |
| Version control | Git and GitHub |

## 4. Application Features

### Administrator
User management, audit logs, system monitoring and
active WebSocket connection monitoring.

### Receptionist
Patient registration, patient search, appointment
scheduling and doctor assignment.

### Doctor
Assigned visits, clinical notes, patient history,
laboratory requests and prescriptions.

### Laboratory
Laboratory request management and result submission.

### Pharmacy
Medicine inventory, prescription management and dispensing.

### Real-Time Communication
WebSocket-based notifications support communication
between hospital departments.

## 5. Deployment Architecture

The system uses two virtual machines running on a
Windows host through VirtualBox.

VM1 is responsible for frontend hosting and reverse
proxying. VM2 runs the application backend and database.

Both virtual machines use a NAT interface for internet
access and a host-only interface for internal networking.

See phase2-network.md for the detailed addressing table,
subnet calculations and networking theory.

## 6. Server Configuration

| Parameter | VM1 | VM2 |
|---|---|---|
| Hostname | bscs25028-web | bscs25028-api |
| Static IP | 192.168.28.10 | 192.168.28.20 |
| RAM | 2 GB | 3 GB |
| CPU | 2 cores | 2 cores |
| Virtual disk | 20 GB | 25 GB |
| Primary role | Web server | API and database |
| Application port | 80 | 8000 |

Host-only network: 192.168.28.0/24
Windows host address: 192.168.28.1
Subnet mask: 255.255.255.0

PostgreSQL is configured to listen on localhost.

## 7. Implementation and Integration

The frontend and backend were developed using separate
Git feature branches and merged into integration/phase2.

The integrated system was tested across two physical
laptops before virtual machine deployment.

The production frontend uses relative API and WebSocket
URLs, allowing Nginx to provide a common HTTP entry point.

Deployment configurations are maintained in the
deployment directory.

## 8. Testing Results

| Test | Status |
|---|---|
| Frontend production build | Passed |
| Authentication and role-based dashboards | Passed |
| Receptionist and doctor workflow | Passed |
| Laboratory and pharmacy workflow | Passed |
| Live WebSocket notifications | Passed |
| Backend automated tests | 26/26 passed, reported by deployment member |
| VM2 to VM1 ping | Passed, 0% packet loss |
| VM1 SSH connectivity | Passed |
| PostgreSQL installation | Completed |
| Database login | Passed, reported by deployment member |
| VM2 backend deployment | Completed, reported by deployment member |
| API accessibility from VM1 | Passed, reported by deployment member |
| Final Nginx frontend hosting | Pending confirmation |
| Reverse proxy verification | Pending confirmation |
| VM-based WebSocket testing | Pending confirmation |
| Remote database isolation | Pending final verification |
| Reboot persistence | Pending verification |

Final screenshots and command outputs will be added
after the deployment member completes verification.

## 9. Division of Work

### Hadia Khalid

- Authentication frontend and shared UI architecture.
- Receptionist and doctor dashboards.
- Frontend redesign and departmental dashboard integration.
- Deployment configuration preparation.
- Network documentation and subnet calculations.
- Theory questions and final report organization.

### Mehwish

- Administration, laboratory and notification backend modules.
- Backend automated testing.
- Virtual machine installation and configuration.
- PostgreSQL and backend deployment.
- Frontend hosting and reverse proxy setup.
- Final VM testing and deployment evidence.

### Joint Responsibilities

- Frontend and backend integration.
- Cross-device functional testing.
- Final project validation and submission.

## 10. Security Considerations

The application implements role-based authorization,
password hashing, JWT authentication and field encryption.

Database access is restricted to the backend machine.
Actual environment secrets are not included in the report
or deployment configuration files.

HTTP is used for the isolated Phase 2 laboratory environment.
HTTPS and additional hardening are future improvements.

## 11. Conclusion

MediConnect demonstrates a distributed hospital management
application using web technologies, network communication,
database integration and real-time notifications.

The completed application and backend deployment provide
the foundation for the final two-server demonstration.

Final deployment conclusions will be updated once all
remaining verification results and screenshots are received.

