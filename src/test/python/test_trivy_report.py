"""Trivy summary: blocking decisions, redaction and input validation."""

import json
import runpy
import sys

import pytest

from conftest import SCRIPTS_DIR, load_script

trivy_report = load_script("trivy-report.py")


def write_scan(directory, name, results, schema=2):
    path = directory / name
    path.write_text(json.dumps({"SchemaVersion": schema, "Results": results}), encoding="utf-8")
    return str(path)


def run_report(runner_temp, *scans):
    report = runner_temp / "summary.txt"
    exit_code = trivy_report.main(str(report), list(scans))
    return exit_code, report.read_text(encoding="utf-8").splitlines()


def test_clean_scan_passes_and_reports_zero_findings(ci_dirs):
    _, temp = ci_dirs
    scan = write_scan(temp, "image.json", [{"Target": "app.jar"}])

    exit_code, lines = run_report(temp, scan)

    assert exit_code == 0
    assert lines == ["## image", "Findings: 0; blocking: 0"]


def test_missing_results_are_treated_as_an_empty_scan(ci_dirs):
    _, temp = ci_dirs

    exit_code, lines = run_report(temp, write_scan(temp, "source.json", None))

    assert exit_code == 0
    assert lines[-1] == "Findings: 0; blocking: 0"


def test_medium_vulnerability_is_reported_without_blocking(ci_dirs):
    _, temp = ci_dirs
    vulnerability = {"VulnerabilityID": "CVE-2026-0001", "Severity": "medium", "PkgName": "libssl", "InstalledVersion": "3.0"}

    exit_code, lines = run_report(temp, write_scan(temp, "image.json", [{"Target": "os", "Vulnerabilities": [vulnerability]}]))

    assert exit_code == 0
    assert "MEDIUM Vulnerabilities CVE-2026-0001 [os] libssl 3.0; fixed: unavailable" in lines


def test_critical_vulnerability_blocks_publication(ci_dirs):
    _, temp = ci_dirs
    vulnerability = {
        "VulnerabilityID": "CVE-2026-0002",
        "Severity": "CRITICAL",
        "PkgName": "jackson",
        "InstalledVersion": "2.0",
        "FixedVersion": "2.1",
    }

    exit_code, lines = run_report(temp, write_scan(temp, "image.json", [{"Target": "app.jar", "Vulnerabilities": [vulnerability]}]))

    assert exit_code == 1
    assert "CRITICAL Vulnerabilities CVE-2026-0002 [app.jar] jackson 2.0; fixed: 2.1" in lines
    assert lines[-1] == "Findings: 1; blocking: 1"


def test_detected_secret_blocks_and_its_value_is_never_written(ci_dirs):
    _, temp = ci_dirs
    secret = {"RuleID": "github-pat", "Severity": "LOW", "Match": "ghp_FAKEVALUE", "Code": {"Lines": ["token=ghp_FAKEVALUE"]}}

    exit_code, lines = run_report(temp, write_scan(temp, "source.json", [{"Target": "config.env", "Secrets": [secret]}]))

    assert exit_code == 1
    assert "LOW Secrets github-pat [config.env]" in lines
    assert "ghp_FAKEVALUE" not in "\n".join(lines)


def test_only_failed_misconfigurations_count_and_critical_ones_block(ci_dirs):
    _, temp = ci_dirs
    misconfigurations = [
        {"ID": "KSV001", "Severity": "MEDIUM", "Status": "PASS"},
        {"ID": "KSV014", "Severity": "HIGH", "Status": "FAIL"},
        {"ID": "KSV999", "Severity": "CRITICAL"},
    ]

    exit_code, lines = run_report(temp, write_scan(temp, "manifests.json", [{"Target": "deployment.yaml", "Misconfigurations": misconfigurations}]))

    assert exit_code == 1
    assert not any("KSV001" in line for line in lines)
    assert lines[-1] == "Findings: 2; blocking: 1"


def test_several_scans_are_combined_in_one_report(ci_dirs):
    _, temp = ci_dirs
    medium = {"VulnerabilityID": "CVE-2026-0003", "Severity": "MEDIUM"}
    source = write_scan(temp, "source.json", [{"Target": "pom.xml", "Vulnerabilities": [medium]}])
    manifests = write_scan(temp, "manifests.json", [])

    exit_code, lines = run_report(temp, source, manifests)

    assert exit_code == 0
    assert lines[0] == "## source" and "## manifests" in lines
    assert "MEDIUM Vulnerabilities CVE-2026-0003 [pom.xml] ? ?; fixed: unavailable" in lines


def test_unexpected_schema_is_rejected(ci_dirs):
    _, temp = ci_dirs

    with pytest.raises(ValueError, match="Unexpected Trivy report schema"):
        run_report(temp, write_scan(temp, "old.json", [], schema=1))


def test_invalid_json_fails_instead_of_passing_silently(ci_dirs):
    _, temp = ci_dirs
    broken = temp / "broken.json"
    broken.write_text("{not json", encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        run_report(temp, str(broken))


def test_finding_without_identifier_fails(ci_dirs):
    _, temp = ci_dirs

    with pytest.raises(KeyError):
        run_report(temp, write_scan(temp, "image.json", [{"Target": "os", "Vulnerabilities": [{"Severity": "LOW"}]}]))


def test_report_outside_the_ci_directories_is_rejected_before_writing(ci_dirs, tmp_path):
    _, temp = ci_dirs
    scan = write_scan(temp, "image.json", [])
    outside = tmp_path / "outside.txt"

    with pytest.raises(ValueError):
        trivy_report.main(str(outside), [scan])
    assert not outside.exists()


def test_scan_outside_the_ci_directories_is_rejected(ci_dirs, tmp_path):
    _, temp = ci_dirs

    with pytest.raises(ValueError):
        trivy_report.main(str(temp / "summary.txt"), [str(tmp_path / "foreign.json")])


def test_command_line_exit_code_fails_the_pipeline_step(ci_dirs, monkeypatch):
    _, temp = ci_dirs
    critical = {"VulnerabilityID": "CVE-2026-0004", "Severity": "CRITICAL"}
    scan = write_scan(temp, "image.json", [{"Target": "os", "Vulnerabilities": [critical]}])
    monkeypatch.setattr(sys, "argv", ["trivy-report.py", str(temp / "summary.txt"), scan])

    with pytest.raises(SystemExit) as exit_info:
        runpy.run_path(str(SCRIPTS_DIR / "trivy-report.py"), run_name="__main__")

    assert exit_info.value.code == 1
