"""Availability probe analyzer: parsing, failure classification, percentiles and outages."""

import importlib.util
import runpy
from pathlib import Path

import pytest

ANALYZER = Path(__file__).resolve().parents[1] / "k8s" / "analyze-probe.py"
spec = importlib.util.spec_from_file_location("analyze_probe", ANALYZER)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)

OLD, NEW = "a" * 40, "b" * 40
# START anchors uptime 100.0 to epoch 1_000_000 (13:46:40 UTC on 1970-01-12).
LOG = [
    "\ufeffruido antes de START",
    "START 1000000 100.0",
    f"100.00 200 0.010 0 {OLD}",
    f"100.25 200 0.020 0 {OLD}",
    "100.50 000 0.004 7 none",
    "100.75 000 2.001 28 none",
    "línea incompleta",
    f"101.50 200 0.400 0 {NEW}",
    "101.75 503 0.005 0 none",
    f"102.00 200 0.030 0 {NEW}",
]


def test_parse_anchors_uptime_and_skips_noise():
    requests = probe.parse(LOG)
    assert len(requests) == 7
    assert requests[0].at == pytest.approx(1_000_000.0)
    assert requests[-1].at == pytest.approx(1_000_002.0)


def test_lines_before_start_are_ignored():
    assert probe.parse([f"100.00 200 0.010 0 {OLD}"]) == []


def test_summary_classifies_every_failure_without_hiding_any():
    s = probe.summarize(probe.parse(LOG))
    assert (s["total"], s["ok"]) == (7, 4)
    assert (s["http_errors"], s["timeouts"], s["connection_errors"]) == (1, 1, 1)


def test_outages_and_downtime():
    s = probe.summarize(probe.parse(LOG))
    assert [(round(a - 1_000_000, 2), round(b - 1_000_000, 2)) for a, b in s["outages"]] == [(0.5, 1.5), (1.75, 2.0)]
    assert s["downtime_s"] == pytest.approx(1.25)


def test_an_outage_open_at_the_end_closes_at_the_last_request():
    requests = probe.parse(["START 0 0", f"0 200 0.01 0 {OLD}", "1 000 0.01 7 none", "2 000 0.01 7 none"])
    assert probe.outages(requests) == [(1.0, 2.0)]


def test_versions_report_first_and_last_response_of_each_commit():
    versions = probe.summarize(probe.parse(LOG))["versions"]
    assert [(c, n) for c, _, _, n in versions] == [(OLD, 2), (NEW, 2)]
    assert versions[1][1] - 1_000_000 == pytest.approx(1.5)


@pytest.mark.parametrize("fraction, expected", [(0.5, 2), (0.95, 4), (0.99, 4), (0.0, 1)])
def test_nearest_rank_percentile(fraction, expected):
    assert probe.percentile([1, 2, 3, 4], fraction) == expected


def test_percentile_of_no_values_is_zero():
    assert probe.percentile([], 0.5) == 0.0


def test_latency_uses_only_successful_requests():
    s = probe.summarize(probe.parse(LOG))
    assert s["p50_ms"] == pytest.approx(20.0)
    assert s["max_ms"] == pytest.approx(400.0)


def test_report_without_failures_shows_zero_downtime():
    lines = probe.report(probe.summarize(probe.parse(["START 0 0", f"0 200 0.01 0 {OLD}", f"1 200 0.02 0 {OLD}"])))
    assert "Solicitudes: 2, exitosas: 2 (100.000 %)" in lines
    assert lines[-1] == "Indisponibilidad observada: 0.00 s"
    assert not any(line.startswith("Sin respuesta") for line in lines)


def test_report_lists_outages_and_versions():
    lines = probe.report(probe.summarize(probe.parse(LOG)))
    assert lines[0] == "Ventana: 13:46:40.00 -> 13:46:42.00 UTC (2 s)"
    assert "Fallos: errores HTTP 1, timeouts 1, conexión 1" in lines
    assert "Sin respuesta: 13:46:40.50 -> 13:46:41.50 (1.00 s)" in lines


def test_summary_of_an_empty_log_is_an_error():
    with pytest.raises(ValueError):
        probe.summarize([])


def test_main_prints_the_report(tmp_path, capsys):
    log = tmp_path / "probe.log"
    log.write_text("\n".join(LOG), encoding="utf-8")
    assert probe.main([str(log)]) == 0
    assert "Indisponibilidad observada: 1.25 s" in capsys.readouterr().out


def test_main_rejects_an_empty_log(tmp_path, capsys):
    log = tmp_path / "probe.log"
    log.write_text("START 0 0\n", encoding="utf-8")
    assert probe.main([str(log)]) == 1
    assert "no contiene solicitudes" in capsys.readouterr().err


def test_main_requires_one_argument(capsys):
    assert probe.main([]) == 2
    assert "Uso" in capsys.readouterr().err


def test_runs_as_a_script(tmp_path, monkeypatch):
    log = tmp_path / "probe.log"
    log.write_text("\n".join(LOG), encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["analyze-probe.py", str(log)])
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_path(str(ANALYZER), run_name="__main__")
    assert exit_info.value.code == 0
