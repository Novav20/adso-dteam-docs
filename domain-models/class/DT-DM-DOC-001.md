---
id: DT-DM-DOC-001
version: "1.9"
updated: 2026-12-30
status: Approved
author: Juan David Julio
standards:
  - ISO 9001:2015
  - ISO 14224:2016
  - ISO 55000-Series
  - ISO 13374-Series
  - ISO 27001:2022
---

# Domain Model Specification

## 1. Purpose

This document is the business complement to the Digital Twin solution's domain model. It acts as the Single Source of Truth (SSoT) for domain meaning, DDD tactical boundaries, enumerator (enum) vocabularies, and preliminary persistence rules before generating the physical ERD.

The document focuses on business rules and storage traceability rather than implementation details. The UML model defines the structure; this document explains why each element exists, how it should be interpreted, and how it must be constrained in the database layer.

## 2. Critical Synthesis Decisions

### 2.1 State Division in EquipmentUnit

The `status` field is decomposed into four independent and specialized dimensions:

- `operationalStatus`: captures the actual operating condition of the Equipment Unit, such as uptime, downtime, or standby, in line with ISO 14224 reliability and operational state logic.
- `lifecycleStatus`: captures the accounting and business phase of the Equipment Unit, such as storage, installation, commissioning, or decommissioning, which is more aligned with lifecycle governance in asset management (ISO 55000).
- `maintenanceStatus`: captures the current maintenance context, such as whether the Equipment Unit is operational, under maintenance, or under test.
- `healthStatus`: captures the consolidated physical and mechanical health (Undetermined, Good, Fair, Serious, Critical, etc.) based on condition monitoring telemetry (ISO 13374).

This division reduces coupling, avoids overloading business logic, and prevents storing unrelated meanings in a single field. It also facilitates transactional validation because each dimension can be constrained independently.

### 2.2 Configurable RIME Prioritization

To comply with the risk management required by the ISO 55001 standard and best practices in maintenance engineering, the system adopts the RIME (Ranking Index for Maintenance Expenditure) standard.

According to [ADR-002](../../architecture/adr/ADR-002.md), the calculation of the priority score is encapsulated under the *Strategy* pattern through a domain service. The architecture decouples this algorithm from the Work Order, allowing future strategies adapted to economic or inventory factors to be incorporated without altering the core entities.

### 2.3 Multi-Source Isolation and Safety Extensibility

The model intentionally supports safety isolation types beyond merely electrical or mechanical energy. Industrial interventions can involve thermal, chemical, or gravitational risks depending on the Equipment Unit and the scope of work. Therefore, the permit model needs extensible values and a controlled alternative (fallback) such as `OTHER`.

### 2.4 Modeling Note on the Standard Suite

The approved capsules set provides strong guidance for LOTO, competencies, and safety governance, but does not include a capsule dedicated to the OSHA permit taxonomy. For that reason, the permit and isolation vocabularies below are normalized project vocabularies aligned with the approved references rather than literal codes extracted from a single standard. This is deliberate and must be preserved in the ERD design as controlled lookup data.

### 2.5 Modeling Note on MediaAttachment

`MediaAttachment` is modeled as a Value Object in the domain layer because its business meaning is purely evidential (supporting `WorkOrder`/`FailureRecord` field evidence and `EquipmentUnit` manufacturer manual `PDF` attachments at the `INV-007` Commissioning Gate). However, a relational implementation could still assign it a technical surrogate key if the storage engine requires independent row addressing. That persistence detail does not change the classification in the domain.

### 2.6 Module Isolation via Database Schemas

To reflect the Modular Monolith architecture in the persistence layer and avoid saturating the default schema (`public`), the system tables are distributed into dedicated schemas corresponding to the DDD Bounded Contexts:

- `tax`: Taxonomy and assets according to ISO 14224 (`functional_locations`, `equipment_units`, `asset_installations`, `subunits`, `maintainable_items`, `equipment_classes`).
- `mtto`: Maintenance and reliability management (`work_requests`, `work_orders`, `work_order_histories`, `maintenance_plans`, `maintenance_plan_crafts`, `failure_records`, `media_attachments`, `backlog_items`).
- `inv`: Resource and supply control (`spare_parts`, `inventory_transactions`, `material_requirements`, `warehouses`, `locators`, `suppliers`).
- `vis`: Digital twin and operational safety layers (`mesh_mappings`, `spatial_metadata`, `visual_layers`, `telemetry_signals`, `work_permits`, `isolation_points`, `work_order_isolations`).
- `adm`: Perimeter security, IAM, and immutable audit (`users`, `roles`, `user_roles`, `role_permissions`, `auth_tokens`, `work_order_assignments`, `audit_logs`, `audit_retention_partitions`, `idempotency_logs`, `password_policies`, `user_password_histories`).

This segregation allows for:
1. **Defense in Depth:** Granular assignment of SQL privileges (GRANT/REVOKE) per module to prevent unauthorized cross-access.
2. **Query Clarity:** Elimination of redundant prefixes in table names (e.g., `mtto.work_orders` instead of `public.mtto_work_orders`).
3. **Maintainability and Evolution:** Facilitates the future extraction of a module into its own microservice or independent database if scalability requirements demand it.

## 3. Stereotype Mapping Table

| Entity | DDD Stereotype | Justification | Reference Standard |
| --- | --- | --- | --- |
| FunctionalLocation | Aggregate Root | Owns the asset's location hierarchy and boundary definition. | ISO 14224 Chapters 8.1 and 8.2 |
| EquipmentClass | Aggregate Root | Owns the asset class taxonomy and class-specific boundary semantics. | ISO 14224 Annex A |
| EquipmentUnit | Aggregate Root | Owns the inventory record and the four-dimensional orthogonal status split (`operationalStatus`, `lifecycleStatus`, `maintenanceStatus`, `healthStatus`) for a physical asset. | ISO 14224 Chapter 9.1 and Table 5 |
| AssetInstallation | Entity | Chronological mounting/dismounting record linking an `EquipmentUnit` to a `FunctionalLocation` slot (`ADR-010`). | ISO 14224 Installation History |
| Subunit | Entity | Depends on the parent asset's lifecycle and taxonomy context. | ISO 14224 Taxonomy Levels 6–9 |
| MaintainableItem | Entity | Represents the lowest repairable level used for maintenance and failure analysis. | ISO 14224 Taxonomy Levels 8–9 |
| WorkRequest | Aggregate Root | Initiates the maintenance intake flow and owns the RIME prioritization factors. | ISO 55000 risk and decision guidance; ADR 002 |
| MaintenancePlan | Aggregate Root | Owns a planned maintenance schedule and its cadence. | ISO 14224 maintenance data guidance |
| MaintenancePlanCraft | Entity | Associative 1..N technical craft requirement owned by a `MaintenancePlan` (`RequiredCrafts`). | ISO 55000 competency & resource planning |
| WorkOrder | Aggregate Root | Owns execution, history, attachments, and downstream work records. | ISO 14224 event data; ISO 9000 record control |
| MediaAttachment | Value Object | Pure evidence payload with no independent business identity. | ISO 9000 documented information and records |
| WorkOrderHistory | Entity | Append-only lifecycle transition record for a work order. | ISO 9000 record immutability |
| FailureRecord | Entity | Historical failure event directly linked to the MaintainableItem that experiences it. | ISO 14224 failure logic |
| BacklogItem | Entity | Derived prioritization record linked to maintenance intake and asset context. | ISO 55000 risk classification guidance |
| SparePart | Aggregate Root | Inventory master record for a part family with stock policy and cost data. | ISO 14224 inventory data; ISO 55000 planning guidance |
| InventoryTransaction | Entity | Traceable movement record linked to parts, work orders, and warehouses. | ISO 14224 transaction data; ISO 9000 traceability |
| Warehouse | Aggregate Root | Represents a stock location boundary with capacity rules. | ISO 55000 resource planning guidance |
| Locator | Entity | Physical storage subdivision (Aisle/Rack/Bin) belonging to a Warehouse. | Warehouse Management best practice |
| Supplier | Aggregate Root | Owns procurement identity, commercial context, and warranty logic. | ISO 9000 documented information |
| MeshMapping | Entity | Canonical spatial mapping of the Sidecar pattern that uniquely links an asset's active spatial representation with Level 6 (EquipmentUnit). Levels 7 and 8 do not possess individual spatial coordinates on the general facility layout. | ISO 9000 data vs. information separation |
| TelemetrySignal | Entity | Raw measurement record with a timestamp used for traceability and safety analytics. | ISO 9000 monitoring and measurement |
| WorkPermit | Aggregate Root | Safety authorization boundary that validates the execution of specific work orders in the field. | ISO 55000 competence and LOTO guidance |
| IsolationPoint | Entity | Permanent lockout point belonging to an EquipmentUnit, required to be isolated during work orders. | ISO 55000 LOTO guidance; ISO 14224 governance |
| VisualLayer | Entity | Presentation record associated with a work order and visual state. | ISO 9000 record behavior |
| PlantLayoutRevision | Aggregate Root | Versioned spatial layout revision (MOC) bound to a Level 4 Functional Location, Blob Storage URI, and SHA-256 checksum. | ISO 55001 Management of Change |
| SpatialMetadata | Value Object | Immutable descriptor of location and geometry for a visual artifact ([DT-ERD-DOC-001 §6.3–§6.5](../entity-relationship/DT-ERD-DOC-001.md#63-visspatial_metadataposition)). | ISO 9000 data vs. information separation |
| User | Aggregate Root | Root of the account, password, lockout, and token lifecycle. | ISO 55000 audit governance; ISO 9000 audit control |
| WorkOrderIsolation | Entity | Represents the state and temporal record of a safety lockout on an isolation point for a Work Order. | ISO 55000 LOTO guidance; ISO 14224 |
| Role | Aggregate Root | Root of authorization semantics and permission grouping. | ISO 55000 competence and role guidance |
| Permission | Value Object | Atomic authorization rule without an independent lifecycle. | ISO 9000 controlled workflow |
| AuthToken | Entity | Has a lifecycle of issuance, usage, and expiration, and must remain traceable back to its owner. | ISO 9000 traceability |
| WorkOrderAssignment | Entity | Auditable relationship between a user/role and a work order. | ISO 55000 competence control |
| AuditLog | Entity | Append-only audit record containing the before/after state and chained SHA-256 hashes. | ISO 9000 audit evidence and record immutability |
| AuditRetentionPartition | Entity | Governs the 7-year quarterly audit partition lifecycle, cold-archive sealing, and cryptographic anchor hash continuity (`FR-350`, `FR-358`). | ISO 55001 Clause 7.5; ISO 27001 A.8.10 |
| IdempotencyLog | Entity | Deduplication ledger preventing duplicate execution of retransmitted offline or API commands (`ADR-007`). | Distributed Systems Idempotency |
| PasswordPolicy | Aggregate Root | Singleton security configuration governing NIST SP 800-63B password complexity, rotation age, non-reuse history window, and brute-force lockout thresholds (`adm.password_policies`). | NIST SP 800-63B; ISO/IEC 27001 A.5.17 |
| UserPasswordHistory | Entity | Append-only credential hash history record owned by a `User` to enforce password non-reuse (`FR-266`, `adm.user_password_histories`). | NIST SP 800-63B; OWASP Password Storage |
| MaterialRequirement | Entity | Represents future planning and consumption reservation of a spare part for a specific work order. | ISO 55000 resource planning |

## 4. Controlled Vocabulary

### Schema: TAX

#### 4.1 EquipmentUnit.healthStatus

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| UNDETERMINED | Health condition cannot be assessed due to missing or insufficient telemetry/inspection data. | ISO 13374-4 Health Assessment |
| GOOD | All indicators within normal limits. | ISO 13374-4 Health Assessment |
| FAIR | Some minor anomalies detected, no immediate risk. | ISO 13374-4 Health Assessment |
| SERIOUS_BUT_STABLE | Serious anomalies but without progressive worsening. | ISO 13374-4 Health Assessment |
| SERIOUS | Serious anomalies with progressive deterioration requiring planned corrective intervention. | ISO 13374-4 Health Assessment |
| CRITICAL_BUT_STABLE | Critical condition that does not worsen in the short term. | ISO 13374-4 Health Assessment |
| CRITICAL | Imminent failure, immediate intervention required. | ISO 13374-4 Health Assessment |

#### 4.2 EquipmentUnit.lifecycleStatus

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| IN_STORAGE | The Equipment Unit exists as inventory but is not installed. | |
| INSTALLED | The Equipment Unit is physically installed in its functional location. | |
| COMMISSIONING | The Equipment Unit is being commissioned / put into service. | |
| DECOMMISSIONED | The Equipment Unit has been permanently retired from service. | |

#### 4.3 EquipmentUnit.maintenanceStatus

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| OPERATIONAL | The Equipment Unit is not currently under maintenance intervention. | |
| UNDER_MAINTENANCE | The Equipment Unit is actively being repaired or serviced. | |
| UNDER_TEST | The Equipment Unit is under functional testing or verification. | |

#### 4.4 EquipmentUnit.operationalStatus

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| UP | The Equipment Unit is running or ready in an operational sense. | |
| DOWN | The Equipment Unit is unavailable due to failure or outage. | |
| STANDBY | The Equipment Unit is ready but not actively producing. | |

#### 4.5 FunctionalLocation.criticality

| Code (Index) | Criticality Tier | Operational / Safety Impact |
| --- | --- | --- |
| 10 | Safety / Environmental Catastrophic | Loss of containment, fire/explosion risk, or regulatory shutdown (ISO 55001 / SCE). |
| 9 | Total Plant Shutdown | Single point of failure halting entire plant throughput without redundancy. |
| 8 | Major Process Unit Bottleneck | Severe throughput curtailment (>50%) on primary process train. |
| 7 | High Process Impact | Partial production loss (20%–50%) or standby redundancy exhausted. |
| 6 | Essential Process Support | Active duty equipment with available hot/cold standby redundancy. |
| 5 | Moderate Operational Support | Utility or secondary system with buffered surge capacity. |
| 4 | Minor Process Auxiliary | Localized impact with manual bypass capability. |
| 3 | Non-Process Utility | Indirect support Equipment Unit with no immediate production impact. |
| 2 | General Facility Infrastructure | Lighting, perimeter, or non-critical building systems. |
| 1 | Non-Essential / Redundant Auxiliary | Zero impact on safety, environment, or production continuity. |

#### 4.6 FunctionalLocation.environmentalExposure

| Value | Meaning | Reference Norm |
| --- | --- | --- |
| SEVERE | Facilities not enclosed or outdoors; exposed to vibration, heat, dust, or salt spray. | ISO 14224:2016 Clause 9.4 / Table 5 (Environmental context; values aligned with Annex A, e.g., Table A.70) |
| MODERATE | Partially enclosed or moderately exposed facilities; natural ventilation. | ISO 14224:2016 Clause 9.4 / Table 5 (Environmental context; values aligned with Annex A, e.g., Table A.70) |
| LOW | Enclosed or indoor facilities; minimal exposure; mechanical ventilation. | ISO 14224:2016 Clause 9.4 / Table 5 (Environmental context; values aligned with Annex A, e.g., Table A.70) |
| UNKNOWN | Information on environmental exposure is not available. | ISO 14224:2016 Clause 9.4 / Table 5 (Environmental context; values aligned with Annex A, e.g., Table A.70) |

#### 4.7 MaintainableItem.status

| Value | Meaning | Reference Norm |
| --- | --- | --- |
| OPERATIONAL | Healthy and operating within design parameters. | ISO 13374 (Normal) |
| DEGRADED | Degraded failure or incipient condition warning; requires monitoring or planned intervention. | ISO 14224:2016 Clause 3.28 / Table 6 (Degraded failure; covers Incipient failure monitoring) / ISO 13374 (Alert) |
| FAILED | Critical functional failure; the item can no longer perform its required function. | ISO 14224:2016 Clause 3.28 / Table 6 (Critical failure) |
| UNDER_REPAIR | The component is actively being maintained, repaired, or replaced. | EAM Transactional State |
| REPLACED | End of the component's lifecycle in that location; preserved for MTBF history. | Reliability History |

### Schema: MTTO

#### 4.8 BacklogItem.status

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| PENDING | Awaiting technical analysis or material definition. | Planning Queue |
| READY | Fully planned and ready to be scheduled. | Ready to Schedule |
| DEFERRED | Intentionally postponed (lack of budget or plant turnaround). | Queue Suspension |

#### 4.9 FailureRecord.detectionMethod

| Value | Meaning | Reference Norm |
| --- | --- | --- |
| PERIODIC_MAINTENANCE | Discovered during scheduled activities of the preventive plan. | ISO 14224:2016 Table B.4 |
| FUNCTIONAL_TESTING | Discovered when activating a function and comparing against standard. | ISO 14224:2016 Table B.4 |
| INSPECTION | Discovered during planned visual inspection or NDT testing. | ISO 14224:2016 Table B.4 |
| PERIODIC_CBM | Revealed during scheduled measurement rounds (vibration, offline thermography). | ISO 14224:2016 Table B.4 |
| PRESSURE_TESTING | Observed specifically during pressure testing. | ISO 14224:2016 Table B.4 |
| CONTINUOUS_CBM | Revealed by alarms or online instrument readings (SCADA). | ISO 14224:2016 Table B.4 |
| PRODUCTION_INTERFERENCE | Discovered by unexpected interruption or reduction in production. | ISO 14224:2016 Table B.4 |
| CASUAL_OBSERVATION | Discovered by senses (noise, smell, leak) during normal routines. | ISO 14224:2016 Table B.4 |
| CORRECTIVE_MAINTENANCE | Observed while repairing a different failure. | ISO 14224:2016 Table B.4 |
| ON_DEMAND | Discovered during an actual attempt to activate (e.g., failure of an ESD valve to close). | ISO 14224:2016 Table B.4 |
| OTHER | Controlled fallback for failure detection methods not covered by ISO 14224 Table B.4 (requires descriptive note). | ISO 14224:2016 Table B.4 |

#### 4.10 FailureRecord.operationalCondition

| Value | Meaning | Reference Norm |
| --- | --- | --- |
| RUNNING | In normal process operation at the time of the event. | ISO 14224:2016 Table 6 |
| START_UP | Occurred during the start-up process. | ISO 14224:2016 Table 6 |
| RUN_DOWN | Occurred during the shutdown/take-out-of-service process. | ISO 14224:2016 Table 6 |
| HOT_STANDBY | In active standby (ready to operate immediately). | ISO 14224:2016 Table 6 |
| COLD_STANDBY | In passive standby (requires prior actions to operate). | ISO 14224:2016 Table 6 |
| IDLE | Available but not required by the process. | ISO 14224:2016 Table 6 |
| TESTING | Occurred during the execution of a functional test. | ISO 14224:2016 Table 6 |

#### 4.11 FailureRecord.operationalImpact

| Value | Meaning | Reference Norm |
| --- | --- | --- |
| EXTENSIVE_STOP | Extensive catastrophic shutdown of production or facility. | ISO 14224:2016 Table C.2 |
| STOP_ABOVE_ACCEPTABLE | Production shutdown above the acceptable plant limit. | ISO 14224:2016 Table C.2 |
| STOP_BELOW_ACCEPTABLE | Production shutdown below the acceptable limit. | ISO 14224:2016 Table C.2 |
| STOP_MINOR | Minor or negligible production impact. | ISO 14224:2016 Table C.2 |

#### 4.12 FailureRecord.status

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| DRAFT | Captured partially or queued offline pending technical submission. | Field Execution |
| REPORTED | Submitted by technician upon technical Work Order completion (`COMPLETE`). | ISO 14224 Event Capture |
| VERIFIED | Validated by Reliability Engineer or Supervisor during QA review. | Reliability Governance |
| CLOSED | Locked permanently upon administrative Work Order closure (`CLOSED`). | ISO 9001 Record Control |

#### 4.13 MaintenancePlan.frequencyType

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| CALENDAR_TIME | The plan is driven by elapsed calendar time. | |
| OPERATING_HOURS | The plan is driven by accumulated operating hours. | |
| CYCLES | The plan is driven by cycles or starts. | |
| SENSOR_THRESHOLD | The plan is driven by process signal thresholds, distance (`KILOMETERS`), or physical wear (`WEAR_DEPTH_MM`) telemetry. | Condition-Based (ISO 13374; MTTO-023) |

#### 4.14 MaintenancePlan.intervalUnit

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| DAYS | Calendar interval measured in days. | Preventive Cadence |
| WEEKS | Calendar interval measured in weeks. | Preventive Cadence |
| MONTHS | Calendar interval measured in months. | Preventive Cadence |
| YEARS | Calendar interval measured in years. | Preventive Cadence |
| OPERATING_HOURS | Cumulative run-time hours from SCADA or an hour meter. | Usage-Based / CBM (MTTO-023) |
| CYCLES | Cumulative actuation cycles or starts. | Usage-Based / CBM (MTTO-023) |
| KILOMETERS | Cumulative distance counter for mobile fleet Equipment Units. | Usage-Based / CBM |
| WEAR_DEPTH_MM | Physical thickness or wear delta threshold in millimeters. | Condition-Based (ISO 13374) |

#### 4.15 MaintenancePlan.maintenanceMethod

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| PREVENTIVE | Systematic preventive maintenance (time/usage-based). | ISO 14224:2016 Table 8 (Preventive) |
| PREDICTIVE | Scheduled predictive condition-monitoring routes (e.g., vibration analysis, thermography, ultrasound) to detect incipient degradation. | Predictive Analytics / RCM (ISO 13374; DT-DM-DOC-002) |
| CONDITION_BASED | Direct actions triggered by sensor limits in telemetry. | ISO 14224:2016 Table 8 (Condition-based) / ISO 13374 |

#### 4.16 MaintenancePlan.monitoredSignalType

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| TEMPERATURE | Thermal threshold trigger. | Condition-Based Monitoring (ISO 13374) |
| PRESSURE | Fluid/gas pressure differential or threshold trigger. | Condition-Based Monitoring (ISO 13374) |
| VIBRATION | Mechanical oscillation threshold trigger. | Condition-Based Monitoring (ISO 13374) |
| FLOW_RATE | Flow rate degradation trigger. | Condition-Based Monitoring (ISO 13374) |
| VOLTAGE | Electrical voltage deviation trigger. | Condition-Based Monitoring (ISO 13374) |
| CURRENT | Electrical current draw/overload threshold trigger. | Condition-Based Monitoring (ISO 13374) |
| RPM | Angular velocity threshold trigger. | Condition-Based Monitoring (ISO 13374) |
| OPERATING_HOURS | Monotonic cumulative operating hour counter. | Usage-Based Cadence (ISO 14224; MTTO-023) |
| CYCLES | Monotonic cumulative start/actuation counter. | Usage-Based Cadence (ISO 14224; MTTO-023) |
| DISTANCE | Cumulative travel/distance threshold trigger (`KILOMETERS`). | Usage-Based / CBM Cadence |
| WEAR_DEPTH_MM | Component wear/thickness loss threshold trigger (`WEAR_DEPTH_MM`). | Condition-Based Monitoring (ISO 13374) |

#### 4.17 MaintenancePlan.requiredSpecialty

| Value | Meaning | Reference / Framework |
| --- | --- | --- |
| MECHANICAL | Mechanical interventions, transmission adjustment, alignment, and pumps. | Internal Vocabulary (SMRP Practices) |
| ELECTRICAL | Power systems, electric motors, switchboards, and substations. | Internal Vocabulary (SMRP Practices) |
| INSTRUMENTATION_AND_CONTROL | Instrument calibration, control loops, and automation/PLCs. | Internal Vocabulary (SMRP Practices) |
| LUBRICATION | Lubrication routes, oil changes, and specialized greasing. | Internal Vocabulary (ISO 18436-4 / SMRP) |
| CONDITION_MONITORING | Predictive monitoring routes (vibrations, thermography, ultrasound). | Internal Vocabulary (ISO 18436-2 / SMRP) |
| ELECTRONICS | Electronic boards, variable frequency drives, and digital components. | Internal Vocabulary (SMRP Practices) |
| WELDING_FABRICATION | Welding, boilermaking, pipefitting, and structural repairs. | Internal Vocabulary (SMRP Practices) |
| FACILITIES | Civil infrastructure, structures, lighting, and general services. | Internal Vocabulary (EAM Practices) |

> **Persistence Mapping Note:** In the physical relational schema, multi-craft plans persist 1..N selections of this controlled vocabulary (`RequiredCrafts`) via the associative entity `MaintenancePlanCraft` (`mtto.maintenance_plan_crafts`).

#### 4.18 MaintenancePlan.status

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| DRAFT | Plan in design or technical review phase, inactive. | Document control |
| ACTIVE | Active and triggering work orders according to its cycle. | Operational |
| INACTIVE | Temporarily deactivated due to outage or operational change. | Cycle suspension |
| ARCHIVED | Obsolete or replaced; retained for audit history. | ISO 55001 Lifecycle |

#### 4.19 MediaAttachment.fileType

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| PDF | Portable Document Format (`application/pdf`). | IANA Media Types / ADR-008 |
| JPG | JPEG image file (`image/jpeg`). | IANA Media Types / ADR-008 |
| PNG | Portable Network Graphics image file (`image/png`). | IANA Media Types / ADR-008 |

#### 4.20 WorkOrder.criticality

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| EMERGENCY | Total plant shutdown, imminent safety or environmental risk. | Maximum Criticality |
| URGENT | Failure with immediate operational impact; repair in under 24-48h. | High Priority |
| NORMAL | Plannable within weekly cycles and windows. | Medium Priority |
| LOW | Aesthetic tasks or minor operational convenience. | Low Priority |

#### 4.21 WorkOrder.currentStatus

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| PLANNING | Definition of spare parts, LOTO permits, and resources. | FSM - Planning |
| WAITING_PARTS | Active waiting for spare parts in warehouse/purchasing. | FSM - Logistics Bottleneck |
| SCHEDULED | Assigned with technician and scheduled execution date. | FSM - Scheduling |
| IN_PROGRESS | The technician is executing the labor (clock-in active). | FSM - Execution ("Wrench Time") |
| SUSPENDED | Execution halted due to unsafe conditions, LOTO re-energization breach, or active hazard. | FSM - Safety Breach Interlock |
| COMPLETE | Technical work finished, pending review. | FSM - Technical Pre-closure |
| CLOSED | Administratively closed and failure codes entered. | FSM - QA / ISO 14224 Audit |

**FSM Transition Constraints (Industrial Safety & LOTO):**

- To transition from any previous state (`PLANNING`, `SCHEDULED`, `WAITING_PARTS`) to **`IN_PROGRESS`**, the system must programmatically verify the following preconditions:
  1. **Work Permit (`WorkPermit`):** An associated work permit must exist and its `status` must be strictly `APPROVED`.
  2. **Lockout/Tagout (LOTO):** All isolation points declared for the work order in the intermediate `work_order_isolations` table must have their zero-energy lockout and Try-Out verified (`isolation_status = 'VERIFIED_ZERO_ENERGY'`, `is_isolated = TRUE`, `try_out_confirmed = TRUE`, and `isolated_at` / `try_out_at` not null).
- If IoT telemetry or safety monitoring detects hazardous energy during **`IN_PROGRESS`** execution, the system immediately invokes `WorkOrder.SuspendExecution(reason)`, transitioning the state to **`SUSPENDED`** to enforce fail-safe life protection.

#### 4.22 WorkOrder.maintenanceMethod

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| CORRECTIVE | Reactive corrective maintenance (repair after failure). | ISO 14224:2016 Table 8 (Corrective) |
| PREVENTIVE | Systematic scheduled preventive (derived from plan). | ISO 14224:2016 Table 8 (Preventive) |
| PREDICTIVE | Scheduled predictive monitoring or condition-triggered intervention generated from condition-based maintenance plans. | RCM / ISO 14224:2016 Table 8 (Condition-based; DT-DM-DOC-002) |
| IMPROVEMENT | Modification, redesign, or technical improvement (CAPEX/OPEX). | Change Management / Engineering |

#### 4.23 WorkRequest.status

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| NEW | Newly created request pending evaluation. | Basic CMMS Intake |
| APPROVED | Approved and promoted to Work Order (`WorkOrder`). | Transition to planning |
| REJECTED | Rejected for being invalid, duplicated, or a false alarm. | False positive traceability |

#### 4.24 WorkRequest.workClassCode (Work Class RIME)

| Code (Weight) | Work Class | Industrial Example |
| --- | --- | --- |
| 10 | Safety or Environmental Emergency | Hydrocarbon leak, critical safety isolation failure. |
| 9 | Production Shutdown (Direct Downtime) | Catastrophic functional failure in a critical Equipment Unit (Level 6 Pump). |
| 8 | High Priority Process Work | Performance degradation with imminent risk of shutdown. |
| 7 | Regulated Preventive Maintenance (PM) | Instrumented safety calibrations required by law. |
| 6 | Systematic Preventive Maintenance | Calendar or telemetry-based cyclical plans. |
| 5 | Predictive Maintenance (Analysis / Route) | Vibration inspection, planned thermography. |
| 4 | Non-Critical Corrective Work | Repair of failures with active redundancy in the system. |
| 3 | Engineering Modifications (Improvements) | CAPEX optimization projects (Non-urgent). |
| 2 | Aesthetic Work / Order and Cleanliness | Painting structures, handrails, general cleaning. |
| 1 | Work for Operational Convenience | Minor comfort adjustments or administrative support. |

### Schema: INV

#### 4.25 InventoryTransaction.transactionType

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| RECEIPT | Inventory input (purchase, return, transfer). | Stock Intake |
| ISSUE | Inventory output (consumption in Work Order). | Charge to WO Costs |
| ADJUSTMENT | Manual/automatic adjustment due to physical count discrepancy. | Inventory Reconciliation |

#### 4.26 SparePart.status

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| ACTIVE | Active and available for consumption and purchases. | Stock Management |
| OBSOLETE | Obsolete, no new purchase allowed (kept for history). | ISO 55001 Lifecycle |
| SUSPENDED | Temporarily blocked due to quality control or supplier issues. | Quality Control |

#### 4.27 SparePart.stockPolicy

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| REORDER_POINT | Replenish when inventory reaches an activation threshold (trigger). | |
| MIN_MAX | Maintain stock between minimum and maximum levels. | |
| JUST_IN_TIME | Replenish only when demand is expected. | |

### Schema: VIS

#### 4.28 IsolationPoint.isolationType

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| ELECTRICAL | Opening of circuit breakers or physical disconnection. | Electrical LOTO (OSHA) |
| MECHANICAL | Mechanical locks, pins, or physical blocks. | Mechanical LOTO |
| PNEUMATIC | Bleeding and locking of compressed air or gas lines. | Pneumatic LOTO |
| HYDRAULIC | Closing of fluid valves and accumulator bleeding. | Hydraulic LOTO |
| CHEMICAL | Process fluid or hazardous chemical isolation via Double Block and Bleed (DBB), spectacle blind, or physical line break. | Chemical / Process LOTO |
| THERMAL | Thermal isolation of hot or cryogenic surfaces. | Thermal LOTO |
| GRAVITATIONAL | Physical blocks to prevent suspended masses from falling. | Gravitational LOTO |
| OTHER | Controlled fallback for non-standard energy isolation (e.g., radiation, vacuum) requiring mandatory description. | Controlled Fallback (`§2.3`) |

#### 4.29 MeshMapping.mappingStatus

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| MAPPED | The Equipment Unit is linked to its active Spatial Representation. | Digital Linking |
| UNMAPPED | The Equipment Unit's spatial representation is missing or unpositioned. | Incomplete Twin |
| SYNC_ERROR | Consistency or loading error between the graphics engine and the DB. | Synchronization Error |

#### 4.30 TelemetrySignal.signalType

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| TEMPERATURE | Process or surface temperature measurement (e.g., degC). | Temperature Sensor |
| PRESSURE | Fluid or gas gauge/absolute pressure measurement (e.g., psig, bar). | Pressure Sensor |
| VIBRATION | Mechanical vibration velocity or acceleration measurement (e.g., mm/s RMS). | Vibration Analysis |
| FLOW_RATE | Volumetric or mass flow rate measurement (e.g., m3/h). | Flowmeter |
| VOLTAGE | Electrical potential measurement (e.g., V). | Voltage Sensor |
| CURRENT | Electrical current draw measurement (e.g., A). | Ammeter / Current Transformer (CT) |
| RPM | Rotational shaft speed measurement (RPM). | Tachometer |
| OPERATING_HOURS | Monotonic cumulative operating hour counter. | Usage Hour Meter (MTTO-023) |
| CYCLES | Monotonic cumulative start/actuation counter. | Cycle Counter (MTTO-023) |
| DISTANCE | Cumulative travel/distance measurement (`KILOMETERS`). | Distance / Odometer Sensor |
| WEAR_DEPTH_MM | Component wear/thickness loss measurement (`WEAR_DEPTH_MM`). | Wear / Ultrasonic Thickness Sensor |

#### 4.31 VisualLayer.status

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| VISIBLE | Layer actively displayed in the spatial viewer. | Rendered State |
| HIDDEN | Layer excluded from rendering in the active Spatial Viewport. | Rendered State |
| GHOSTED | Layer visible with transparency to reveal interiors. | Rendered State |

#### 4.32 WorkOrderIsolation.isolationStatus

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| PENDING_ISOLATION | Isolation point linked to Work Order, physical lockout not yet applied. | LOTO Matrix Preparation |
| ISOLATED | Physical padlock and tag applied, awaiting physical Try-Out verification. | OSHA 1910.147 (d)(4) |
| VERIFIED_ZERO_ENERGY | Physical lockout and Try-Out attestation confirmed at zero energy. | OSHA 1910.147 (d)(6) |
| LEASED_OFFLINE | Governed by an active HMAC-SHA256 cryptographic offline safety lease for disconnected field execution. | Distributed LOTO Safety Lease (ADR-006) |
| RELEASED | Padlock removed and energy restored following formal Work Permit closure. | LOTO Restoration |

#### 4.33 WorkOrderIsolation.tryOutMethod

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| MULTIMETER_PROBE | Direct dead-test on electrical conductors using a calibrated field multimeter. | NFPA 70E / OSHA 1910.147 (d)(6) |
| ATMOSPHERIC_VENT_BLEED | Verification of depressurization by venting/bleeding to atmosphere. | Process Safety LOTO / API |
| LOCAL_PUSHBUTTON_ATTEMPT | Attempted local start to verify absence of mechanical motion. | Machine Safety / OSHA 1910.147 (d)(6) |

#### 4.34 WorkPermit.permitType

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| HOT_WORK | Work with ignition sources or open flame (requires extinguisher). | Industrial Safety (OSHA) |
| COLD_WORK | Standard work without spark hazards (mechanical, cleaning). | Industrial Safety (OSHA) |
| CONFINED_SPACE | Entry into tanks, ducts, or areas with limited ventilation. | Confined Space (High Risk) |
| ELECTRICAL | Intervention in high or medium voltage lines (requires LOTO). | Electrical Risk |
| WORK_AT_HEIGHT | Work above 2.0 m (Res. 4272/2021 Art. 3) or 1.22 m / 1.83 m (OSHA 1910.28 / 1926.501) with fall risk; >= 1.5 m unprotected edge (Art. 13). | Heights (OSHA 1910.28 / 1926.501; Res. 4272/2021) |
| EXCAVATION | Excavations, trenches, or deep earthworks. | Excavation (OSHA) |
| CHEMICAL | Handling or exposure to hazardous chemicals or noxious gases. | Chemical Risk |
| OTHER | Controlled fallback for specialized high-risk work permits not listed above. | Controlled Fallback (`§2.3`) |

#### 4.35 WorkPermit.status

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| DRAFT | Permit prepared by the executor but not yet submitted. | Authorization Cycle |
| PENDING | Submitted and in the process of evaluation and signature by the supervisor. | Authorization Cycle |
| APPROVED | Formally authorized (enables the work order). | Active Permit / FSM Trigger |
| EXPIRED | Automatically expired (the valid time window was exceeded). | Risk Control |
| REVOKED | Immediately canceled due to unsafe conditions in the field. | Emergency Intervention |
| CLOSED | Formally finished after concluding the intervention and removing LOTO. | Operation Closure |

### Schema: ADM

#### 4.36 AuditLog.actionType

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| CREATE | Initial record of a new object in the system. | ISO 9001 Audit |
| UPDATE | Modification of existing fields (tracks previous state). | ISO 9001 Audit |
| DELETE | Logical or physical deletion of a critical entity. | ISO 9001 Audit |
| QUERY | Audited read/export of sensitive or immutable audit records (Meta-Audit). | TR-001-FR-361 |
| ADJUST | Calibrated priority, inventory reconciliation, or safety override mutation. | TR-001-FR-361 |
| SECURITY_ALERT | Failed integrity hash check, brute-force lockout, or SoD violation block. | TR-003-NFR-377 / ISO 27001 |

#### 4.37 AuthToken.purpose

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| ACCESS | Short-lived bearer token for authenticated session authorization. | IAM Session Control |
| SESSION_REFRESH | Cryptographic token for rotating expired access tokens. | IAM Session Control |
| REGISTRATION | Single-use onboarding token for initial account activation. | Provisioning Security (UC-ADM-014) |
| PASSWORD_RESET | Single-use recovery token for credential reset. | Credential Recovery (UC-ADM-014) |
| OFFLINE_LOTO_LEASE | Bounded HMAC-SHA256 token authorizing disconnected LOTO operations. | Field Safety Cryptography (ADR-006) |

#### 4.38 IdempotencyLog.status

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| PROCESSING | Command execution currently in flight within an active database transaction. | ADR-007 Idempotency |
| COMPLETED | Command committed atomically; cached response returned on duplicate retries. | ADR-007 Idempotency |
| FAILED | Unrecoverable domain or validation error recorded for diagnostic audit. | ADR-007 Idempotency |

#### 4.39 RolePermission.module

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| ASSETS | Management of taxonomy, equipment, and plans. | Asset Management Domain |
| MAINTENANCE | Management of requests, backlog, and history. | Maintenance Domain |
| INVENTORY | Management of spare parts, warehouses, and movements. | Inventory Domain |
| SAFETY | Management of telemetry, LOTO permits, and isolations. | Safety Domain |
| SYSTEM | Governance, users, roles, and audit logs. | IAM Domain |

#### 4.40 User.status

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| ACTIVE | Active account authorized to interact with the platform. | Account Lifecycle |
| INACTIVE | Account deactivated temporarily or permanently (history preserved). | Account Lifecycle |
| LOCKED | Automatically locked after exceeding failed login attempts. | Brute Force Mitigation |

#### 4.41 WorkOrderAssignment.roleInWork

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| TECHNICIAN | Executing technician who performs the labor and logs wrench time. | Technical Execution |
| SUPERVISOR | Supervisor who signs the technical closure and approves LOTO. | Line Manager |
| PLANNER | Planner who designs the order, assigns spare parts, and times. | Maintenance Engineering |
| SAFETY_AUTHORITY | Authorized HSE / Isolation officer verifying high-risk permits and LOTO. | ISO 45001 Safety Governance |

#### 4.42 RolePermission.action

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| CREATE | Grants permission to create new domain records or drafts within the module. | RBAC Granular Authorization (`FR-248`) |
| READ | Grants read-only view and query access to module records. | RBAC Granular Authorization (`FR-248`) |
| EDIT | Grants permission to modify existing mutable records within the module. | RBAC Granular Authorization (`FR-248`) |
| DELETE | Grants permission to soft-delete or logically deactivate eligible records. | RBAC Granular Authorization (`FR-248`) |
| APPROVE | Grants supervisory authority to authorize permits, closures, or high-risk actions. | RBAC Granular Authorization (`FR-248`) |
| AUDIT | Grants compliance and forensic inspection rights over module trails. | RBAC Granular Authorization (`FR-248`) |
| EXECUTE | Grants field execution authority (e.g., LOTO isolations, work order completion). | RBAC Granular Authorization (`FR-248`) |

#### 4.43 AuditRetentionPartition.integrityStatus

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| VERIFIED_INTACT | Partition anchor hash matches the final sealed audit record within the retention window. | ISO/IEC 27001:2022 A.8.15 (Logging) & A.8.24 / ADR-003 (`FR-350`) |
| VERIFYING_IN_PROGRESS | Asynchronous cryptographic anchor verification is executing on the partition segment. | Forensic Integrity Check (`FR-351`) |
| TAMPER_BREACH_DETECTED | Cryptographic anchor mismatch or missing chained link detected within the partition window. | Tamper Quarantine (`TR-003-NFR-377`) |

#### 4.44 PlantLayoutRevision.status

| Value | Meaning | Reference Norm / Concept |
| --- | --- | --- |
| DRAFT | Uploaded spatial layout revision awaiting MOC engineering validation and approval. | ISO 55001 Management of Change |
| ACTIVE | Approved spatial layout revision currently serving as the authoritative plant representation for the Level 4 Functional Location. | ISO 55001 Clause 7.5 |
| SUPERSEDED | Historical spatial layout revision replaced by a newer approved revision, retained for audit traceability. | ISO 9000 Record Retention |

## 5. Domain Safety & Segregation of Duties (SoD) Constants

This section serves as the canonical Single Source of Truth (SSoT) for domain-level Segregation of Duties rules and deterministic safety thresholds referenced across screen contracts, RBAC validation engines, and safety interlocks.

### 5.1. Segregation of Duties (SoD) Matrix Rules (`TR-006`)

Let $P_r \subseteq \text{RbacModule} \times \text{RbacAction}$ denote the permissions assigned to a role $r$, and let $P_{\text{effective}}(u) = \bigcup_{r \in R_u} P_r$ denote the multi-role permission union for user $u$ ([TR-006](../../requirements/common/TR-006.md#functional-requirements-fr)). Both single-role configuration (`Role.ValidateSoD()`) and user role assignment (`ISodValidationEngine`) unconditionally block any assignment matching a prohibited pair in $\mathcal{C}_{\text{SoD}}$ and record `AuditActionType.SECURITY_ALERT` on bypass attempts:

| Rule Code | Prohibited Permission Pair | Domain Governance Rationale |
| :--- | :--- | :--- |
| **`SOD-SAF-01`** | `(SAFETY, CREATE/EXECUTE)` $\land$ `(SAFETY, APPROVE)` | **LOTO & Permit Self-Approval:** Prevents field executors or project engineers from autonomously approving their own high-risk Work Permits, Commissioning Gate releases, or LOTO overrides (`ISO 45001 §8.1`). |
| **`SOD-INV-01`** | `(INVENTORY, CREATE/EXECUTE)` $\land$ `(INVENTORY, APPROVE/AUDIT)` | **Inventory Fraud Prevention:** Separates warehouse movement execution from supervisory stock write-off approval and independent financial reconciliation (`ISO 55001`). |
| **`SOD-MTTO-01`** | `(MAINTENANCE, EXECUTE)` $\land$ `(MAINTENANCE, APPROVE)` | **Work Order Closure Governance:** Enforces strict separation between field technical completion (`COMPLETE`) and supervisory administrative closure (`CLOSED`). |
| **`SOD-SYS-01`** | `(SYSTEM, CREATE/EDIT/DELETE)` $\land$ `(SYSTEM, AUDIT)` | **Audit Trail Independence (Non-Root Roles):** Separates IAM user/role administration from forensic WORM audit inspection and tamper verification (`ISO 27001 A.5.3`). |

### 5.2. Operational Safety & Spatial Clearance Thresholds

| Domain Mechanism | Parameter / Hazard Class | Canonical Threshold | Safety Invariant & Normative Basis |
| :--- | :--- | :--- | :--- |
| **Zero-Energy Verification** | Electrical Voltage (`V`) | `0.0 V` | `MeasuredValue > 0.0 V` triggers fail-safe negative interlock lock and evacuation broadcast (`OSHA 1910.147 §(d)(6)` / `NFPA 70E Art. 120.6`). |
| **Zero-Energy Verification** | Process Pressure (`P`) | `0.5 psig` | `MeasuredValue > 0.5 psig` blocks LOTO Zero-Energy confirmation and mechanical decoupling (`DTEAM Instrumentation Tolerance`; `OSHA 1910.147(d)(5)/(6)` zero-energy verification, aligned with `OSHA 1910.119` atmospheric tank limit <= 0.5 psig). |
| **SIMOPS Clearance Radius** | `HOT_WORK` | `15 m` | Dynamic circular/corridor clearance radius around point or linear ignition sources (`DTEAM Hydrocarbon Perimeter`; `API Std 2015 / API RP 2009` 15 m [50 ft] vapor/ignition buffer, stricter than `NFPA 51B / OSHA 1910.252` 35 ft [10.7 m]). |
| **SIMOPS Clearance Radius** | `CONFINED_SPACE` | `13 m` | Dynamic containment clearance radius around confined-space permit zones (`DTEAM Domain Policy`; SIMOPS containment perimeter under `API Std 2015 / OSHA 1910.146`). |
| **SIMOPS Clearance Radius** | Default (`ELECTRICAL`, `WORK_AT_HEIGHT`, `EXCAVATION`, `CHEMICAL`, `COLD_WORK`) | `5 m` | Default asset-envelope operational perimeter when specialized high-radius zones do not apply. |

## 6. Physical Mapping and Data Dictionary

For details on the physical mapping, relational schema, and `JSONB` payload contracts, see [DT-ERD-DOC-001](../entity-relationship/DT-ERD-DOC-001.md) and its Single Source of Truth in [DT-ERD-DOC-001 §6](../entity-relationship/DT-ERD-DOC-001.md#6-jsonb-payload-contracts).

## 7. Final Notes

- The domain model must remain the business source of truth until the physical ERD is generated.
- Controlled vocabularies that are stable and of low cardinality can be enforced via CHECK constraints.
- Vocabularies that are likely to change or grow must be moved to lookup tables.
- Failure and audit logs must remain append-only and traceable.
- Safety-related vocabulary for permits and isolation points must be treated as controlled compliance data, not as free text.
