# DTEAM: Product Engineering Roadmap & Task Pointer

> **Single Source of Truth (SSoT) Transition:** Engineering specifications (`Phases 1–3`) in `adso-dteam-docs/` are complete and verified (`GO FOR PHASE 4`). Live Phase 4 implementation tasks are tracked in **GitHub Issues & GitHub Projects** inside `adso-dteam-code`.

* **Archived Engineering Checklist (Phases 1–3 & Pre-Board Queue):** [`archive/TODO.md`](archive/TODO.md)
* **Architecture & Tech Stack SSOT:** [`architecture/DT-ARQ-TECH-001.md`](architecture/DT-ARQ-TECH-001.md)
* **Post-MVP Limitations & Evolution Register (`§4.5`):** [`architecture/DT-ARQ-LIM-DOC-001.md`](architecture/DT-ARQ-LIM-DOC-001.md)

## Deferred Slice Group A+ Documentation & Codegen Items
- [ ] Targeted XML docs on `Dteam.Mobile` safety/offline core (`LotoWatchdog*`, `ISqlCipherConnectionFactory`, `SyncOutbox*`) when working on mobile slices.
- [ ] Incremental per-slice enrichment of `DT-UI-CTR-001.md` (DTO/`[Parameter]` XML descriptions) and `DT-ARQ-CMP-DOC-001.md §5–§6` (SignalR field descriptions + REST OpenAPI summaries).
- [ ] Optional `SafetyConstants.g.cs` codegen (`DT-DM-DOC-001.md §5.2` `Canonical Constant Name`) when implementing the first LOTO/SIMOPS slice.
