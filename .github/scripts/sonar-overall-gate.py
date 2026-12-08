"""Enforce overall-code conditions that the read-only "Sonar way" gate leaves out.

"Sonar way" only evaluates new code and the free plan cannot create custom gates, so
this check reads the latest analysis from the SonarQube Cloud Web API and fails the job
when the overall project misses the thresholds agreed for publication.
"""

import json
import os
import re
import sys
import urllib.parse
import urllib.request

SONAR_URL = "https://sonarcloud.io"
METRICS = ("coverage", "vulnerabilities", "security_rating")
MIN_COVERAGE = 80.0
RATING_A = 1.0


def fetch_json(path: str, params: dict[str, str], token: str | None) -> dict:
    """GET a SonarQube Cloud API endpoint; the host is fixed to avoid request forgery."""
    request = urllib.request.Request(f"{SONAR_URL}{path}?{urllib.parse.urlencode(params)}")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:  # Fixed HTTPS host.
        return json.load(response)


def evaluate(revision: str | None, expected_revision: str, measures: dict[str, str]) -> list[str]:
    """Return the failed conditions; an empty list means the overall gate passes."""
    failures = []
    if revision != expected_revision:
        failures.append(f"latest analysis is for revision {revision}, expected {expected_revision}")
    missing = [metric for metric in METRICS if metric not in measures]
    if missing:
        return failures + [f"missing measures: {', '.join(missing)}"]
    coverage = float(measures["coverage"])
    if coverage < MIN_COVERAGE:
        failures.append(f"overall coverage {coverage:.1f}% is below {MIN_COVERAGE:.0f}%")
    vulnerabilities = int(measures["vulnerabilities"])
    if vulnerabilities > 0:
        failures.append(f"{vulnerabilities} open vulnerabilities")
    if float(measures["security_rating"]) > RATING_A:
        failures.append(f"security rating {measures['security_rating']} is worse than A")
    return failures


def main(project_key: str, expected_revision: str, token: str | None) -> int:
    if not re.fullmatch(r"[A-Za-z0-9_.:-]+", project_key):
        raise ValueError("Invalid SonarQube project key")
    if not re.fullmatch(r"[0-9a-f]{40}", expected_revision):
        raise ValueError("Invalid commit SHA")
    analyses = fetch_json("/api/project_analyses/search", {"project": project_key, "ps": "1"}, token)
    latest = (analyses.get("analyses") or [{}])[0]
    component = fetch_json(
        "/api/measures/component", {"component": project_key, "metricKeys": ",".join(METRICS)}, token
    )
    measures = {m["metric"]: m["value"] for m in component["component"].get("measures", []) if "value" in m}
    failures = evaluate(latest.get("revision"), expected_revision, measures)

    print("## SonarQube overall gate\n")
    print(f"- Analysis: `{latest.get('key', 'unknown')}` for revision `{latest.get('revision', 'unknown')}`")
    for metric in METRICS:
        print(f"- {metric}: {measures.get(metric, 'missing')}")
    print(f"- Result: {'FAILED' if failures else 'PASSED'}")
    for failure in failures:
        print(f"  - {failure}")
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], os.environ["GITHUB_SHA"], os.environ.get("SONAR_TOKEN")))
