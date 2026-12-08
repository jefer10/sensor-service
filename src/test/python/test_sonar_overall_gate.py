"""Overall SonarQube gate: thresholds, traceability and API usage, without network access."""

import io
import json
import runpy
import urllib.parse
import urllib.request

import pytest

from conftest import SCRIPTS_DIR, load_script

gate = load_script("sonar-overall-gate.py")

PROJECT = "jefer10_sensor-service"
SHA = "fcdbbfffd2ef22648344869e21eb095e9a96531a"
PASSING = {"coverage": "96.1", "vulnerabilities": "0", "security_rating": "1.0"}


def test_overall_project_meeting_every_threshold_passes():
    assert gate.evaluate(SHA, SHA, PASSING) == []


@pytest.mark.parametrize(("coverage", "failed"), [("79.9", True), ("80.0", False), ("80.1", False)])
def test_coverage_threshold_is_inclusive_at_80_percent(coverage, failed):
    failures = gate.evaluate(SHA, SHA, {**PASSING, "coverage": coverage})

    assert bool(failures) is failed


def test_open_vulnerabilities_fail_the_gate():
    assert gate.evaluate(SHA, SHA, {**PASSING, "vulnerabilities": "7"}) == ["7 open vulnerabilities"]


def test_security_rating_worse_than_a_fails_the_gate():
    assert gate.evaluate(SHA, SHA, {**PASSING, "security_rating": "3.0"}) == ["security rating 3.0 is worse than A"]


def test_an_analysis_of_another_commit_is_not_accepted():
    failures = gate.evaluate("0" * 40, SHA, PASSING)

    assert failures == [f"latest analysis is for revision {'0' * 40}, expected {SHA}"]


def test_missing_measures_fail_instead_of_passing_by_default():
    failures = gate.evaluate(SHA, SHA, {"coverage": "90"})

    assert failures == ["missing measures: vulnerabilities, security_rating"]


def fake_api(analyses, measures):
    def fetch(path, params, token):
        assert params.get("project", params.get("component")) == PROJECT
        if path == "/api/project_analyses/search":
            return {"analyses": analyses}
        return {"component": {"measures": [{"metric": key, "value": value} for key, value in measures.items()]}}

    return fetch


def test_main_reports_a_passing_analysis(monkeypatch, capsys):
    monkeypatch.setattr(gate, "fetch_json", fake_api([{"key": "analysis-1", "revision": SHA}], PASSING))

    assert gate.main(PROJECT, SHA, None) == 0
    output = capsys.readouterr().out
    assert "- Analysis: `analysis-1` for revision `" + SHA + "`" in output
    assert "- Result: PASSED" in output


def test_main_lists_every_failed_condition(monkeypatch, capsys):
    measures = {"coverage": "32.1", "vulnerabilities": "7", "security_rating": "3.0"}
    monkeypatch.setattr(gate, "fetch_json", fake_api([{"key": "analysis-2", "revision": SHA}], measures))

    assert gate.main(PROJECT, SHA, None) == 1
    output = capsys.readouterr().out
    assert "- Result: FAILED" in output
    assert "overall coverage 32.1% is below 80%" in output and "7 open vulnerabilities" in output


def test_project_without_analyses_fails(monkeypatch, capsys):
    monkeypatch.setattr(gate, "fetch_json", fake_api([], PASSING))

    assert gate.main(PROJECT, SHA, None) == 1
    assert "revision `unknown`" in capsys.readouterr().out


@pytest.mark.parametrize(("project", "sha"), [("bad key&x=1", SHA), (PROJECT, "main"), (PROJECT, SHA.upper())])
def test_invalid_arguments_are_rejected_before_any_request(monkeypatch, project, sha):
    monkeypatch.setattr(gate, "fetch_json", lambda *args: pytest.fail("No request expected"))

    with pytest.raises(ValueError):
        gate.main(project, sha, None)


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


@pytest.mark.parametrize(("token", "expected_header"), [(None, None), ("test-token", "Bearer test-token")])
def test_requests_go_to_the_fixed_sonarcloud_host(monkeypatch, token, expected_header):
    requests = []

    def fake_urlopen(request, timeout):
        requests.append((request, timeout))
        return FakeResponse(json.dumps({"ok": True}).encode())

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)

    assert gate.fetch_json("/api/measures/component", {"component": PROJECT, "metricKeys": "a,b"}, token) == {"ok": True}
    request, timeout = requests[0]
    url = urllib.parse.urlsplit(request.full_url)
    assert (url.scheme, url.netloc, url.path) == ("https", "sonarcloud.io", "/api/measures/component")
    assert urllib.parse.parse_qs(url.query) == {"component": [PROJECT], "metricKeys": ["a,b"]}
    assert request.get_header("Authorization") == expected_header
    assert timeout == 30


def test_command_line_exit_code_blocks_publication(monkeypatch):
    responses = {
        "/api/project_analyses/search": {"analyses": [{"key": "analysis-3", "revision": SHA}]},
        "/api/measures/component": {"component": {"measures": [{"metric": "coverage", "value": "50"}]}},
    }

    def fake_urlopen(request, timeout):
        return FakeResponse(json.dumps(responses[urllib.parse.urlsplit(request.full_url).path]).encode())

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setenv("GITHUB_SHA", SHA)
    monkeypatch.delenv("SONAR_TOKEN", raising=False)
    monkeypatch.setattr("sys.argv", ["sonar-overall-gate.py", PROJECT])

    with pytest.raises(SystemExit) as exit_info:
        runpy.run_path(str(SCRIPTS_DIR / "sonar-overall-gate.py"), run_name="__main__")

    assert exit_info.value.code == 1
