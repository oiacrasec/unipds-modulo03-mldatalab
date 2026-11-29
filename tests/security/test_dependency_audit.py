"""Falha se alguma dependência tiver vulnerabilidade conhecida (OWASP A03).

As bases consultadas são as mesmas que publicam os identificadores do CVE.org: o pip-audit usa
os advisories do PyPI/OSV (com aliases CVE) e o npm audit usa o GitHub Advisory Database (GHSA,
que referencia o CVE). Requer acesso à internet.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
TIMEOUT_SECONDS = 300


def test_python_dependencies_have_no_known_vulnerabilities() -> None:
    # Audita o ambiente do próprio interpretador (a .venv do workspace).
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pip_audit",
            "--skip-editable",
            "--format",
            "json",
            "--progress-spinner",
            "off",
        ],
        cwd=REPOSITORY_ROOT,
        capture_output=True,
        text=True,
        timeout=TIMEOUT_SECONDS,
        check=False,
    )
    report = json.loads(result.stdout)

    findings = [
        f"{dependency['name']} {dependency['version']}: {vulnerability['id']} "
        f"({', '.join(vulnerability.get('aliases', [])) or 'sem alias'}) "
        f"→ corrigido em {', '.join(vulnerability.get('fix_versions', [])) or 'sem correção'}"
        for dependency in report["dependencies"]
        for vulnerability in dependency.get("vulns", [])
    ]
    assert not findings, "Vulnerabilidades conhecidas:\n" + "\n".join(findings)


def test_frontend_dependencies_have_no_known_vulnerabilities() -> None:
    npm = shutil.which("npm")
    if npm is None:
        pytest.skip("npm não encontrado no PATH")

    result = subprocess.run(
        [npm, "audit", "--json"],
        cwd=REPOSITORY_ROOT / "apps" / "frontend",
        capture_output=True,
        text=True,
        timeout=TIMEOUT_SECONDS,
        check=False,
    )
    report = json.loads(result.stdout)

    findings = sorted(
        {
            f"[{advisory['severity']}] {advisory['name']} {advisory['range']}: "
            f"{advisory['title']} ({advisory['url']})"
            for package in report.get("vulnerabilities", {}).values()
            for advisory in package["via"]
            if isinstance(advisory, dict)  # strings apenas apontam para outro pacote vulnerável
        }
    )
    assert not findings, "Vulnerabilidades conhecidas:\n" + "\n".join(findings)
