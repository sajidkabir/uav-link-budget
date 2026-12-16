"""Tests for the command line interface."""

import json

import pytest

from uav_link_budget.cli import main


def test_budget_text_closes_at_1km(capsys):
    code = main(["budget", "--preset", "control-2g4", "--distance-m", "1000"])
    assert code == 0
    out = capsys.readouterr().out
    assert "Link margin" in out
    assert "Link closes" in out
    assert "Max range" in out


def test_budget_text_fails_when_link_does_not_close(capsys):
    code = main(["budget", "--preset", "control-2g4",
                 "--distance-m", "100000"])
    assert code == 1
    assert "DOES NOT close" in capsys.readouterr().out


def test_budget_json_round_trips(capsys):
    code = main(["budget", "--preset", "control-2g4", "--distance-m",
                 "1000", "--format", "json"])
    assert code == 0
    data = json.loads(capsys.readouterr().out)
    assert data["margin_db"] == pytest.approx(28.95, abs=0.01)
    assert data["closes"] is True


def test_budget_direct_values_without_preset(capsys):
    code = main(["budget", "--freq-mhz", "2400", "--tx-power-dbm", "20",
                 "--tx-gain-dbi", "2", "--rx-gain-dbi", "2",
                 "--sensitivity-dbm", "-105", "--distance-m", "1000"])
    assert code == 0
    assert "Link closes" in capsys.readouterr().out


def test_budget_spec_file(tmp_path, capsys):
    spec_file = tmp_path / "link.json"
    spec_file.write_text(
        '{"freq_mhz": 2400, "tx_power_dbm": 20, "tx_gain_dbi": 2,'
        ' "rx_gain_dbi": 2, "sensitivity_dbm": -105}')
    code = main(["budget", "--spec", str(spec_file), "--distance-m", "1000"])
    assert code == 0
    assert "Link closes" in capsys.readouterr().out


def test_budget_spec_file_unknown_field(tmp_path, capsys):
    spec_file = tmp_path / "link.json"
    spec_file.write_text('{"freq_mhz": 2400, "nope": 1}')
    code = main(["budget", "--spec", str(spec_file), "--distance-m", "1000"])
    assert code == 2


def test_budget_missing_values_exits_2(capsys):
    code = main(["budget", "--distance-m", "1000"])
    assert code == 2
    assert "missing required" in capsys.readouterr().err


def test_budget_preset_override_wins(capsys):
    # Override the preset transmit power down to 0 dBm: the link at
    # 5 km should no longer close.
    code = main(["budget", "--preset", "control-2g4",
                 "--tx-power-dbm", "0", "--distance-m", "5000"])
    assert code == 1


def test_range_text_and_json(capsys):
    code = main(["range", "--preset", "control-2g4"])
    assert code == 0
    out = capsys.readouterr().out
    assert "Max range" in out
    code = main(["range", "--preset", "control-2g4", "--format", "json"])
    data = json.loads(capsys.readouterr().out)
    assert data["max_range_m"] > 1000.0


def test_range_zero_when_budget_cannot_close(capsys):
    code = main(["range", "--freq-mhz", "2400", "--tx-power-dbm", "0",
                 "--tx-gain-dbi", "0", "--rx-gain-dbi", "0",
                 "--sensitivity-dbm", "0"])
    assert code == 1
    assert "does not close" in capsys.readouterr().out


def test_fresnel_reports_60_percent_rule(capsys):
    code = main(["fresnel", "--freq-mhz", "2400", "--distance-m", "5000"])
    assert code == 0
    out = capsys.readouterr().out
    assert "12.50 m" in out
    assert "7.50 m clear" in out


def test_fresnel_clearance_check(capsys):
    assert main(["fresnel", "--freq-mhz", "2400", "--distance-m", "5000",
                 "--clearance-m", "8"]) == 0
    assert main(["fresnel", "--freq-mhz", "2400", "--distance-m", "5000",
                 "--clearance-m", "5"]) == 1


def test_horizon(capsys):
    code = main(["horizon", "--tx-height-m", "100", "--rx-height-m", "2"])
    assert code == 0
    assert "47.03 km" in capsys.readouterr().out


def test_capacity(capsys):
    code = main(["capacity", "--bandwidth-hz", "20000000", "--snr-db", "20"])
    assert code == 0
    assert "133.16 Mbit/s" in capsys.readouterr().out


def test_bands_lists_both_regions(capsys):
    code = main(["bands"])
    assert code == 0
    out = capsys.readouterr().out
    assert "EN 300 328" in out
    assert "FCC Part 15.247" in out


def test_bands_region_filter(capsys):
    code = main(["bands", "--region", "EU"])
    assert code == 0
    out = capsys.readouterr().out
    assert "EN 300 328" in out
    assert "FCC" not in out


def test_presets_lists_all(capsys):
    code = main(["presets"])
    assert code == 0
    out = capsys.readouterr().out
    for name in ("control-2g4", "telemetry-915", "telemetry-868",
                 "video-5g8"):
        assert name in out


def test_eirp_within_and_over_cap(capsys):
    assert main(["eirp", "--freq-mhz", "2400", "--region", "EU",
                 "--tx-power-dbm", "18", "--tx-gain-dbi", "2"]) == 0
    assert main(["eirp", "--freq-mhz", "2400", "--region", "EU",
                 "--tx-power-dbm", "20", "--tx-gain-dbi", "2"]) == 1
    assert "Over the cap" in capsys.readouterr().out
