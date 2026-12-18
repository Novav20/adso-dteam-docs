---
id: DT-ARQ-LIM-DOC-001
version: "1.1"
updated: 2026-12-18
status: Approved
author: Juan David Julio
---

# MVP Architectural Limitations & Post-MVP Evolution Register

## 1. Purpose & Governance

This document is the canonical engineering register of accepted MVP scope boundaries, compensating technical mitigations, and target Post-MVP evolutions across DTEAM. It complements the active Phase 4 backlog (tracked in GitHub Projects and [archive/TODO.md](../archive/TODO.md)) and provides direct traceability for requirement `Observations` in [srs.csv](../requirements/data/srs.csv).

---

## 2. Consolidated MVP Limitations Matrix

| ID | Module | MVP Limitation / Trade-off | MVP Impact & Mitigation | Post-MVP Evolution | Traceability |
| :--- | :---: | :--- | :--- | :--- | :--- |
| `LIM-INV-001` | `INV` | Free-text manufacturer on `tax.equipment_units` and `inv.spare_parts`. | Low (display/readability only). | Normalize into `adm.manufacturers` catalog. | [DT-ERD-DOC-001](../domain-models/entity-relationship/DT-ERD-DOC-001.md) |
| `LIM-INV-002` | `INV` | Equipment model stored as text without normalized master catalog. | Low. | Introduce `tax.equipment_models` lookup table. | [DT-ERD-DOC-001](../domain-models/entity-relationship/DT-ERD-DOC-001.md) |
| `LIM-INV-003` | `INV`/`VIS` | No bulk ETL ingestion UI or staging pipeline for brownfield plant onboarding. | Moderate (mitigated via seed scripts and CSV fixtures in MVP). | Transactional bulk ETL ingestion pipeline with topological ordering and SVG `data-func-loc` binding. | [DT-UI-SVG-DOC-001](../ui-ux/DT-UI-SVG-DOC-001.md) |
| `LIM-MTTO-001` | `MTTO` | Failure `failure_mode`, `failure_mechanism`, and `failure_cause` stored as controlled strings without dynamic `equipment_class_id` FK filtering. | Low (bounded by controlled lists). | Relational `mtto.failure_taxonomies` filtered by ISO 14224 equipment family. | [SCR-MTTO-002](../ui-ux/screens/mtto/SCR-MTTO-002.md) |
| `LIM-MTTO-002` | `MTTO` | Preventive plan SOP descriptions and `scope_checklist` JSONB authored per plan without reusable job-plan templates. | Moderate (manual per-asset editing). | Master `mtto.standard_job_plans` and `mtto.standard_job_tasks` libraries linked to `tax.equipment_classes`. | [SCR-MTTO-001](../ui-ux/screens/mtto/SCR-MTTO-001.md) |
| `LIM-MTTO-003` | `MTTO`/`VIS` | CBM plans bind via `monitored_signal_type` assuming one signal per physical variable per equipment unit. | Low (1 signal per type/unit in MVP). | Add nullable `telemetry_signal_id UUID` FK referencing specific sensor tags in `vis.telemetry_signals`. | [SCR-MTTO-023](../ui-ux/screens/mtto/SCR-MTTO-023.md) |
| `LIM-MTTO-004` | `MTTO` | Video evidence (`MP4`) on work orders deferred; MVP supports `PDF`, `JPG`, and `PNG` attachments. | Low (photos and PDFs satisfy MVP field evidence). | Add `'MP4'` to `MediaAttachment.fileType` and chunked/compressed upload pipeline. | [ADR-008](adr/ADR-008.md), [FR-013](../requirements/user-stories/mtto/MTTO-002.md) |
| `LIM-VIS-001` | `VIS`/`MTTO` | Equipment battery limits authored as structured text rather than vector polygons. | Moderate (manual authoring effort). | Interactive SVG polygon/boundary editor on the 2D plant canvas. | [SCR-MTTO-029](../ui-ux/screens/mtto/SCR-MTTO-029.md) |
| `LIM-VIS-002` | `VIS`/`ADM` | Contractor on `vis.work_permits` stored as `VARCHAR(120)` text. | Low (manual HSEQ verification). | Homologated `adm.contractors` master catalog with LOV selector and HSE compliance tracking. | [SCR-VIS-011](../ui-ux/screens/vis/SCR-VIS-011.md) |
| `LIM-VIS-003` | `VIS` | Plant navigation strictly 2D SVG (`L1–L3`) without 3D/2.5D unit inspection views. | Low (2D SVG is optimal for panoramic supervision, LOTO, and SIMOPS). | Optional "3D Information Islands" (Photogrammetry / Gaussian Splatting) without sacrificing free 2D zoom. | [ADR-001](adr/ADR-001.md), [DT-UI-SVG-DOC-001](../ui-ux/DT-UI-SVG-DOC-001.md) |
| `LIM-VIS-004` | `VIS` | No live MQTT/OPC-UA hardware adapter (`ESP32`/`Raspberry Pi`/SCADA) or external public telemetry poller wired in MVP; ingestion is exercised via internal simulator/HTTP test producers into `ITelemetryBus` (`BoundedChannel`). | Low (internal pipeline, `NpgsqlBinaryImporter`, and dual-lane SignalR behave identically regardless of producer). | Add pluggable MQTT (Mosquitto / Azure IoT Hub) and HTTP/OPC-UA adapter workers mapping device topics to `equipment_id` without changing `vis.telemetry_signals` or `ITelemetryBus`. | [DT-ARQ-TECH-001](DT-ARQ-TECH-001.md), [DT-ARQ-DB-DOC-001](DT-ARQ-DB-DOC-001.md) |
| `LIM-UI-001` | `UI`/`UX` | Progressive adoption of Tier A `EntityLookupModal<T>` selectors (pioneered in `SCR-MTTO-023`; earlier Phase 1 screens use local dropdowns/filters). | Low (small MVP seed catalogs). | Shared `EntityLookupModal<TItem, TFilter>` rollout across vertical slices (`Equipment`, `FunctionalLocation`, `SparePart`, `Locator`, `User`, `IsolationPoint`). | [DT-UI-DS-DOC-001](../ui-ux/DT-UI-DS-DOC-001.md), [SCR-MTTO-023](../ui-ux/screens/mtto/SCR-MTTO-023.md) |
| `LIM-UI-002` | `UI`/`VIS` | Dedicated ANSI/ISA-101 **Magenta** semantic token for *Bad Quality / Sensor Fault* deferred; MVP maps uncertain/bad quality to Priority 4 disconnected/uncertain slate + LOTO interlock. | Low (safety interlocks remain fail-safe). | Add `--dt-color-diag-bad-quality` (Magenta + redundant `?` icon) in `DT-UI-DS-DOC-001 §3.3` for MAIs and ISA-5.1 symbols. | [DT-UI-DS-DOC-001](../ui-ux/DT-UI-DS-DOC-001.md), [SCR-VIS-033](../ui-ux/screens/vis/SCR-VIS-033.md) |
| `LIM-ADM-003` | `ADM` | Automated 90-day encryption key rotation and HSM key-access audit trail deferred (`TR-002-NFR-371`, `TR-002-NFR-375`). | Low (manual key management runbook on single-node VPS). | Automate key rotation and access auditing via Azure Key Vault / KMS in Post-MVP hardening. | [TR-002](../requirements/common/TR-002.md), [DT-ARQ-DEP-DOC-001](views/DT-ARQ-DEP-DOC-001.md) |
| `LIM-ARQ-001` | `ARQ` | Administrative portal (`Dteam.Web`) runs online-only via Blazor Server without a compiled desktop build. | Low (control-room supervision assumes stable network; field offline operation is covered by `Dteam.Mobile`). | Compile .NET MAUI Blazor Hybrid (`Dteam.Mobile`) for Windows/macOS desktop targets (enforcing desktop layout breakpoints) for offline field laptops, local industrial peripherals, and native GPU 3D rendering (e.g., Evergine via `MeshMapping`). | [ADR-001](adr/ADR-001.md), [ADR-004](adr/ADR-004.md), [DT-ARQ-TECH-001](DT-ARQ-TECH-001.md) |

---

## 3. Detailed Technical Notes

### 3.1. `LIM-MTTO-003`: Disambiguating Homonymous Sensors in CBM Plans
* **MVP Behavior:** `mtto.maintenance_plans.monitored_signal_type` binds by physical variable enum (`TEMPERATURE`, `VIBRATION`, etc.).
* **Post-MVP Evolution:** Add nullable `telemetry_signal_id UUID` FK to `vis.telemetry_signals` so multi-sensor assets (e.g., `TEMP_BEARING_DE` vs. `TEMP_BEARING_NDE`) target an exact instrumentation tag in `SCR-MTTO-023`.

### 3.2. `LIM-UI-002`: ANSI/ISA-101 Signal Quality Token (`--dt-color-diag-bad-quality`)
* **MVP Behavior:** OPC UA `StatusCode` bits 30–31 (`Bad` / `Uncertain`) already suppress automatic CBM triggers (`MTTO-023`) and force `UNCERTAIN` fail-safe LOTO lockout (`VIS-011`), rendering under Priority 4 neutral slate.
* **Post-MVP Evolution:** Introduce calibrated WCAG AA Magenta tokens (`#A21CAF` Light / `#E879F9` Dark) paired with redundant `?` / fault-badge markers to visually separate sensor faults from network disconnects.
