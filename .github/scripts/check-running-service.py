"""Check the HTTP contract of a running sensor-service container (image smoke test).

smoke-test-image.sh starts the image against an ephemeral PostgreSQL and calls this
script, which waits for readiness on the management port and then verifies the
version endpoint, the temperature alert boundary and the OpenAPI document. The
addresses are constants: smoke-test-image.sh publishes the container ports on
loopback 18080 and 18081, and no command-line value ever reaches a URL.
"""

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
import uuid

# Plain HTTP on loopback is intended: the traffic never leaves the runner. The literal
# addresses keep the loopback exemption of python:S5332 visible, and fixed constants keep
# command-line input away from the requests (pythonsecurity:S8703).
HTTP_URL = "http://127.0.0.1:18080"
MANAGEMENT_URL = "http://127.0.0.1:18081"


class CheckFailed(Exception):
    """The running service does not meet the expected contract."""


def call(method: str, url: str, body: dict | None = None, timeout: float = 5) -> tuple[int, object]:
    """Send a JSON request and return the status code and the decoded body."""
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # Loopback host only.
            payload = response.read()
            return response.status, json.loads(payload) if payload else None
    except urllib.error.HTTPError as error:
        return error.code, None


def wait_until_ready(management_url: str, timeout: float, interval: float = 2, clock=time.monotonic, sleep=time.sleep) -> None:
    """Poll the readiness probe until it reports UP or the timeout expires."""
    deadline = clock() + timeout
    while True:
        try:
            status, body = call("GET", f"{management_url}/actuator/health/readiness")
            if status == 200 and isinstance(body, dict) and body.get("status") == "UP":
                return
        except OSError:  # Connection refused or reset while the JVM starts.
            pass
        if clock() >= deadline:
            raise CheckFailed(f"readiness not UP after {timeout:.0f} s")
        sleep(interval)


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise CheckFailed(message)


def check_service(http_url: str, expected_commit: str, expected_version: str) -> list[str]:
    """Verify the public contract and return a summary line per check."""
    status, version = call("GET", f"{http_url}/api/version")
    expect(status == 200 and isinstance(version, dict), f"/api/version returned HTTP {status}")
    expect(version.get("commit") == expected_commit, f"/api/version commit {version.get('commit')!r}, expected {expected_commit!r}")
    expect(version.get("version") == expected_version, f"/api/version version {version.get('version')!r}, expected {expected_version!r}")

    sensor = f"smoke-{uuid.uuid4().hex[:12]}"
    measurements = f"{http_url}/api/v1/sensors/{sensor}/measurements"
    for temperature, alert in ((40.0, False), (40.1, True)):
        status, created = call("POST", measurements, {"temperature": temperature, "humidity": 50})
        expect(status == 201 and isinstance(created, dict), f"POST {temperature} returned HTTP {status}")
        expect(created.get("alert") is alert, f"alert for {temperature} was {created.get('alert')!r}, expected {alert}")

    status, history = call("GET", measurements)
    expect(status == 200 and isinstance(history, list) and len(history) == 2, f"history returned HTTP {status} with {history!r}")

    status, openapi = call("GET", f"{http_url}/v3/api-docs")
    expect(status == 200 and isinstance(openapi, dict) and "openapi" in openapi, f"/v3/api-docs returned HTTP {status}")

    return [
        f"- /api/version: version `{expected_version}`, commit `{expected_commit}`",
        "- Alert rule: 40.0 C without alert, 40.1 C with alert (HTTP 201)",
        "- History: 2 measurements persisted in PostgreSQL (HTTP 200)",
        "- OpenAPI: /v3/api-docs (HTTP 200)",
    ]


def commit_sha(value: str) -> str:
    if not re.fullmatch(r"[0-9a-f]{40}", value):
        raise argparse.ArgumentTypeError("expected a full lowercase commit SHA")
    return value


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-commit", type=commit_sha, required=True)
    parser.add_argument("--expected-version", default="0.1.0-XD")
    parser.add_argument("--timeout", type=float, default=120)
    args = parser.parse_args(argv)

    try:
        wait_until_ready(MANAGEMENT_URL, args.timeout)
        lines = check_service(HTTP_URL, args.expected_commit, args.expected_version)
    except CheckFailed as failure:
        print(f"Smoke test FAILED: {failure}")
        return 1
    print("## Image smoke test\n")
    print("\n".join(lines))
    print("- Result: PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
