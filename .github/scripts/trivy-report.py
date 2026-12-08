"""Publish finding metadata without raw snippets or detected secret values."""

import json
import sys
from pathlib import Path

from ci_paths import ci_roots, confined_path


def main(report_arg: str, scan_args: list[str]) -> int:
    roots = ci_roots()
    report_path = confined_path(report_arg, roots)
    scans = [confined_path(scan, roots) for scan in scan_args]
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
