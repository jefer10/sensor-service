"""Trivy summary: blocking decisions, redaction and allow-listed file names."""

import json
import runpy
import sys

import pytest

from conftest import SCRIPTS_DIR, load_script

trivy_report = load_script("trivy-report.py")


@pytest.fixture
def runner_temp(tmp_path, monkeypatch):
    """The workflow runs the script from RUNNER_TEMP, where Trivy writes its JSON."""
    monkeypatch.chdir(tmp_path)
    return tmp_path


def write_scan(directory, name, results, schema=2):
    (directory / name).write_text(json.dumps({"SchemaVersion": schema, "Results": results}), encoding="utf-8")
    return name


def run_report(directory, *scans, report="trivy-source.txt"):
    exit_code = trivy_report.main(report, list(scans))
    return exit_code, (directory / report).read_text(encoding="utf-8").splitlines()


def test_clean_scan_passes_and_reports_zero_findings(runner_temp):
    scan = write_scan(runner_temp, "image.json", [{"Target": "app.jar"}])

    exit_code, lines = run_report(runner_temp, scan, report="trivy-image.txt")

    assert exit_code == 0
    assert lines == ["## image", "Findings: 0; blocking: 0"]


def test_missing_results_are_treated_as_an_empty_scan(runner_temp):
    exit_code, lines = run_report(runner_temp, write_scan(runner_temp, "source.json", None))

    assert exit_code == 0
    assert lines[-1] == "Findings: 0; blocking: 0"


def test_medium_vulnerability_is_reported_without_blocking(runner_temp):
    vulnerability = {"VulnerabilityID": "CVE-2026-0001", "Severity": "medium", "PkgName": "libssl", "InstalledVersion": "3.0"}

    exit_code, lines = run_report(runner_temp, write_scan(runner_temp, "image.json", [{"Target": "os", "Vulnerabilities": [vulnerability]}]))

    assert exit_code == 0
    assert "MEDIUM Vulnerabilities CVE-2026-0001 [os] libssl 3.0; fixed: unavailable" in lines


def test_critical_vulnerability_blocks_publication(runner_temp):
    vulnerability = {
        "VulnerabilityID": "CVE-2026-0002",
        "Severity": "CRITICAL",
        "PkgName": "jackson",
        "InstalledVersion": "2.0",
        "FixedVersion": "2.1",
    }

    exit_code, lines = run_report(runner_temp, write_scan(runner_temp, "image.json", [{"Target": "app.jar", "Vulnerabilities": [vulnerability]}]))

    assert exit_code == 1
    assert "CRITICAL Vulnerabilities CVE-2026-0002 [app.jar] jackson 2.0; fixed: 2.1" in lines
    assert lines[-1] == "Findings: 1; blocking: 1"


def test_detected_secret_blocks_and_its_value_is_never_written(runner_temp):
    secret = {"RuleID": "github-pat", "Severity": "LOW", "Match": "ghp_FAKEVALUE", "Code": {"Lines": ["token=ghp_FAKEVALUE"]}}

    exit_code, lines = run_report(runner_temp, write_scan(runner_temp, "source.json", [{"Target": "config.env", "Secrets": [secret]}]))

    assert exit_code == 1
    assert "LOW Secrets github-pat [config.env]" in lines
    assert "ghp_FAKEVALUE" not in "\n".join(lines)


def test_only_failed_misconfigurations_count_and_critical_ones_block(runner_temp):
    misconfigurations = [
        {"ID": "KSV001", "Severity": "MEDIUM", "Status": "PASS"},
        {"ID": "KSV014", "Severity": "HIGH", "Status": "FAIL"},
        {"ID": "KSV999", "Severity": "CRITICAL"},
    ]

    exit_code, lines = run_report(runner_temp, write_scan(runner_temp, "manifests.json", [{"Target": "deployment.yaml", "Misconfigurations": misconfigurations}]))

    assert exit_code == 1
    assert not any("KSV001" in line for line in lines)
    assert lines[-1] == "Findings: 2; blocking: 1"


def test_several_scans_are_combined_in_one_report(runner_temp):
    medium = {"VulnerabilityID": "CVE-2026-0003", "Severity": "MEDIUM"}
    source = write_scan(runner_temp, "source.json", [{"Target": "pom.xml", "Vulnerabilities": [medium]}])
    manifests = write_scan(runner_temp, "manifests.json", [])

    exit_code, lines = run_report(runner_temp, source, manifests)

    assert exit_code == 0
    assert lines[0] == "## source" and "## manifests" in lines
    assert "MEDIUM Vulnerabilities CVE-2026-0003 [pom.xml] ? ?; fixed: unavailable" in lines


def test_unexpected_schema_is_rejected(runner_temp):
    with pytest.raises(ValueError, match="Unexpected Trivy report schema"):
        run_report(runner_temp, write_scan(runner_temp, "image.json", [], schema=1))


def test_invalid_json_fails_instead_of_passing_silently(runner_temp):
    (runner_temp / "image.json").write_text("{not json", encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        run_report(runner_temp, "image.json")


def test_finding_without_identifier_fails(runner_temp):
    with pytest.raises(KeyError):
        run_report(runner_temp, write_scan(runner_temp, "image.json", [{"Target": "os", "Vulnerabilities": [{"Severity": "LOW"}]}]))


@pytest.mark.parametrize("name", ["../trivy-source.txt", "/tmp/trivy-source.txt", "sub/trivy-source.txt", "summary.txt", ""])
def test_report_name_outside_the_allow_list_is_rejected_before_writing(runner_temp, name):
    write_scan(runner_temp, "image.json", [])

    with pytest.raises(ValueError, match="Unexpected file name"):
        trivy_report.main(name, ["image.json"])
    assert sorted(path.name for path in runner_temp.iterdir()) == ["image.json"]


@pytest.mark.parametrize("name", ["../image.json", "/etc/passwd", "foreign.json", "IMAGE.JSON"])
def test_scan_name_outside_the_allow_list_is_rejected(runner_temp, name):
    with pytest.raises(ValueError, match="Unexpected file name"):
        trivy_report.main("trivy-image.txt", [name])


def test_command_line_exit_code_fails_the_pipeline_step(runner_temp, monkeypatch):
    critical = {"VulnerabilityID": "CVE-2026-0004", "Severity": "CRITICAL"}
    scan = write_scan(runner_temp, "image.json", [{"Target": "os", "Vulnerabilities": [critical]}])
    monkeypatch.setattr(sys, "argv", ["trivy-report.py", "trivy-image.txt", scan])

    with pytest.raises(SystemExit) as exit_info:
        runpy.run_path(str(SCRIPTS_DIR / "trivy-report.py"), run_name="__main__")

    assert exit_info.value.code == 1
