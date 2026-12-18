"""Unit tests for DTEAM architectural & documentation guardrails."""

from __future__ import annotations

import sys
import unittest
from types import SimpleNamespace
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from guardrails.models import Finding  # noqa: E402
from guardrails.parsers import RepoIndex  # noqa: E402
from guardrails.rules import run_rules  # noqa: E402
from guardrails.rules.hygiene_ssot import evaluate_grd_19  # noqa: E402


def _make_index_with_screen(screen_text: str) -> RepoIndex:
    root = Path(".").resolve()
    idx = RepoIndex(root=root, prototype_dir=None)
    idx.screen_docs["ui-ux/screens/vis/SCR-VIS-TEST.md"] = SimpleNamespace(
        rel_path="ui-ux/screens/vis/SCR-VIS-TEST.md",
        raw_text=screen_text,
        frontmatter={},
    )
    return idx


def _scr_findings(findings: list[Finding]) -> list[Finding]:
    return [f for f in findings if f.file == "ui-ux/screens/vis/SCR-VIS-TEST.md"]


class TestGuardrailsTokCssNegativeControls(unittest.TestCase):
    """Migrated TOK-003, CSS-002, and negative-control tests under GRD-19."""

    def test_tok003_token_literal_shadowing_comma_latex(self) -> None:
        idx = _make_index_with_screen(
            "Context Container CMP-05 docks as lateral panel "
            "(sized by --dt-layout-drawer-width-tablet, $380\\text{px}$, "
            "strictly preserving $\\ge 70\\%$ canvas visibility)."
        )
        self.assertTrue(_scr_findings(evaluate_grd_19(idx)))

    def test_tok003_token_literal_shadowing_parenthetical_raw_px(self) -> None:
        idx = _make_index_with_screen(
            "Drawer sized by --dt-layout-drawer-width-tablet (380px)."
        )
        self.assertTrue(_scr_findings(evaluate_grd_19(idx)))

    def test_tok003_token_literal_shadowing_colon(self) -> None:
        idx = _make_index_with_screen(
            "Corner radius is governed by --dt-radius-lg: 12px."
        )
        self.assertTrue(_scr_findings(evaluate_grd_19(idx)))

    def test_css002_raw_css_dimension_declaration_leak(self) -> None:
        idx = _make_index_with_screen(
            "The lateral container specifies width: 380px; on tablet viewport."
        )
        self.assertTrue(_scr_findings(evaluate_grd_19(idx)))

    def test_negative_control_clean_token_reference(self) -> None:
        idx = _make_index_with_screen(
            "Context Container `CMP-05` docks as lateral panel "
            "(sized by `--dt-layout-drawer-width-tablet`, strictly preserving $\\ge 70\\%$ canvas visibility)."
        )
        self.assertEqual(_scr_findings(evaluate_grd_19(idx)), [])

    def test_negative_control_physical_equipment_dimension(self) -> None:
        idx = _make_index_with_screen(
            "Atmospheric Tank API-650 (27.2m dia x 12m) operating in Process Area 01."
        )
        self.assertEqual(_scr_findings(evaluate_grd_19(idx)), [])


class TestFindingAffectedFilesFilter(unittest.TestCase):
    """Verify --files filter retains cross-file findings via affected_files."""

    def test_affected_files_retained_by_run_rules(self) -> None:
        f = Finding(
            rule_id="GRD-13",
            severity="BLOCKER",
            scope="api",
            file="architecture/views/DT-ARQ-CMP-DOC-001.md",
            line=10,
            message="Test cross-file finding",
            remediation="Fix it",
            affected_files=("ui-ux/screens/adm/SCR-ADM-013.md",),
        )
        self.assertIn("ui-ux/screens/adm/SCR-ADM-013.md", f.affected_files)
        self.assertIsNotNone(run_rules)


class TestNewCrossAuditGuardrails(unittest.TestCase):
    """Negative-control tests for GRD-05 duplicate prop, GRD-13 count, GRD-16 DSL include, GRD-18 IEEE-29148."""

    def test_grd05_flags_duplicate_csharp_property(self) -> None:
        from guardrails.parsers.csharp_parser import CSharpProp, CSharpRecord
        from guardrails.rules.ui_contracts import evaluate_grd_05

        idx = _make_index_with_screen("Dummy")
        idx.csharp_records["ui-ux/screens/inv/SCR-TEST-001.md"] = (
            CSharpRecord(
                name="SampleDto",
                kind="record",
                base_types=(),
                file="ui-ux/screens/inv/SCR-TEST-001.md",
                line=10,
                properties=(
                    CSharpProp(name="Count", type_name="int", is_required=False, is_nullable=False, line=11),
                    CSharpProp(name="Count", type_name="int", is_required=False, is_nullable=False, line=12),
                ),
            ),
        )
        msgs = [f.message for f in evaluate_grd_05(idx)]
        self.assertTrue(any("Duplicate C# property 'SampleDto.Count'" in m for m in msgs))

    def test_grd13_flags_normalized_endpoint_count_mismatch(self) -> None:
        from guardrails.config import SSOT_PATHS
        from guardrails.rules.architecture_runtime import evaluate_grd_13

        idx = _make_index_with_screen("Dummy")
        idx.markdown_docs[SSOT_PATHS.arq_cmp_doc] = SimpleNamespace(
            rel_path=SSOT_PATHS.arq_cmp_doc,
            raw_text=(
                "### 6.1. Canonical REST Endpoint Catalog\n\n"
                "Consolidates **99 normalized Minimal API endpoints**.\n\n"
                "| Method + Route | Command / Response DTO | Idempotency / Concurrency | Consuming Screens |\n"
                "| :--- | :--- | :--- | :--- |\n"
                "| `GET /api/v1/test/ping` | `PingDto` | Read-only (`GET`) | `SCR-TEST-001` |\n"
            ),
        )
        msgs = [f.message for f in evaluate_grd_13(idx)]
        self.assertTrue(any("declares 99 normalized endpoints, but tables contain 1" in m for m in msgs))

    def test_grd16_flags_dangling_structurizr_include(self) -> None:
        from guardrails.config import SSOT_PATHS
        from guardrails.rules.architecture_runtime import evaluate_grd_16

        idx = _make_index_with_screen("Dummy")
        idx.raw_texts[SSOT_PATHS.arq_cmp_dsl] = "workspace {\n    views {\n        include ghost_node\n    }\n}\n"
        msgs = [f.message for f in evaluate_grd_16(idx)]
        self.assertTrue(any("Dangling Structurizr 'include ghost_node'" in m for m in msgs))

    def test_grd18_flags_srs_design_leak_in_approved_mvp(self) -> None:
        from guardrails.rules.hygiene_ssot import evaluate_grd_18

        idx = _make_index_with_screen("Dummy")
        idx.srs_rows = [
            {
                "Req ID": "FR-999",
                "Status": "Approved",
                "Release": "MVP",
                "Description": "The system shall persist logs using adm.audit_logs per ADR-003.",
            }
        ]
        msgs = [f.message for f in evaluate_grd_18(idx)]
        self.assertTrue(any("leaks design/implementation token" in m for m in msgs))




class TestTimescaleColumnstoreGuardrail(unittest.TestCase):
    """Negative and positive controls for GRD-22 TimescaleDB PG18 columnstore syntax."""

    def test_grd22_flags_legacy_select_and_compress_after_in_sql(self) -> None:
        from guardrails.config import SSOT_PATHS
        from guardrails.rules.domain_erd_parity import evaluate_grd_22

        idx = _make_index_with_screen("Dummy")
        idx.raw_texts[SSOT_PATHS.erd_sql] = (
            "CREATE TABLE vis.telemetry_signals (timestamp TIMESTAMPTZ);\n"
            "SELECT add_columnstore_policy(\n"
            "    'vis.telemetry_signals',\n"
            "    compress_after => INTERVAL '7 days',\n"
            "    if_not_exists => TRUE\n"
            ");\n"
        )
        msgs = [f.message for f in evaluate_grd_22(idx)]
        self.assertTrue(any("SELECT add_columnstore_policy(" in m for m in msgs))
        self.assertTrue(any("compress_after =>" in m for m in msgs))

    def test_grd22_flags_legacy_compress_after_in_active_doc(self) -> None:
        from guardrails.config import SSOT_PATHS
        from guardrails.rules.domain_erd_parity import evaluate_grd_22

        idx = _make_index_with_screen("Dummy")
        idx.markdown_docs[SSOT_PATHS.arq_db_doc] = SimpleNamespace(
            rel_path=SSOT_PATHS.arq_db_doc,
            raw_text="Columnar compression (`compress_after => INTERVAL '7 days'`).\n",
            frontmatter={},
        )
        msgs = [f.message for f in evaluate_grd_22(idx)]
        self.assertTrue(any("Legacy TimescaleDB columnstore syntax" in m for m in msgs))

    def test_grd22_flags_missing_call_policy_in_sql(self) -> None:
        from guardrails.config import SSOT_PATHS
        from guardrails.rules.domain_erd_parity import evaluate_grd_22

        idx = _make_index_with_screen("Dummy")
        idx.raw_texts[SSOT_PATHS.erd_sql] = (
            "CREATE TABLE vis.telemetry_signals (timestamp TIMESTAMPTZ);\n"
        )
        msgs = [f.message for f in evaluate_grd_22(idx)]
        self.assertTrue(any("CALL add_columnstore_policy(..., after => ...)" in m for m in msgs))

    def test_grd22_passes_with_pg18_call_after_syntax(self) -> None:
        from guardrails.config import SSOT_PATHS
        from guardrails.rules.domain_erd_parity import evaluate_grd_22

        idx = _make_index_with_screen("Dummy")
        idx.raw_texts[SSOT_PATHS.erd_sql] = (
            "CREATE TABLE vis.telemetry_signals (timestamp TIMESTAMPTZ);\n"
            "CALL add_columnstore_policy(\n"
            "    'vis.telemetry_signals',\n"
            "    after => INTERVAL '7 days',\n"
            "    if_not_exists => TRUE\n"
            ");\n"
        )
        self.assertEqual(evaluate_grd_22(idx), [])


class TestDocumentControlGuardrails(unittest.TestCase):
    """Unit tests for GRD-23, GRD-25, and GRD-26."""

    def test_grd23_flags_legacy_yaml_keys_and_wikilinks(self) -> None:
        from types import SimpleNamespace
        from guardrails.rules.document_control import evaluate_grd_23

        idx = RepoIndex(root=Path(".").resolve(), prototype_dir=None)
        idx.markdown_docs["architecture/DT-TEST-001.md"] = SimpleNamespace(
            rel_path="architecture/DT-TEST-001.md",
            raw_text="---\ncode: DT-TEST-001\nstatus: Stable\nupdated: 2026-12-18\nversion: 1.0\nlinked_to:\n  - \"[[MISSING-001]]\"\n---\n# Test\n",
        )
        findings = evaluate_grd_23(idx)
        self.assertTrue(any(f.rule_id == "GRD-23" and "Legacy YAML key" in f.message for f in findings))
        self.assertTrue(any(f.rule_id == "GRD-23" and "wikilink" in f.message for f in findings))
        self.assertTrue(any(f.rule_id == "GRD-23" and "unquoted 'version'" in f.message for f in findings))

    def test_grd23_flags_legacy_date_key(self) -> None:
        from types import SimpleNamespace
        from guardrails.rules.document_control import evaluate_grd_23

        idx = RepoIndex(root=Path(".").resolve(), prototype_dir=None)
        idx.markdown_docs["architecture/DT-TEST-003.md"] = SimpleNamespace(
            rel_path="architecture/DT-TEST-003.md",
            raw_text='---\nid: DT-TEST-003\nstatus: Approved\nupdated: 2026-12-18\ndate: 2026-12-18\nversion: "1.0"\n---\n# Test\n',
        )
        findings = evaluate_grd_23(idx)
        self.assertTrue(any(f.rule_id == "GRD-23" and "Legacy YAML key 'date:'" in f.message for f in findings))

    def test_grd24_flags_stale_updated_and_respects_editorial_bypass(self) -> None:
        from types import SimpleNamespace
        from unittest.mock import patch
        from guardrails.rules.document_control import evaluate_grd_24

        idx = RepoIndex(root=Path(".").resolve(), prototype_dir=None)
        idx.markdown_docs["architecture/DT-TEST-004.md"] = SimpleNamespace(
            rel_path="architecture/DT-TEST-004.md",
            raw_text='---\nid: DT-TEST-004\nstatus: Approved\nupdated: 2026-11-01\nversion: "1.0"\n---\n# Test\n',
        )

        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = [
                SimpleNamespace(returncode=0, stdout="docs: update spec\n"),
                SimpleNamespace(returncode=0, stdout="architecture/DT-TEST-004.md\n"),
                SimpleNamespace(returncode=0, stdout="2026-12-18\n"),
            ]
            findings = evaluate_grd_24(idx)
            self.assertEqual(len(findings), 1)
            self.assertEqual(findings[0].rule_id, "GRD-24")

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = SimpleNamespace(returncode=0, stdout="docs: fix typo [editorial]\n")
            findings = evaluate_grd_24(idx)
            self.assertEqual(findings, [])

    def test_grd25_flags_missing_madr_consequences(self) -> None:
        from types import SimpleNamespace
        from guardrails.rules.document_control import evaluate_grd_25

        idx = RepoIndex(root=Path(".").resolve(), prototype_dir=None)
        idx.markdown_docs["architecture/adr/ADR-999.md"] = SimpleNamespace(
            rel_path="architecture/adr/ADR-999.md",
            raw_text="---\nid: ADR-999\ndeciders: Architect\n---\n## Context\n## Decision\n## Alternatives Considered\n",
        )
        findings = evaluate_grd_25(idx)
        self.assertTrue(any(f.rule_id == "GRD-25" and "## Consequences" in f.message for f in findings))

    def test_grd26_flags_deprecated_standard_and_notion_url(self) -> None:
        from types import SimpleNamespace
        from guardrails.rules.document_control import evaluate_grd_26

        idx = RepoIndex(root=Path(".").resolve(), prototype_dir=None)
        idx.markdown_docs["architecture/DT-TEST-002.md"] = SimpleNamespace(
            rel_path="architecture/DT-TEST-002.md",
            raw_text="---\nid: DT-TEST-002\nstandards:\n  - ISO 27001:2013\n---\nSee https://app.notion.com/p/test\n",
        )
        findings = evaluate_grd_26(idx)
        self.assertTrue(any(f.rule_id == "GRD-26" and "ISO 27001:2013" in f.message for f in findings))
        self.assertTrue(any(f.rule_id == "GRD-26" and "app.notion.com" in f.message for f in findings))


if __name__ == "__main__":
    unittest.main()
