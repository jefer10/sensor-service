"""Summarize the log of the availability probe (src/test/k8s/availability-probe.yaml).

Each probe line is "<uptime s> <http code> <latency s> <curl exit code> <commit>", preceded by
"START <epoch s> <uptime s>", which anchors uptime to UTC. A request counts as successful only
with HTTP 200: there are no retries, so every failure is reported as observed.

Usage: python src/test/k8s/analyze-probe.py <probe.log>
"""
import datetime as dt
import math
import sys
from dataclasses import dataclass

CURL_TIMEOUT = 28


@dataclass(frozen=True)
class Request:
    at: float  # epoch seconds
    code: str
    latency: float
    curl_exit: int
    commit: str

    @property
    def ok(self) -> bool:
        return self.code == "200"


def parse(lines) -> list:
    """Return the requests of the log; lines before START or malformed lines are ignored."""
    requests, offset = [], None
    for line in lines:
        parts = line.split()
        if len(parts) == 3 and parts[0] == "START":
            offset = float(parts[1]) - float(parts[2])
        elif len(parts) == 5 and offset is not None:
            uptime, code, latency, curl_exit, commit = parts
            requests.append(Request(offset + float(uptime), code, float(latency), int(curl_exit), commit))
    return requests


def percentile(sorted_values: list, fraction: float) -> float:
    """Nearest-rank percentile of an ascending list; 0 for an empty list."""
    if not sorted_values:
        return 0.0
    return sorted_values[max(0, math.ceil(fraction * len(sorted_values)) - 1)]


def outages(requests: list) -> list:
    """Spans from the first failed request to the next successful one (or the last request)."""
    spans, start = [], None
    for request in requests:
        if not request.ok and start is None:
            start = request.at
        elif request.ok and start is not None:
            spans.append((start, request.at))
            start = None
    if start is not None:
        spans.append((start, requests[-1].at))
    return spans


def versions(requests: list) -> list:
    """(commit, first, last, count) of the successful responses, in order of first appearance."""
    seen = {}
    for request in (r for r in requests if r.ok):
        first, _, count = seen.get(request.commit, (request.at, request.at, 0))
        seen[request.commit] = (first, request.at, count + 1)
    return [(commit, *values) for commit, values in sorted(seen.items(), key=lambda item: item[1][0])]


def summarize(requests: list) -> dict:
    if not requests:
        raise ValueError("El registro no contiene solicitudes")
    failed = [r for r in requests if not r.ok]
    latencies = sorted(r.latency for r in requests if r.ok)
    spans = outages(requests)
    return {
        "start": requests[0].at,
        "end": requests[-1].at,
        "total": len(requests),
        "ok": len(requests) - len(failed),
        "http_errors": sum(1 for r in failed if r.code != "000"),
        "timeouts": sum(1 for r in failed if r.code == "000" and r.curl_exit == CURL_TIMEOUT),
        "connection_errors": sum(1 for r in failed if r.code == "000" and r.curl_exit != CURL_TIMEOUT),
        "p50_ms": percentile(latencies, 0.50) * 1000,
        "p95_ms": percentile(latencies, 0.95) * 1000,
        "p99_ms": percentile(latencies, 0.99) * 1000,
        "max_ms": (latencies[-1] if latencies else 0.0) * 1000,
        "outages": spans,
        "downtime_s": sum(end - start for start, end in spans),
        "versions": versions(requests),
    }


def clock(epoch: float) -> str:
    return dt.datetime.fromtimestamp(epoch, dt.timezone.utc).strftime("%H:%M:%S.%f")[:-4]


def report(summary: dict) -> list:
    s = summary
    lines = [
        f"Ventana: {clock(s['start'])} -> {clock(s['end'])} UTC ({s['end'] - s['start']:.0f} s)",
        f"Solicitudes: {s['total']}, exitosas: {s['ok']} ({100 * s['ok'] / s['total']:.3f} %)",
        f"Fallos: errores HTTP {s['http_errors']}, timeouts {s['timeouts']}, conexión {s['connection_errors']}",
        f"Latencia de las exitosas (ms): p50 {s['p50_ms']:.1f}, p95 {s['p95_ms']:.1f}, "
        f"p99 {s['p99_ms']:.1f}, máx {s['max_ms']:.1f}",
    ]
    lines += [f"Commit {c[:12]}: {n} respuestas, {clock(a)} -> {clock(b)}" for c, a, b, n in s["versions"]]
    lines += [f"Sin respuesta: {clock(a)} -> {clock(b)} ({b - a:.2f} s)" for a, b in s["outages"]]
    lines.append(f"Indisponibilidad observada: {s['downtime_s']:.2f} s")
    return lines


def main(argv: list) -> int:
    if len(argv) != 1:
        print("Uso: analyze-probe.py <probe.log>", file=sys.stderr)
        return 2
    with open(argv[0], encoding="utf-8-sig", errors="replace") as log:
        requests = parse(log)
    try:
        print("\n".join(report(summarize(requests))))
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
