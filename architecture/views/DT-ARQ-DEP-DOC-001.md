---
id: DT-ARQ-DEP-DOC-001
version: "1.4"
updated: 2026-12-18
status: Approved
author: Juan David Julio
standards:
  - ISO/IEC 42010:2011 (Architecture — C4 Supplementary View — Deployment)
  - ISO/IEC 27001:2022 (Information Security)
---

# Deployment View Specification

## 1. Scope and Objective

This document defines the deployment topology for the Digital Twin MVP. It acts as the source of truth for the auto-generated Structurizr diagram (compiled to `DT-ARQ-DEP-001-deployment-model.dsl` using `scripts/generate_deployment_structurizr.py`), specifying the mapping of software containers to execution environments, network protocols, and cryptographic security boundaries.

> **Note:** The local control station (SCADA) is implemented as an internal Proof of Concept (PoC) to emulate industrial field instrumentation and validate asynchronous telemetry ingestion into Azure IoT Hub.

### 1.1 Architecture Viewpoint & Governance (ISO/IEC 42010:2011)
- **Stakeholders:** Software Architect, DevOps/Infrastructure Engineers, OT/IT Security Auditors.
- **Concerns:** Network segmentation, TLS 1.3/WSS transport, LOTO perimeter fail-safe (`loto_watchdog`), and Docker VPS vs. local Aspire parity.
- **Viewpoint / Notation:** C4 Supplementary View (Deployment) modeled in Structurizr DSL (`DT-ARQ-DEP-001-deployment-model.dsl`).
- **View Correspondences:** Maps containers from `DT-ARQ-CMP-DOC-001` onto physical/edge execution nodes (`mobile_node`, `vps_node`).

---

## 2. Hierarchical Node and Hosted Component Matrix

This matrix breaks down the physical infrastructure and software artifacts deployed in each execution environment according to the ISO/IEC 42010 standard (C4 Supplementary View — Deployment).

| Parent Node ID | Node / Execution Environment | Stereotype / Platform | Component ID | Component Name | C4 Type | Technology / Runtime | Technical Responsibility |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| mobile_node | Mobile Device | Edge Node (Android / iOS Device) | mobile_app | Frontend App | Container | .NET MAUI Blazor Hybrid | Field touch execution and offline synchronization (TR-002, TR-007). |
| mobile_node | Mobile Device | Edge Node (Android / iOS Device) | loto_watchdog | LOTO Watchdog | Component | Session-Scoped Safety Monitor (C#) | Active-session LOTO heartbeat & monotonic resume check (TR-010). |
| mobile_node | Mobile Device | Edge Node (Android / iOS Device) | local_db | Local DB | ContainerDb | SQLite (Microsoft.Data.Sqlite.Core + SQLitePCLRaw.bundle_e_sqlcipher) | Local encrypted offline persistence on mobile device. |
| scada_node | Local Control Station | Edge Gateway (Industrial PC / SCADA) | scada_engine | Sensor Emulator | Component | SCADA Engine (C# / Python) | Instrumentation gateway; emulates and transmits sensor readings via MQTT. |
| workstation_node| Workstation | Client Node (Desktop PC / Web Browser) | admin_portal | Web Admin Portal | Container | Blazor Web App | Web administrative interface for HSEQ supervision, WOs, and KPI dashboards. |
| azure_cloud | Azure Cloud Platform | Managed Cloud Service (Azure Tenant) | iot_hub | Azure IoT Hub | Container | Azure IoT Hub Service | Managed broker for asynchronous high-frequency telemetry ingestion. |
| azure_cloud | Azure Cloud Platform | Managed Cloud Service (Azure Tenant) | object_storage | Azure Blob Storage | ContainerDb | Azure Storage Account | Valet Key object storage for ISO 14224 multimedia evidence and WORM cold-archived audit partitions (ADR-008, TR-002). |
| cloud_host | Cloud Host Server | Execution Environment (Linux VPS) | docker_engine | Docker Engine | Node | Docker Runtime | Hosts the backend containers and reverse proxy with isolation. |
| docker_engine | Docker Engine | Container Runtime (Linux VPS) | nginx_proxy | Nginx Reverse Proxy | Container | Nginx (Alpine Linux) | TLS 1.3 termination, reverse routing, and static web delivery. |
| docker_engine | Docker Engine | Container Runtime (Linux VPS) | backend_api | Backend API Monolith | Container | .NET 10 Web API Monolith | Modular monolith with DDD business logic, ASP.NET Core RateLimiter (`SECURITY_ALERT` auditing), and domain services. |
| db_server | Database Server | Database Node (Managed DB / Container) | postgres_db | PostgreSQL Master | ContainerDb | PostgreSQL 18 + TimescaleDB | Relational master store, immutable audit (ADR-003), and time series. |
| cache_server | Cache Server | In-Memory Node | redis_cache | Redis Cache | ContainerDb | Redis 7.x | Distributed in-memory datastore for idempotency caching keys (ADR-007). |
| mail_server | Institutional Mail Relay | External SMTP Service | smtp_relay | SMTP Relay | Container | External SMTP Server | Asynchronous institutional email delivery for account activation, password resets, and lockout alerts (ADM-014). |

---

## 3. Connectivity and Network Protocol Matrix

This matrix specifies the point-to-point communication channels between software components across network boundaries.

| Source Component | Source Node | Destination Component | Destination Node | Protocol | Port / Channel | Encryption / Security | Purpose and Frequency |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| mobile_app | Mobile Device | local_db | Mobile Device | Direct IPC | Local File | AES-256 | Local offline transactional read and write (TR-002, TR-007). |
| loto_watchdog | Mobile Device | local_db | Mobile Device | Direct IPC | Local File | AES-256 | Write of Fail-Safe Preventive Security Lockout status. |
| mobile_app | Mobile Device | nginx_proxy | Cloud Host Server | HTTPS | Port 443 | TLS 1.3 / AES-256 | REST API synchronization transactions (local queues, JSON data). |
| loto_watchdog | Mobile Device | nginx_proxy | Cloud Host Server | WSS | Port 443 | WebSockets TLS 1.3 | Persistent safety Heartbeat channel (ping every 2s) for LOTO (TR-010). |
| scada_engine | Local Control Station| iot_hub | Azure Cloud Platform | MQTT | Port 8883 | TLS 1.3 | Continuous publication of real process telemetry from the plant. |
| iot_hub | Azure Cloud Platform | backend_api | Cloud Host Server | AMQP | Port 5671 | TLS 1.3 | Asynchronous and reliable consumption of queued industrial telemetry. |
| admin_portal | Workstation | nginx_proxy | Cloud Host Server | HTTPS | Port 443 | TLS 1.3 | Download of Blazor/.NET static resources and JSON API requests. |
| admin_portal | Workstation | nginx_proxy | Cloud Host Server | WSS | Port 443 | WebSockets TLS 1.3 | Real-time channel for telemetry updates and KPI Dashboard. |
| nginx_proxy | Cloud Host Server | backend_api | Cloud Host Server | HTTP | Docker Net | Isolated Internal Net | Internal routing of API requests and terminated WebSocket traffic. |
| backend_api | Cloud Host Server | postgres_db | Database Server | TCP/IP | Port 5432 | SSL / Private Net | Persistence operations via EF Core under Unit of Work pattern. |
| backend_api | Cloud Host Server | redis_cache | Cache Server | TCP (RESP) | Port 6379 | TLS / Private Net | Millisecond-latency idempotency key validation (SETNX) to prevent duplicate transactions. |
| backend_api | Cloud Host Server | object_storage | Azure Cloud Platform | HTTPS | Port 443 | TLS 1.3 / Managed Identity | Issuance of short-lived Valet Key SAS tokens and sealed cold-archive partition uploads (ADR-008). |
| backend_api | Cloud Host Server | smtp_relay | Institutional Mail Relay | SMTP | Port 587 / 465 | TLS 1.3 (STARTTLS) | Asynchronous institutional email dispatch for account activation, password resets, and lockout alerts (ADM-014). |
| mobile_app | Mobile Device | object_storage | Azure Cloud Platform | HTTPS | Port 443 | TLS 1.3 / Pre-Signed SAS | Direct binary upload of SHA-256 sealed ISO 14224 multimedia evidence bypassing the API monolith (ADR-008). |

---

## 4. Perimeter Security Mechanism: LOTO Watchdog (Fail-Safe)

To mitigate electromagnetic interference (EMI) in industrial plants that causes mobile network dropouts:

1. **Session-Scoped Heartbeat Monitoring:** The LOTO Watchdog activates strictly during open LOTO isolation plans or `IN_PROGRESS` work orders (never as a shift-long `dataSync` Foreground Service subject to Android 15's 6-hour daily cap; uses foreground session + MDM battery-optimization exemption / scoped `specialUse` FGS where required, paired with high-priority push wakeups for `EmergencyEvacuationBroadcast`). It validates connectivity by sending a periodic ping over WebSockets (WSS).
2. **Tolerance Threshold, Grace Window, and Doze Resume Check:** To tolerate radio frequency attenuation (RF Shadowing) and roaming delays (AP Roaming) characteristic of metallic structures in refineries without generating false positives, a tolerance threshold of **30 seconds** (grace window) is established. On every OS resume or wake from Doze sleep, `loto_watchdog` MUST recompute `monotonicNow - lastAckMonotonic` using the **hardware monotonic clock** (`ElapsedRealtime`) so OS suspension can never silently extend the 30-second grace window or 60-minute offline lease.
3. **Sticky `EmergencyLockout` Persistence (`loto_watchdog_state`):** When the grace window expires without a valid offline lease, `loto_watchdog` persists `is_locked_out = 1` in the singleton `loto_watchdog_state` row (`id = 1`) in `local_db`. `EmergencyLockout` is **sticky** across app restarts and `RecordHeartbeatAck()`, and can only be cleared via explicit `ConfirmZeroEnergyAndClearLockoutAsync()` after server Zero Energy re-confirmation.
4. **Android Host Lifecycle & Connectivity (`MobileLifecycleCoordinator`):** `App.OnSleep()` and `App.OnResume()` delegate to `MobileLifecycleCoordinator`, which performs idempotent `SemaphoreSlim`-guarded schema initialization (`EnsureInitializedAsync`) before invoking `LotoWatchdog.OnResumeAsync()` and draining `SyncOutbox` when `Connectivity.Current.NetworkAccess` is `Internet`, `Local`, or `ConstrainedInternet` (supporting private industrial Wi-Fi intranets).
3. **Local Fail-Safe Action:** If the 30-second window expires without receiving a heartbeat:
   * If the device has an active Cryptographic LOTO Lease (Offline Lease according to ADR-006), it transitions to offline safe mode allowing step-by-step local verifications.
   * If there is no valid lease or it has expired, the Watchdog directly writes a **Preventive Security Lockout** status in the local SQLite database, freezing the technician's screen via the non-dismissible critical modal (--dt-z-modal-fail-safe: 1500).
4. **Interface Interruption:** The mobile application detects the local flag and locks the technician's work screen, preventing the transition to the IN_PROGRESS state until the connection is restored and the server re-confirms Zero Energy.
