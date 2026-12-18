---
id: DT-DM-DOC-002
version: "1.6"
updated: 2026-12-18
status: Approved
author: Juan David Julio
standards:
  - ISO 9001:2015
  - ISO 14224:2016
  - ISO 55001:2014
  - ISO 45001:2018
  - Domain-Driven Design (DDD)
---

# Domain Behavior Traceability

## 1. Purpose

This document establishes the Single Source of Truth (SSoT) for the behavior of the classes in the Digital Twin domain model. Its objective is to map each method (operation) of the entities and aggregate roots to the MVP User Stories, Functional Requirements (FR), Non-Functional Requirements (NFR), and normative engineering standards, guaranteeing the strict traceability required by the ISO 9001:2015 standard.

Additionally, the document justifies the existence of each method under the principles of **Domain-Driven Design (DDD)**. Method signatures use the **PascalCase** convention, in preparation for physical implementation in C# (.NET).

---

## 2. Layer 1: Asset Taxonomy (ISO 14224)

### 2.1. `FunctionalLocation` (`<<Aggregate Root>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `AddChild(child: FunctionalLocation): void` | Hierarchically links a child node validating that its `hierarchyLevel` is strictly greater (lower level in ISO) than the parent's. | [INV-027](../../requirements/user-stories/inv/INV-027.md)<br>FR-160, FR-161 | **Encapsulation:** As an aggregate root, the location must govern and validate business rules when nesting dependencies. |
| `RemoveChild(childId: UUID): void` | Removes a child node, previously validating that the location has no installed assets (`EquipmentUnit`) or orphaned sub-hierarchies. | [INV-027](../../requirements/user-stories/inv/INV-027.md)<br>FR-163 | **Lifecycle Invariant:** Protects against data orphanage and ensures logical constraints before allowing deletion. |
| `ReorganizeTree(newParentId: UUID): void` | Changes the parent node of the current location, validating that the movement does not generate logical inconsistencies or infinite cycles. | [INV-027](../../requirements/user-stories/inv/INV-027.md)<br>FR-162, NFR-167, NFR-168 | **Rich Behavior:** Changing hierarchy is a complex business rule, not a simple _setter_. It delegates the verification of its own consistency to the entity before moving. |
| `InstallEquipment(equipment: EquipmentUnit): void` | Installs an asset in the operational position, transitioning its lifecycleStatus to `INSTALLED` (`maintenanceStatus = OPERATIONAL`, `operationalStatus = STANDBY`), and formally generating a new `AssetInstallation` history record. | [INV-025](../../requirements/user-stories/inv/INV-025.md)<br>FR-591, FR-594, NFR-596 | **Business Invariant:** Validates that the position is not occupied, the equipment is operational/available, and explicitly records the domain timeline for MTBF tracking under a single atomic transaction. |
| `UninstallEquipment(): EquipmentUnit` | Removes the asset from the operational location, closing (setting `removed_at`) the current `AssetInstallation` history record and returning the unlinked equipment. | [INV-025](../../requirements/user-stories/inv/INV-025.md)<br>FR-591, FR-592, NFR-596 | **State Machine:** Breaks the link, secures the timeline evidence, and enables the equipment for physical relocation to storage or repair. |

### 2.2. `EquipmentUnit` (`<<Aggregate Root>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `Activate(): void` | Formalizes the equipment commissioning (Commissioning Gate), validating the mandatory presence of physical limits (Boundaries), mapped LOTO points, and at least one attached manufacturer manual (`PDF`) `MediaAttachment` (`FR-144`) before transitioning lifecycleStatus from `COMMISSIONING` to `INSTALLED` and operationalStatus to `UP` / `STANDBY`. | [INV-007](../../requirements/user-stories/inv/INV-007.md)<br>FR-139, FR-140, FR-144, NFR-144 | **Rich Behavior:** Represents the "Commissioning" business concept. Blocks activation if technical, documentary, or safety configurations are missing. |
| `AttachManufacturerManual(fileUrl: String, integrityHashSha256: String): void` | Attaches a SHA-256 verified manufacturer manual (`PDF`) `MediaAttachment` to the equipment unit prior to Commissioning Gate evaluation (`FR-144`). | [INV-007](../../requirements/user-stories/inv/INV-007.md)<br>FR-144 | **Documentary Integrity:** Enforces pre-commissioning manual availability via Valet Key upload (`ADR-008`). |
| `ValidateChronology(): void` | Validates that the lifecycle milestone sequence maintains logical coherence (e.g., `operationStartDate >= purchaseDate`). | [INV-005](../../requirements/user-stories/inv/INV-005.md)<br>FR-119 | **Domain Invariant:** Protects against temporal paradoxes that would corrupt historical reliability metrics. |
| `DefineBoundaries(boundaryStart: String, boundaryEnd: String): void` | Establishes the asset's physical boundaries to avoid ambiguity when recording interventions and downtime. | [MTTO-029](../../requirements/user-stories/mtto/MTTO-029.md)<br>FR-091, FR-092, FR-096 | **ISO 14224 Rule:** Encapsulates the normative obligation to delimit where the physical equipment begins and ends within the industrial process. |
| `UpdateOperationalStatus(newStatus: Enum): void` | Transitions the operational condition (`UP`, `DOWN`, `STANDBY` per DT-DM-DOC-001 §4.4). | [MTTO-002](../../requirements/user-stories/mtto/MTTO-002.md)<br>FR-014<br>[INV-025](../../requirements/user-stories/inv/INV-025.md)<br>FR-592, FR-594 | **Logic Centralization:** Prevents accidental state modifications (Primitive Obsession). Emits Domain Events when operational state changes. |
| `AddSubunit(subunit: Subunit): void` | Links a subcomponent (ISO Level 7) to the internal hierarchy of the physical equipment. | [MTTO-029](../../requirements/user-stories/mtto/MTTO-029.md)<br>FR-092, NFR-094<br>[VIS-012](../../requirements/user-stories/vis/VIS-012.md)<br>FR-239, NFR-246 | **Aggregate Control:** As an Aggregate Root, it is solely responsible for adding and managing the collection of its internal parts to maintain consistency without cycles or duplication. |
| `Decommission(reason: String, disposalDate: Date): void` | Permanently retires the asset from operational service (`lifecycleStatus = DECOMMISSIONED`, `operationalStatus = DOWN`, `maintenanceStatus = OPERATIONAL`), clears `functionalLocationId = null`, closes the active `AssetInstallation` (`tax.asset_installations`) record (`removed_at = now()`) to release the physical slot without violating `uq_equipment_units_functional_location_id`, and records `disposalReason` and `disposalDate`. | [VIS-012](../../requirements/user-stories/vis/VIS-012.md)<br>FR-243, NFR-246<br>[INV-005](../../requirements/user-stories/inv/INV-005.md)<br>FR-119<br>ISO 55001:2014 § 8.3 | **Lifecycle Invariant:** Logical destructive operation (soft-delete / disposal) that unmounts the asset, frees the functional location slot, and ensures a retired equipment unit cannot receive future maintenance plans or operational swaps while preserving historical reliability archives. |
| `RejectCommissioning(reason: String): void` | Returns the asset during the commissioning process, recording the technical reason for rejection in `RejectionReason`. | [INV-007](../../requirements/user-stories/inv/INV-007.md)<br>FR-141 | **State Machine (Validation):** Completes the commissioning flow allowing rejection of assets that do not meet the data completeness norm (FR-138), requiring a justifying string. |
| `TransitionToStorage(warehouseId: UUID): void` | Sets `lifecycleStatus = IN_STORAGE`, `operationalStatus = STANDBY`, `maintenanceStatus = OPERATIONAL` (preserving existing `healthStatus`) and links custody to `warehouseId`. | [INV-025](../../requirements/user-stories/inv/INV-025.md)<br>FR-592, FR-593 | **State Transition:** Moves the lifecycle of the serialized asset back to inventory under warehouse control when swapped out of an active functional location as a serviceable spare. |
| `TransitionToRepair(warehouseId: UUID): void` | Sets `lifecycleStatus = IN_STORAGE`, `operationalStatus = DOWN`, `maintenanceStatus = UNDER_MAINTENANCE`, `healthStatus = SERIOUS` and links custody to `warehouseId` for workshop overhaul. | [INV-025](../../requirements/user-stories/inv/INV-025.md)<br>FR-592, FR-593 | **Lifecycle:** Enables the asset for corrective repair or reconditioning flows (rebuildable) following uninstallation. |
| `TransitionToDamaged(warehouseId: UUID): void` | Sets `lifecycleStatus = IN_STORAGE`, `operationalStatus = DOWN`, `maintenanceStatus = UNDER_MAINTENANCE`, `healthStatus = CRITICAL` and links custody to `warehouseId` when dismounted due to severe failure awaiting reliability triage. | [INV-025](../../requirements/user-stories/inv/INV-025.md)<br>FR-592, FR-593 | **Safety & Reliability Guard:** Quarantines severely damaged rotable units from being re-mounted prior to workshop overhaul or formal decommissioning. |

### 2.3. `Subunit` (`<<Entity>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `AddMaintainableItem(item: MaintainableItem): void` | Links a maintainable item (Level 8) to the subsystem. | [MTTO-029](../../requirements/user-stories/mtto/MTTO-029.md)<br>FR-092, NFR-094<br>[VIS-012](../../requirements/user-stories/vis/VIS-012.md)<br>FR-239 | **Hierarchical Control:** Encapsulates the addition of lower-level components, ensuring the hierarchical tree is built in a controlled manner. |

### 2.4. `MaintainableItem` (`<<Entity>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `UpdateStatus(newStatus: Enum): void` | Transitions the status of the item (e.g., from `OPERATIONAL` to `FAILED` or `REPLACED`). | [MTTO-002](../../requirements/user-stories/mtto/MTTO-002.md)<br>FR-011, FR-012<br>[VIS-012](../../requirements/user-stories/vis/VIS-012.md)<br>FR-243 | **State Machine:** Protects the `Status` attribute, ensuring that failure reports affect the lifecycle of the specific component that failed. |

---

## 3. Layer 2: Maintenance Management (MTTO)

### 3.1. `WorkRequest` (`<<Aggregate Root>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `ApproveAsWorkOrder(): WorkOrder` | Evaluates the request and, if valid, promotes it by returning a newly instantiated Work Order inheriting priority and scope. | [MTTO-026](../../requirements/user-stories/mtto/MTTO-026.md)<br>FR-059, FR-060, NFR-062<br>[MTTO-001](../../requirements/user-stories/mtto/MTTO-001.md)<br>FR-005 | **Factory Method:** The request acts as a factory for the work order, maintaining the traceability of the origin of the work and calculated RIME priority score. |
| `Reject(reason: String): void` | Marks the request as `REJECTED`, capturing the mandatory reason (duplicate, false alarm, out of scope). | [MTTO-026](../../requirements/user-stories/mtto/MTTO-026.md)<br>FR-059, NFR-062 | **Auditability:** Retains the record of why an intake flow was discarded without deleting it from the database. |

### 3.2. `MaintenancePlan` (`<<Aggregate Root>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `GenerateWorkOrder(targetDate: DateTime): WorkOrder` | Acts as a Factory to instantiate a new `WorkOrder` inheriting the tasks, spare parts, and specialties from the plan. When `maintenanceMethod == CONDITION_BASED`, `GenerateWorkOrder()` maps the resulting `WorkOrder.maintenanceMethod` to `PREDICTIVE` (satisfying `ck_work_orders_maintenance_method`). | [MTTO-001](../../requirements/user-stories/mtto/MTTO-001.md)<br>FR-003, FR-005 | **Factory Method:** Centralizes the recurring logic. The plan knows exactly how to clone its specifications into an executable instance. |
| `Suspend(reason: String): void` | Changes the plan to an `INACTIVE` state, temporarily stopping the generation of new WOs with a documented reason. | [MTTO-001](../../requirements/user-stories/mtto/MTTO-001.md)<br>FR-006, NFR-007 | **State Machine:** Useful during general plant shutdowns or operational changes without deleting the plan configuration. |
| `Archive(): void` | Changes the plan to an `ARCHIVED` state marking it as obsolete, preserving the full execution history. | [MTTO-001](../../requirements/user-stories/mtto/MTTO-001.md)<br>FR-006<br>[ADM-032](../../requirements/user-stories/adm/ADM-032.md)<br>FR-350, FR-358<br>ISO 55001:2014 § 7.6 | **Document Retention:** ISO 55001 compliance regarding the retention of obsolete maintenance strategies without physical deletion. |
| `CalculateNextTriggerLimit(currentUsage: Decimal): void` | Calculates the next telemetry trigger threshold by adding the `IntervalValue` to the current cumulative usage reading. | [MTTO-023](../../requirements/user-stories/mtto/MTTO-023.md)<br>FR-583, FR-585, FR-590 | **Telemetry (Usage):** Defines the target of the next WO based on physical variable accumulation (hour meters/cycles) maintaining high-precision decimals. |

### 3.3. `WorkOrder` (`<<Aggregate Root>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `Schedule(scheduledDate: DateTime): void` | Transitions the WO to a `SCHEDULED` state, assigning a time window for execution. | [MTTO-001](../../requirements/user-stories/mtto/MTTO-001.md)<br>FR-003, FR-005<br>[MTTO-026](../../requirements/user-stories/mtto/MTTO-026.md)<br>NFR-062 | **State Machine:** First step of formal planning, locking the execution window and enabling material staging. |
| `RequireIsolation(isolationPointId: UUID): void` | Links a physical LOTO point (`IsolationPoint`) that must be mandatorily locked out before work. | [VIS-011](../../requirements/user-stories/vis/VIS-011.md)<br>FR-228, FR-230 | **Safety Precondition:** Builds the required safety matrix for the safe execution of maintenance. |
| `StartExecution(): void` | Transitions to `IN_PROGRESS`. Internally validates that an approved `WorkPermit` exists and that all LOTO isolations are in a safe state (Zero Energy). | [VIS-011](../../requirements/user-stories/vis/VIS-011.md)<br>FR-225, NFR-229<br>[MTTO-002](../../requirements/user-stories/mtto/MTTO-002.md)<br>FR-010 | **Critical Invariant (Fail-Safe):** Prevents the start of hazardous work. The behavior encapsulates life and safety validations. |
| `CompleteExecution(actualLaborHours: Decimal): void` | Transitions to `COMPLETE` (Pending Review). Records the wrench time by the technician in the field. | [MTTO-002](../../requirements/user-stories/mtto/MTTO-002.md)<br>FR-010, FR-014 | **State Machine:** Separates physical completion (technician) from administrative closure (audit). |
| `CloseAdministratively(): void` | Transitions to `CLOSED`. Validates that failure codes (ISO 14224) and actual consumptions are correctly filled out. | [MTTO-002](../../requirements/user-stories/mtto/MTTO-002.md)<br>FR-012, FR-014 | **Quality Control:** Guarantees the completeness of the maintenance record for reliability KPIs before its final immutability. |
| `ReportFailure(maintainableItemId: UUID, mode: Enum, mechanism: Enum, cause: Enum, detectionMethod: Enum, operationalCondition: Enum, operationalImpact: Enum, downtime: Decimal, technicianNotes: String): void` | Creates and links a complete `FailureRecord` to the WO, applying the ISO 14224 taxonomy (mode, cause, mechanism, detection method, and impacts) alongside quantitative downtime and qualitative observations. | [MTTO-002](../../requirements/user-stories/mtto/MTTO-002.md)<br>FR-011, FR-012 | **Rich Behavior:** The WO governs the failure reporting by capturing the entirety of the dimensions required by ISO 14224. |
| `AddMediaAttachment(fileUrl: String, fileType: Enum, integrityHashSha256: String, capturedOffline: Boolean): void` | Attaches multimedia evidence to the technical closure alongside its client-computed SHA-256 digest and offline capture flag. | [MTTO-002](../../requirements/user-stories/mtto/MTTO-002.md)<br>FR-013<br>[TR-003](../../requirements/common/TR-003.md)<br>NFR-376 | **Traceability & Integrity:** Adds immutable Value Objects (`MediaAttachment`) protected against post-capture tampering. |
| `SuspendExecution(reason: String): void` | Immediately halts the work order (transitions `current_status` to `SUSPENDED`) if unsafe conditions or active hazardous energy are detected. | [VIS-011](../../requirements/user-stories/vis/VIS-011.md)<br>FR-232, NFR-234 | **Critical Invariant (LOTO Fail-Safe):** If IoT telemetry detects active energy during execution, the WO protects human life by immediately halting work and logging the safety breach reason. |

### 3.4. `BacklogItem` (`<<Entity>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `UpdatePriorityScore(score: int): void` | Updates the consolidated score. The calculation is injected by a domain service (`IRimeCalculator`). | [MTTO-026](../../requirements/user-stories/mtto/MTTO-026.md)<br>FR-058, FR-060, FR-074<br>ADR-002 | **Inversion of Control:** Allows the RIME calculation strategy to change (from static to dynamic) without modifying the entity. |
| `Defer(reason: String): void` | Changes the status to `DEFERRED`, intentionally postponing the work. | [MTTO-026](../../requirements/user-stories/mtto/MTTO-026.md)<br>FR-065, NFR-062 | **State Machine:** Represents a managerial decision regarding the operational backlog with mandatory reason tracking. |

### 3.5. `FailureRecord` (`<<Entity>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `UpdateClassification(mode: Enum, mechanism: Enum, cause: Enum): void` | Allows correcting or updating the taxonomy of the recorded failure. | [MTTO-002](../../requirements/user-stories/mtto/MTTO-002.md)<br>FR-011, FR-012 | **Controlled Mutation:** Allows QA audit (supervisor) before the final closure of the WO. |

---

## 4. Layer 3: Resource Control (INV)

### 4.1. `SparePart` (`<<Aggregate Root>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `UpdateStockPolicy(policy: Enum, reorderPoint: Decimal, maxCapacity: Decimal): void` | Modifies the replenishment rules for the spare part. | [INV-031](../../requirements/user-stories/inv/INV-031.md)<br>FR-173, FR-174<br>[INV-021](../../requirements/user-stories/inv/INV-021.md)<br>FR-147 | **Business Configuration:** Encapsulates the logic of how and when the system should generate stock replenishment alerts. |
| `ReserveStock(quantity: Decimal): void` | Increases the reserved quantity (`ReservedQuantity`). Fails if it exceeds the available physical quantity. | [INV-006](../../requirements/user-stories/inv/INV-006.md)<br>FR-126, FR-128 | **Critical Invariant:** Protects inventory ensuring that materials planned for future WOs are not accidentally consumed. |
| `ReleaseReservation(quantity: Decimal): void` | Decreases the reserved quantity when a planned WO is canceled or rescheduled. | [INV-006](../../requirements/user-stories/inv/INV-006.md)<br>FR-126, FR-128 | **State Consistency:** Frees committed stock so it becomes available again for general operations. |
| `ReceiveStock(quantity: Decimal): void` | Increases the quantity on hand (`QuantityOnHand`) after entering the warehouse. | [INV-006](../../requirements/user-stories/inv/INV-006.md)<br>FR-125 | **Inventory Transaction:** Single point of mutation for material entries, preventing direct manual assignments to the attribute. |
| `IssueStock(quantity: Decimal): void` | Decreases the quantity on hand and the reserved quantity (if applicable), recording the actual consumption. | [INV-006](../../requirements/user-stories/inv/INV-006.md)<br>FR-127 | **Inventory Transaction:** Guarantees that more stock is not issued than physically exists. |

### 4.2. `MaterialRequirement` (`<<Entity>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `MarkAsReserved(): void` | Changes the `IsReserved` flag to `true` once the central inventory confirms material availability. | [INV-006](../../requirements/user-stories/inv/INV-006.md)<br>FR-126 | **Transactional Integrity:** Coordinates the status of the WO planning with the actual physical reservation in the `SparePart`. |
| `RecordConsumption(actualQuantity: Decimal): void` | Records the final quantity of spare parts used during the Work Order execution. | [INV-006](../../requirements/user-stories/inv/INV-006.md)<br>FR-127<br>[MTTO-002](../../requirements/user-stories/mtto/MTTO-002.md)<br>FR-010 | **Technical Closure:** Allows capturing the difference between the planned and consumed quantity to adjust inventories and costs (KPIs). |

### 4.3. `Supplier` (`<<Aggregate Root>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `UpdateContactInfo(contactInfo: String, warrantyTerms: String): void` | Updates the operational contact data (`contact_info`) and commercial warranty terms (`warranty_terms`) for the supplier. | [INV-031](../../requirements/user-stories/inv/INV-031.md)<br>FR-170, FR-174<br>[MTTO-030](../../requirements/user-stories/mtto/MTTO-030.md)<br>FR-105 | **Administrative Consistency:** Master Data requires mutation. If a supplier changes contact details or commercial warranty terms, the entity must be updated to avoid breaking historical foreign keys in `inv.spare_parts` (which enforces `ON DELETE RESTRICT`; procurement archival/deactivation is governed via `SparePart.status` transitions outside `inv.suppliers`). |

### 4.4. `Warehouse` (`<<Aggregate Root>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `UpdateCapacity(newCapacity: Decimal): void` | Updates the physical storage capacity (`capacity`) of the warehouse facility. | [INV-006](../../requirements/user-stories/inv/INV-006.md)<br>FR-125, NFR-136<br>[INV-021](../../requirements/user-stories/inv/INV-021.md)<br>FR-147 | **Physical Reality Sync:** Warehouses can be expanded or remodeled; the system model must mutate `inv.warehouses.capacity` to reflect physical reality and prevent overfilling (granular bin blocking is governed via `Locator.Deactivate()`). |
| `AddLocator(aisle: String, rack: String, shelf: String, barcode: String): UUID` | Spawns a physical sub-location (`Locator`) within the warehouse boundaries. | [INV-006](../../requirements/user-stories/inv/INV-006.md)<br>FR-125, FR-127<br>[INV-031](../../requirements/user-stories/inv/INV-031.md)<br>FR-173 | **Aggregate Root Factory:** The Warehouse controls the creation, validation, and indexing of its internal physical storage bins (`inv.locators`). |

### 4.5. `Locator` (`<<Entity>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `UpdateBarcode(newCode: String): void` | Assigns or updates the physical scanning tag for the bin. | [INV-006](../../requirements/user-stories/inv/INV-006.md)<br>FR-125, FR-127, NFR-132 | **Physical Tracking:** Allows synchronization with mobile optical scanning devices (Barcode / QR). |
| `Deactivate(): void` | Sets the `IsActive` boolean flag to false. | [INV-006](../../requirements/user-stories/inv/INV-006.md)<br>FR-125, FR-126 | **State Control:** Disables a damaged or decommissioned bin, preventing new stock placements without deleting transaction history. |

---

## 5. Layer 4: Digital Twin Convergence (VIS)

### 5.1. `WorkPermit` (`<<Aggregate Root>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `Approve(): void` | Transitions the permit to the `APPROVED` state, enabling it operationally. | [VIS-011](../../requirements/user-stories/vis/VIS-011.md)<br>FR-225<br>[VIS-008](../../requirements/user-stories/vis/VIS-008.md)<br>FR-182 | **Operational Precondition:** WOs depend on this state to allow the transition to "In Progress" (Fail-Safe). |
| `Revoke(reason: String): void` | Transitions to `REVOKED` immediately due to unsafe conditions or active hazards. | [VIS-011](../../requirements/user-stories/vis/VIS-011.md)<br>FR-225, FR-232, NFR-234 | **Safety Invariant:** Requires non-empty justification (`reason`). Immediately revokes field work authorization. |
| `Expire(): void` | Transitions to `EXPIRED` automatically when the authorized time window elapses. | [VIS-008](../../requirements/user-stories/vis/VIS-008.md)<br>FR-187, NFR-192<br>[VIS-011](../../requirements/user-stories/vis/VIS-011.md)<br>FR-225, NFR-229<br>ISO 45001:2018 § 8.1.2 | **State Machine:** Represents the strict temporal expiration of permits to work, preventing hazardous work under stale approvals. |
| `Close(): void` | Transitions to `CLOSED` once the intervention is finished and all LOTO padlocks are removed. | [VIS-011](../../requirements/user-stories/vis/VIS-011.md)<br>FR-231<br>[VIS-008](../../requirements/user-stories/vis/VIS-008.md)<br>FR-187 | **State Transition:** Formal and documental closure of the permit following completion of work. |

### 5.2. `IsolationPoint` (`<<Entity>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `MarkAsVerified(): void` | Changes the `IsVerified` flag to `true` after physical engineering inspection. | [VIS-011](../../requirements/user-stories/vis/VIS-011.md)<br>FR-228, FR-230, NFR-229 | **Master Data (Safety):** Certifies that the physical isolation point (breaker, valve, blind flange) effectively isolates equipment energy before locking out. |

### 5.3. `WorkOrderIsolation` (`<<Entity>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `VerifyIsolation(padlockTagId: String): void` | Sets `IsIsolated` to `true`, transitions `IsolationStatus` to `ISOLATED`, records `IsolatedAt` timestamp, and binds the physical lock/tag ID. | [VIS-011](../../requirements/user-stories/vis/VIS-011.md)<br>FR-228, FR-230 | **LOTO Sequencing:** Enforces positive mechanical or electrical lockout before Try-Out verification. |
| `ConfirmTryOut(method: TryOutMethod, observedReading: String, technicianSignatureHash: String, telemetrySnapshot: JSON): void` | Sets `TryOutConfirmed` to `true`, transitions `IsolationStatus` to `VERIFIED_ZERO_ENERGY`, records `TryOutAt`, physical `TryOutMethod`, observed reading metric, and captures the tamper-evident signature hash and IoT sensor snapshot ([DT-ERD-DOC-001 §6.6](../entity-relationship/DT-ERD-DOC-001.md#66-viswork_order_isolationstelemetry_snapshot)). | [VIS-011](../../requirements/user-stories/vis/VIS-011.md)<br>FR-230, FR-231, TR-001 | **OSHA 1910.147 (d)(6) Compliance:** Mandates immutable evidence of physical absence-of-energy test before work order can enter execution. |
| `AcquireOfflineLease(leaseHolderUserId: UUID, leasedUntil: DateTime): void` | Transitions `IsolationStatus` to `LEASED_OFFLINE` and assigns a bounded cryptographic safety lease (`LeaseHolderUserId`, `LeasedUntil`) to the disconnected technician device. | [VIS-011](../../requirements/user-stories/vis/VIS-011.md)<br>NFR-238<br>[ADR-006](../../architecture/adr/ADR-006.md) | **Distributed Safety Lock:** Delegates bounded offline LOTO authority while preventing concurrent central mutations until lease reconciliation or expiry. |
| `ReleaseOfflineLease(): void` | Clears `LeaseHolderUserId` and `LeasedUntil` upon online outbox reconciliation or lease expiration, restoring standard synchronous lock evaluation. | [VIS-011](../../requirements/user-stories/vis/VIS-011.md)<br>NFR-238<br>[ADR-006](../../architecture/adr/ADR-006.md) | **State Reconciliation:** Ends the disconnected lease window cleanly once offline commands are ingested. |

### 5.4. `PlantLayoutRevision` (`<<Aggregate Root>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `CreateDraft(functionalLocationId: UUID, revisionCode: String, blobStorageUri: String, checksumSha256: String): void` | Instantiates a new spatial layout revision in `DRAFT` status bound to a Level 4 `FunctionalLocation` with a verified SHA-256 checksum. | ISO 55001 Management of Change | **Spatial Version Control:** Enforces immutable checksum integrity and Level 4 spatial binding before layout activation. |
| `ApproveAndActivate(approverUserId: UUID): void` | Transitions the revision from `DRAFT` to `ACTIVE`, automatically transitioning any prior `ACTIVE` revision for the same `FunctionalLocation` to `SUPERSEDED` (preserving at most one `ACTIVE` revision per Level 4 site/area) and recording an immutable MOC `AuditLog` entry. | ISO 55001 Management of Change | **Single Active Layout Invariant:** Atomically enforces at most one `ACTIVE` layout per `FunctionalLocation` with MOC audit traceability. |
| `Supersede(): void` | Transitions an `ACTIVE` revision to `SUPERSEDED` when replaced by a newer approved layout. | ISO 55001 Management of Change | **Lifecycle Governance:** Preserves historical spatial revisions for auditability without deleting superseded blueprints. |

---

## 6. Layer 5: Safety and Governance (ADM)

### 6.1. `User` (`<<Aggregate Root>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `AssignRole(roleId: UUID): void` | Links a role to the user, granting the associated permission package. | [ADM-013](../../requirements/user-stories/adm/ADM-013.md)<br>FR-251 | **Access Control:** Manages the Many-to-Many relationship between users and roles through the aggregate root under least privilege union. |
| `RemoveRole(roleId: UUID): void` | Revokes a role previously assigned to the user. | [ADM-013](../../requirements/user-stories/adm/ADM-013.md)<br>FR-251, FR-254, NFR-257 | **Principle of Least Privilege:** Allows access to be withdrawn dynamically with immediate session propagation. |
| `RecordFailedLogin(): void` | Increments `failedLoginAttempts` (`adm.users.failed_login_attempts`). If the counter reaches or exceeds the threshold, sets the `lockoutUntil` (`adm.users.lockout_until`) UTC timestamp to enforce temporary account lockout (`LOCKED` computed state). | [ADM-014](../../requirements/user-stories/adm/ADM-014.md)<br>FR-260, NFR-268 | **Brute Force Protection:** Encapsulates the account lockout logic within the user object itself, preventing the application service from corrupting the rules. |
| `RegisterSuccessfulLogin(): void` | Resets `failedLoginAttempts` to `0`, clears `lockoutUntil` (`null`), and updates `lastLoginAt` (`adm.users.last_login_at`). | [ADM-014](../../requirements/user-stories/adm/ADM-014.md)<br>FR-258, FR-260, NFR-268 | **Security Cycle:** Restores the user's trust state after valid authentication. |
| `UpdatePassword(newPasswordHash: String): void` | Updates the user's access credential. | [ADM-014](../../requirements/user-stories/adm/ADM-014.md)<br>FR-259, FR-261, FR-266, NFR-267 | **State Security:** Ensures that the hash mutation is centralized, obeys password rotation rules, and can be audited. |
| `Deactivate(reason: String): void` | Sets `isActive = false` (`adm.users.is_active = FALSE`) to suspend account access (soft-delete / `INACTIVE` computed state). | [ADM-014](../../requirements/user-stories/adm/ADM-014.md)<br>FR-262, FR-264 | **Audit Retention:** Prevents login without destroying the user's historical references in other tables. |
| `Activate(): void` | Sets `isActive = true` (`adm.users.is_active = TRUE`), resets `failedLoginAttempts = 0`, and clears `lockoutUntil = null`, restoring the account to the `ACTIVE` operational state. | [ADM-014](../../requirements/user-stories/adm/ADM-014.md)<br>FR-263 | **State Recovery:** Allows human resources or IT to rehabilitate access with documented justification. |

### 6.2. `Role` (`<<Aggregate Root>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `AddPermission(module: String, action: String): void` | Adds an atomic authorization rule to the role. | [ADM-013](../../requirements/user-stories/adm/ADM-013.md)<br>FR-247, FR-248 | **RBAC Management:** The role, as an aggregate root, encapsulates and protects its permission list (Value Objects). |
| `RemovePermission(module: String, action: String): void` | Removes an authorization rule from the role. | [ADM-013](../../requirements/user-stories/adm/ADM-013.md)<br>FR-248, FR-250, NFR-257 | **RBAC Management:** Allows restricting erroneously configured privileges while protecting the Root Administrator role against restrictive edits. |
| `ValidateSoD(): void` | Reviews the internal permission matrix to guarantee that no Segregation of Duties conflicts exist (e.g., creator vs. approver). | [ADM-013](../../requirements/user-stories/adm/ADM-013.md)<br>FR-249, NFR-255 | **Critical Invariant:** ISO 55001/27001 regulatory compliance to prevent internal fraud or unaudited manipulations. |
| `Deactivate(reason: String): void` | Sets `isActive = false` (`adm.roles.is_active = FALSE`) to logically deactivate a custom role while preserving historical traceability; hard-blocked when `isSystemRoot == true`. | [ADM-013](../../requirements/user-stories/adm/ADM-013.md)<br>FR-250, FR-254, NFR-257 | **Audit Retention & Lockout Guard:** Withdraws active role privileges without deleting historical references or touching immutable System Root roles. |
| `Activate(): void` | Restores `isActive = true` (`adm.roles.is_active = TRUE`) on a previously deactivated custom role. | [ADM-013](../../requirements/user-stories/adm/ADM-013.md)<br>FR-254 | **State Recovery:** Enables controlled reactivation of custom roles with full audit trail continuity. |

### 6.3. `AuditLog` (`<<Entity>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `VerifyIntegrity(): boolean` | Recalculates the SHA-256 payload digest chaining `PreviousHash` with the record's immutable state fields and JSONB envelope ([DT-ERD-DOC-001 §6.7](../entity-relationship/DT-ERD-DOC-001.md#67-admaudit_logsprevious_state-and-new_state)) and compares it against `IntegrityHash` to detect database-level tampering or row deletion. | [ADM-032](../../requirements/user-stories/adm/ADM-032.md)<br>FR-346, FR-351<br>[TR-001](../../requirements/common/TR-001.md)<br>NFR-362, NFR-363<br>[ADR-003](../../architecture/adr/ADR-003.md) | **Immutable Security:** Cryptographically validates both individual record purity and chronological hash-chain continuity during audits or exports. |

### 6.4. `AuthToken` (`<<Entity>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `Revoke(): void` | Forcibly invalidates the token before its natural expiration. | [ADM-014](../../requirements/user-stories/adm/ADM-014.md)<br>FR-262<br>[TR-006](../../requirements/common/TR-006.md)<br>NFR-394, NFR-395 | **Access Control:** Fundamental for instantly killing active sessions when an account is suspended due to security risk. |
| `MarkAsUsed(): void` | Invalidates the token by marking it as used. | [ADM-014](../../requirements/user-stories/adm/ADM-014.md)<br>FR-261<br>[TR-006](../../requirements/common/TR-006.md)<br>NFR-394 | **Single-Use Rule:** Prevents replay attacks on sensitive tokens such as password reset links or onboarding invitations. |

### 6.5. `AuditRetentionPartition` (`<<Entity>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `SealColdArchive(anchorHash: String, sealedRecordCount: long): void` | Transitions `IsColdArchived` to `true`, locks `RecordCount` and `PartitionAnchorHash` (final SHA-256 `IntegrityHash` of the closed quarterly window), and stamps `SealedAt` in UTC. | [ADM-032](../../requirements/user-stories/adm/ADM-032.md)<br>FR-350, FR-358<br>[TR-001](../../requirements/common/TR-001.md)<br>TR-001-FR-367 | **7-Year Retention Lifecycle:** Preserves unbroken cryptographic continuity (`ADR-003`) across quarterly hot-to-cold archival boundaries per ISO 55001 Clause 7.5. |
| `VerifyPartitionAnchor(recalculatedAnchorHash: String): boolean` | Compares the stored `PartitionAnchorHash` against the recalculated digest at the partition boundary and updates `IntegrityStatus` (`VERIFIED_INTACT` or `TAMPER_BREACH_DETECTED`). | [ADM-032](../../requirements/user-stories/adm/ADM-032.md)<br>FR-350, FR-351<br>[TR-003](../../requirements/common/TR-003.md) | **Tamper-Evident Continuity:** Detects unauthorized manipulation or deletion of archived segments across multi-year retention windows. |

### 6.6. `PasswordPolicy` (`<<Aggregate Root>>`)

| Method | Purpose / Business Rule | Origin (Story / FR) | Architectural Justification (DDD) |
| :--- | :--- | :--- | :--- |
| `UpdatePolicy(minLength: int, requireUppercase: bool, requireDigit: bool, requireSpecialChar: bool, maxAgeDays: int, historyNonReuseCount: int, lockoutThreshold: int, lockoutDurationMinutes: int): void` | Validates NIST SP 800-63B bounds on the singleton security configuration (`adm.password_policies`) and stamps `updatedAt` in UTC under underlying relational database optimistic concurrency. | [ADM-014](../../requirements/user-stories/adm/ADM-014.md)<br>FR-259, FR-260, FR-266, NFR-272 | **Singleton Configuration Root:** Centralizes complexity, rotation, non-reuse depth, and anti-brute-force lockout invariants rather than hardcoding thresholds across IAM services. |

---

## **Architectural Notes**

- The `EquipmentClass` and `InventoryTransaction` classes do not expose mutation methods in this model, as they act as immutable historical records (Ledger) and strict taxonomy catalogs respectively.
- The `MeshMapping`, `TelemetrySignal`, `VisualLayer`, and `SpatialMetadata` classes function as read projections, immutable telemetry reception, or frontend graphical metadata ([DT-ERD-DOC-001 §6.3–§6.5](../entity-relationship/DT-ERD-DOC-001.md#63-visspatial_metadataposition)), so they do not expose complex mutating behavior in this MVP model.
- The `WorkOrderAssignment` class does not expose mutating behavior, as it acts purely as an immutable associative entity that captures the moment and role in which a user was linked to a work order.
- The `UserPasswordHistory` (`<<Entity>>`, `adm.user_password_histories`) class is an append-only credential digest record written atomically whenever `User.UpdatePassword(newPasswordHash)` executes (`FR-266`); it exposes no post-creation mutation methods and cascades deletion strictly with its owning `User`.
