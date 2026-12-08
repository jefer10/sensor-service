"""Image smoke test checks, exercised against a local fake of the service over real HTTP."""

import json
import runpy
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from conftest import SCRIPTS_DIR, load_script

checker = load_script("check-running-service.py")

COMMIT = "9bf8082d269aea5bc66ae1792b8d4b109d2b3658"


class FakeService:
    """Mutable behaviour of the fake: each test breaks one part of the contract."""

    def __init__(self):
        self.commit = COMMIT
        self.version = "0.1.0"
        self.readiness = "UP"
        self.alert_threshold = 40.0
        self.history_status = 200
        self.openapi_status = 200
        self.measurements = {}


def make_handler(service):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, status, body=None):
            payload = json.dumps(body).encode() if body is not None else b""
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            if self.path == "/actuator/health/readiness":
                self.reply(200 if service.readiness == "UP" else 503, {"status": service.readiness})
            elif self.path == "/api/version":
                self.reply(200, {"application": "sensor-service", "version": service.version, "commit": service.commit})
            elif self.path == "/v3/api-docs":
                self.reply(service.openapi_status, {"openapi": "3.1.0"})
            elif self.path.endswith("/measurements"):
                self.reply(service.history_status, service.measurements.get(self.path, []))
            else:
                self.reply(404)

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            measurement = {"temperature": body["temperature"], "alert": body["temperature"] > service.alert_threshold}
            service.measurements.setdefault(self.path, []).append(measurement)
            self.reply(201, measurement)

    return Handler


@pytest.fixture
def fake():
    service = FakeService()
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(service))
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    service.url = f"http://127.0.0.1:{server.server_address[1]}"
    service.port = server.server_address[1]
    yield service
    server.shutdown()
    server.server_close()


def test_a_service_meeting_the_contract_passes(fake):
    lines = checker.check_service(fake.url, COMMIT, "0.1.0")

    assert lines[0] == f"- /api/version: version `0.1.0`, commit `{COMMIT}`"
    assert len(lines) == 4


def test_an_image_reporting_another_commit_fails(fake):
    fake.commit = "local"

    with pytest.raises(checker.CheckFailed, match="commit 'local'"):
        checker.check_service(fake.url, COMMIT, "0.1.0")


def test_an_unexpected_application_version_fails(fake):
    fake.version = "0.0.1"

    with pytest.raises(checker.CheckFailed, match="version '0.0.1'"):
        checker.check_service(fake.url, COMMIT, "0.1.0")


@pytest.mark.parametrize(("threshold", "message"), [(39.9, "alert for 40.0 was True"), (40.1, "alert for 40.1 was False")])
def test_a_wrong_alert_boundary_fails(fake, threshold, message):
    fake.alert_threshold = threshold

    with pytest.raises(checker.CheckFailed, match=message):
        checker.check_service(fake.url, COMMIT, "0.1.0")


def test_a_failing_history_endpoint_fails(fake):
    fake.history_status = 500

    with pytest.raises(checker.CheckFailed, match="history returned HTTP 500"):
        checker.check_service(fake.url, COMMIT, "0.1.0")


def test_a_missing_openapi_document_fails(fake):
    fake.openapi_status = 404

    with pytest.raises(checker.CheckFailed, match="api-docs returned HTTP 404"):
        checker.check_service(fake.url, COMMIT, "0.1.0")


def test_readiness_up_returns_immediately(fake):
    checker.wait_until_ready(fake.url, timeout=5, sleep=pytest.fail)


def test_readiness_waits_for_the_service_to_become_up(fake):
    fake.readiness = "DOWN"
    waits = []

    def sleep(seconds):
        waits.append(seconds)
        fake.readiness = "UP"

    checker.wait_until_ready(fake.url, timeout=60, interval=3, sleep=sleep)

    assert waits == [3]


def test_readiness_never_up_times_out(fake):
    fake.readiness = "DOWN"
    ticks = iter([0, 5, 11])

    with pytest.raises(checker.CheckFailed, match="readiness not UP after 10 s"):
        checker.wait_until_ready(fake.url, timeout=10, clock=lambda: next(ticks), sleep=lambda _: None)


def test_connection_refused_while_starting_is_retried_until_timeout():
    ticks = iter([0, 1, 2])

    with pytest.raises(checker.CheckFailed):
        checker.wait_until_ready("http://127.0.0.1:1", timeout=1, clock=lambda: next(ticks), sleep=lambda _: None)


def test_main_prints_a_summary_and_succeeds(fake, capsys):
    exit_code = checker.main(["--http-port", str(fake.port), "--management-port", str(fake.port), "--expected-commit", COMMIT])

    assert exit_code == 0
    assert "- Result: PASSED" in capsys.readouterr().out


def test_main_reports_a_broken_contract_as_a_failure(fake, capsys):
    fake.commit = "0" * 40

    exit_code = checker.main(["--http-port", str(fake.port), "--management-port", str(fake.port), "--expected-commit", COMMIT, "--timeout", "1"])

    assert exit_code == 1
    assert "Smoke test FAILED" in capsys.readouterr().out


@pytest.mark.parametrize(
    "arguments",
    [
        ["--http-port", "80", "--management-port", "18081", "--expected-commit", COMMIT],
        ["--http-port", "18080", "--management-port", "70000", "--expected-commit", COMMIT],
        ["--http-port", "18080", "--management-port", "18081", "--expected-commit", "main"],
        ["--http-port", "not-a-port", "--management-port", "18081", "--expected-commit", COMMIT],
    ],
)
def test_invalid_arguments_are_rejected(arguments):
    with pytest.raises(SystemExit) as exit_info:
        checker.main(arguments)

    assert exit_info.value.code == 2


def test_command_line_exit_code_fails_the_pipeline_step(fake, monkeypatch):
    fake.commit = "local"
    argv = ["check-running-service.py", "--http-port", str(fake.port), "--management-port", str(fake.port), "--expected-commit", COMMIT]
    monkeypatch.setattr("sys.argv", argv)

    with pytest.raises(SystemExit) as exit_info:
        runpy.run_path(str(SCRIPTS_DIR / "check-running-service.py"), run_name="__main__")

    assert exit_info.value.code == 1


def test_service_urls_always_target_the_loopback_interface():
    assert checker.loopback_url(18080) == "http://127.0.0.1:18080"
