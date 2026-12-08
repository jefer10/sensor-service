"""Publish finding metadata without raw snippets or detected secret values.

Run it from the directory that holds the Trivy JSON files (RUNNER_TEMP in CI). The
arguments are file names checked against fixed allow-lists: the script only ever opens
the constants below, never a path taken from the command line.
"""

import json
import sys
from pathlib import Path

REPORTS = ("trivy-source.txt", "trivy-image.txt")
SCANS = ("source.json", "manifests.json", "image.json")


def allowed(name: str, choices: tuple[str, ...]) -> str:
    """Return the trusted constant equal to ``name``, or fail for any other value."""
    for choice in choices:
        if choice == name:
            return choice
    raise ValueError(f"Unexpected file name: {name!r}")


def main(report_name: str, scan_names: list[str]) -> int:
    report_path = Path(allowed(report_name, REPORTS))
    scans = [Path(allowed(name, SCANS)) for name in scan_names]
    findings = 0
    blocking = 0
    with report_path.open("w", encoding="utf-8") as report:
        for path in scans:
            data = json.loads(path.read_text(encoding="utf-8"))
            if data.get("SchemaVersion") != 2:
                raise ValueError(f"Unexpected Trivy report schema in {path.name}")
            print(f"## {path.stem}", file=report)
            for result in data.get("Results") or []:
                target = result.get("Target", "unknown")
                for category, id_key in (
                    ("Vulnerabilities", "VulnerabilityID"),
                    ("Misconfigurations", "ID"),
                    ("Secrets", "RuleID"),
                ):
                    for item in result.get(category) or []:
                        if category == "Misconfigurations" and item.get("Status") not in (None, "FAIL"):
                            continue
                        finding_id = item[id_key]
                        severity = item.get("Severity", "UNKNOWN").upper()
                        line = f"{severity} {category} {finding_id} [{target}]"
                        if category == "Vulnerabilities":
                            line += (
                                f" {item.get('PkgName', '?')} {item.get('InstalledVersion', '?')}"
                                f"; fixed: {item.get('FixedVersion') or 'unavailable'}"
                            )
                        print(line, file=report)
                        findings += 1
                        blocking += severity == "CRITICAL" or category == "Secrets"
        print(f"Findings: {findings}; blocking: {blocking}", file=report)
    print(f"Trivy findings: {findings}; blocking: {blocking}")
    return int(blocking > 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:]))
