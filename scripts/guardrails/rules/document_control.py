"""
Layer 2 Pure Guardrail Rules: Lean Document Control (`GRD-23`..`GRD-26`).
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from ..models import (
    SEVERITY_BLOCKER,
    SEVERITY_WARNING,
    Finding,
)
from ..parsers import RepoIndex

_EXCLUDED_DIRS = {".git", ".agents", "archive", "reports", "scripts"}
_EXCLUDED_FILES = {"README.md", "TODO.md", "CHANGELOG.md"}
_VALID_STATUSES = {"Draft", "Approved", "Accepted", "Superseded", "Deprecated"}
_VERSION_RE = re.compile(r'^\d+\.\d+$')
_DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
_DEPRECATED_STANDARDS = ("ISO 27001:2013", "ISO 128-20")


def _is_normative_md(rel_path: str) -> bool:
    parts = Path(rel_path).parts
    if any(p in _EXCLUDED_DIRS for p in parts):
        return False
    if Path(rel_path).name in _EXCLUDED_FILES:
        return False
    return rel_path.endswith(".md")


def _parse_yaml_block(raw_text: str) -> tuple[list[str], dict[str, object]]:
    if not raw_text.startswith("---\n"):
        return [], {}
    end_idx = raw_text.find("\n---", 4)
    if end_idx == -1:
        return [], {}
    lines = raw_text[4:end_idx].splitlines()
    data: dict[str, object] = {}
    current_list_key: str | None = None
    for line in lines:
        if not line.strip() or line.strip().startswith("#"):
            continue
        if line.startswith("  - ") or line.startswith("- "):
            if current_list_key is not None and isinstance(data.get(current_list_key), list):
                val = line.split("-", 1)[1].strip().strip('"').strip("'")
                data[current_list_key].append(val)  # type: ignore[union-attr]
            continue
        if ":" in line:
            k, v = line.split(":", 1)
            key = k.strip()
            val = v.strip()
            if val == "" or val == "[]":
                data[key] = []
                current_list_key = key
            else:
                current_list_key = None
                data[key] = val.strip('"').strip("'")
    return lines, data


def evaluate_grd_23(index: RepoIndex) -> list[Finding]:
    """GRD-23: Lean Frontmatter & YAML Reference Integrity."""
    findings: list[Finding] = []
    known_stems: set[str] = set()
    for rel in index.markdown_docs:
        if _is_normative_md(rel):
            stem = Path(rel).stem
            if rel == "requirements/common/INDEX.md":
                known_stems.add("INDEX-COMMON")
            else:
                known_stems.add(stem)

    for rel, doc in sorted(index.markdown_docs.items()):
        if not _is_normative_md(rel):
            continue
        lines, fm = _parse_yaml_block(doc.raw_text)
        if not fm:
            findings.append(
                Finding(
                    rule_id="GRD-23",
                    severity=SEVERITY_BLOCKER,
                    scope="doc_control",
                    file=rel,
                    line=1,
                    message=f"Normative document '{rel}' is missing YAML frontmatter.",
                    remediation="Add lean YAML frontmatter with id, status, and updated.",
                )
            )
            continue

        expected_id = "INDEX-COMMON" if rel == "requirements/common/INDEX.md" else Path(rel).stem
        if fm.get("id") != expected_id:
            findings.append(
                Finding(
                    rule_id="GRD-23",
                    severity=SEVERITY_BLOCKER,
                    scope="doc_control",
                    file=rel,
                    line=1,
                    message=f"YAML 'id' ({fm.get('id')!r}) must match '{expected_id}'.",
                    remediation=f"Set 'id: {expected_id}' in YAML frontmatter.",
                )
            )

        status = str(fm.get("status") or "")
        if status not in _VALID_STATUSES:
            findings.append(
                Finding(
                    rule_id="GRD-23",
                    severity=SEVERITY_BLOCKER,
                    scope="doc_control",
                    file=rel,
                    line=1,
                    message=f"Invalid YAML 'status' ({status!r}); expected one of {sorted(_VALID_STATUSES)}.",
                    remediation="Set 'status' to Approved, Accepted, Draft, Superseded, or Deprecated.",
                )
            )

        updated = str(fm.get("updated") or "")
        if not _DATE_RE.match(updated):
            findings.append(
                Finding(
                    rule_id="GRD-23",
                    severity=SEVERITY_BLOCKER,
                    scope="doc_control",
                    file=rel,
                    line=1,
                    message=f"Invalid or missing YAML 'updated' date ({updated!r}); expected YYYY-MM-DD.",
                    remediation="Set 'updated: YYYY-MM-DD' in YAML frontmatter.",
                )
            )

        stem = Path(rel).stem
        if stem.startswith(("DT-", "ADR-", "SCR-")):
            ver = str(fm.get("version") or "")
            raw_ver_line = next((ln.strip() for ln in lines if ln.strip().startswith("version:")), "")
            if not _VERSION_RE.match(ver) or not re.match(r'^version:\s*"\d+\.\d+"$', raw_ver_line):
                findings.append(
                    Finding(
                        rule_id="GRD-23",
                        severity=SEVERITY_BLOCKER,
                        scope="doc_control",
                        file=rel,
                        line=1,
                        message=f"Missing, invalid, or unquoted 'version' ({raw_ver_line or ver!r}) on '{rel}'; expected quoted '\"X.Y\"'.",
                        remediation='Set version: "1.0" (double-quoted) in YAML frontmatter.',
                    )
                )

        for idx, line in enumerate(lines, start=1):
            if line.startswith(("code:", "standard:", "nombre:", "date:")):
                findings.append(
                    Finding(
                        rule_id="GRD-23",
                        severity=SEVERITY_BLOCKER,
                        scope="doc_control",
                        file=rel,
                        line=idx,
                        message=f"Legacy YAML key '{line.split(':', 1)[0]}:' is banned; use id/standards/title/updated.",
                        remediation="Normalize legacy YAML keys to id/standards/title/updated.",
                    )
                )
            if "[[" in line or "]]" in line:
                findings.append(
                    Finding(
                        rule_id="GRD-23",
                        severity=SEVERITY_BLOCKER,
                        scope="doc_control",
                        file=rel,
                        line=idx,
                        message="Obsidian wikilink '[[...]]' is banned in YAML frontmatter.",
                        remediation="Use plain canonical IDs in YAML frontmatter.",
                    )
                )

        for ref_key in ("linked_to", "applicable_trs", "user_stories", "use_cases"):
            refs = fm.get(ref_key)
            if isinstance(refs, list):
                for ref_id in refs:
                    if isinstance(ref_id, str) and ref_id not in known_stems:
                        findings.append(
                            Finding(
                                rule_id="GRD-23",
                                severity=SEVERITY_BLOCKER,
                                scope="doc_control",
                                file=rel,
                                line=1,
                                message=f"Unresolved YAML reference '{ref_id}' in '{ref_key}'.",
                                remediation="Reference an existing active normative document ID.",
                            )
                        )

    return findings


def evaluate_grd_24(index: RepoIndex) -> list[Finding]:
    """GRD-24: PR Freshness Guard (gracefully skips when origin/main is unavailable or equals HEAD)."""
    findings: list[Finding] = []
    try:
        msg_proc = subprocess.run(
            ["git", "log", "-1", "--pretty=%B"],
            cwd=str(index.root),
            capture_output=True,
            text=True,
            check=False,
        )
        if "[editorial]" in (msg_proc.stdout or "").lower():
            return findings

        diff_proc = subprocess.run(
            ["git", "diff", "--name-only", "origin/main...HEAD"],
            cwd=str(index.root),
            capture_output=True,
            text=True,
            check=False,
        )
        if diff_proc.returncode != 0 or not diff_proc.stdout.strip():
            return findings

        date_proc = subprocess.run(
            ["git", "log", "-1", "--format=%cs"],
            cwd=str(index.root),
            capture_output=True,
            text=True,
            check=False,
        )
        commit_date = (date_proc.stdout or "").strip()
        if not _DATE_RE.match(commit_date):
            return findings

        for rel in diff_proc.stdout.splitlines():
            rel = rel.strip().replace("\\", "/")
            if not _is_normative_md(rel):
                continue
            doc = index.markdown_docs.get(rel)
            if doc is None:
                continue
            _, fm = _parse_yaml_block(doc.raw_text)
            if str(fm.get("updated") or "") != commit_date:
                findings.append(
                    Finding(
                        rule_id="GRD-24",
                        severity=SEVERITY_WARNING,
                        scope="doc_control",
                        file=rel,
                        line=1,
                        message=f"Modified normative doc '{rel}' has updated={fm.get('updated')!r} != commit date {commit_date}.",
                        remediation="Update 'updated:' (and 'version:' if substantive) or tag commit [editorial].",
                    )
                )
    except OSError:
        return findings

    return findings


def evaluate_grd_25(index: RepoIndex) -> list[Finding]:
    """GRD-25: ADR & ISO 42010 Structural Guard."""
    findings: list[Finding] = []
    required_adr_sections = ("## Context", "## Decision", "## Alternatives Considered", "## Consequences")

    for rel, doc in sorted(index.markdown_docs.items()):
        if rel.startswith("architecture/adr/ADR-") and rel.endswith(".md"):
            _, fm = _parse_yaml_block(doc.raw_text)
            if "deciders" not in fm:
                findings.append(
                    Finding(
                        rule_id="GRD-25",
                        severity=SEVERITY_BLOCKER,
                        scope="doc_control",
                        file=rel,
                        line=1,
                        message=f"ADR '{rel}' is missing 'deciders:' in YAML frontmatter.",
                        remediation="Add 'deciders:' to ADR YAML frontmatter.",
                    )
                )
            for sec in required_adr_sections:
                if sec not in doc.raw_text:
                    findings.append(
                        Finding(
                            rule_id="GRD-25",
                            severity=SEVERITY_BLOCKER,
                            scope="doc_control",
                            file=rel,
                            line=1,
                            message=f"ADR '{rel}' is missing required MADR section '{sec}'.",
                            remediation=f"Add '{sec}' section to '{rel}'.",
                        )
                    )

        if rel.startswith("architecture/views/DT-ARQ-") and rel.endswith(".md"):
            for term in ("Stakeholders", "Concerns", "Viewpoint", "Correspondences"):
                if term not in doc.raw_text:
                    findings.append(
                        Finding(
                            rule_id="GRD-25",
                            severity=SEVERITY_BLOCKER,
                            scope="doc_control",
                            file=rel,
                            line=1,
                            message=f"Architecture view '{rel}' is missing ISO/IEC 42010 '{term}' metadata.",
                            remediation="Include Stakeholders, Concerns, Viewpoint, and Correspondences.",
                        )
                    )
            if "C4 Level 4" in doc.raw_text:
                findings.append(
                    Finding(
                        rule_id="GRD-25",
                        severity=SEVERITY_BLOCKER,
                        scope="doc_control",
                        file=rel,
                        line=1,
                        message=f"Architecture view '{rel}' uses non-canonical 'C4 Level 4' label.",
                        remediation="Use 'C4 Supplementary View — Deployment'.",
                    )
                )

    return findings


def evaluate_grd_26(index: RepoIndex) -> list[Finding]:
    """GRD-26: README Path Reality & Standard Edition Hygiene."""
    findings: list[Finding] = []
    readme = index.markdown_docs.get("README.md")
    if readme is not None:
        for line_no, line in enumerate(readme.raw_text.splitlines(), start=1):
            m = re.match(r"^[├└│\s─]+([a-zA-Z0-9._-]+/)\s+#", line)
            if m:
                top_dir = m.group(1).rstrip("/")
                if top_dir in ("compliance", "reports") and not (index.root / top_dir).exists():
                    findings.append(
                        Finding(
                            rule_id="GRD-26",
                            severity=SEVERITY_BLOCKER,
                            scope="doc_control",
                            file="README.md",
                            line=line_no,
                            message=f"README.md references non-existent directory '{top_dir}/'.",
                            remediation="Remove phantom directory from README.md tree.",
                        )
                    )
            for phantom in ("compliance/", "reports/"):
                if f"]({phantom}" in line and not (index.root / phantom.rstrip("/")).exists():
                    findings.append(
                        Finding(
                            rule_id="GRD-26",
                            severity=SEVERITY_BLOCKER,
                            scope="doc_control",
                            file="README.md",
                            line=line_no,
                            message=f"README.md links to non-existent directory '{phantom}'.",
                            remediation=f"Replace ']({phantom})' link with an existing normative document.",
                        )
                    )

    for rel, doc in sorted(index.markdown_docs.items()):
        if not _is_normative_md(rel):
            continue
        lines, fm = _parse_yaml_block(doc.raw_text)
        standards = fm.get("standards")
        if isinstance(standards, list):
            for std in standards:
                for dep in _DEPRECATED_STANDARDS:
                    if dep in str(std):
                        findings.append(
                            Finding(
                                rule_id="GRD-26",
                                severity=SEVERITY_BLOCKER,
                                scope="doc_control",
                                file=rel,
                                line=1,
                                message=f"Deprecated standard '{dep}' in YAML 'standards:' of '{rel}'.",
                                remediation="Upgrade standard citation to current edition.",
                            )
                        )
        if "https://app.notion.com/" in doc.raw_text:
            findings.append(
                Finding(
                    rule_id="GRD-26",
                    severity=SEVERITY_BLOCKER,
                    scope="doc_control",
                    file=rel,
                    line=1,
                    message=f"Raw Notion URL 'https://app.notion.com/' found in active doc '{rel}'.",
                    remediation="Replace raw Notion URLs with local repository links.",
                )
            )

    return findings
