"""Tests for LinkSpec, compute_link, bands, and presets."""

import pytest

from uav_link_budget import bands as bands_mod
from uav_link_budget import compute_link, preset
from uav_link_budget.link import LinkSpec
from uav_link_budget.presets import list_presets


def _spec(**overrides):
    values = dict(freq_mhz=2400.0, tx_power_dbm=20.0, tx_gain_dbi=2.0,
                  rx_gain_dbi=2.0, sensitivity_dbm=-105.0)
    values.update(overrides)
    return LinkSpec(**values)


def test_compute_link_matches_hand_budget_at_1km():
    result = compute_link(_spec(), 1000.0)
    # EIRP 22 dBm, FSPL 100.05 dB, RX gain 2 dBi: -76.05 dBm.
    assert result.eirp_dbm == pytest.approx(22.0)
    assert result.fspl_db == pytest.approx(100.05, abs=0.01)
    assert result.received_dbm == pytest.approx(-76.05, abs=0.01)
    assert result.margin_db == pytest.approx(28.95, abs=0.01)
    assert result.noise_floor_dbm == pytest.approx(-113.98, abs=0.01)
    assert result.snr_db == pytest.approx(37.93, abs=0.01)
    assert result.closes is True
    assert result.radio_horizon_km is None


def test_compute_link_fails_when_margin_below_required():
    result = compute_link(_spec(), 100_000.0)
    assert result.closes is False
    assert result.margin_db < 10.0


def test_compute_link_reports_horizon_with_heights():
    result = compute_link(_spec(), 1000.0, tx_height_m=100.0, rx_height_m=2.0)
    assert result.radio_horizon_km == pytest.approx(47.03, abs=0.01)


def test_compute_link_max_range_matches_margin_requirement():
    spec = _spec()
    result = compute_link(spec, 1000.0)
    at_max = compute_link(spec, result.max_range_m)
    assert at_max.margin_db == pytest.approx(10.0, abs=1e-6)


def test_compute_link_fresnel_radius_is_midpoint():
    result = compute_link(_spec(), 5000.0)
    assert result.fresnel_radius_m == pytest.approx(12.5, abs=0.01)


def test_spec_rejects_bad_inputs():
    with pytest.raises(ValueError):
        _spec(freq_mhz=0.0)
    with pytest.raises(ValueError):
        _spec(bandwidth_hz=0.0)
    with pytest.raises(ValueError):
        _spec(tx_loss_db=-1.0)


def test_bands_list_and_region_filter():
    assert len(bands_mod.list_bands()) == 6
    assert all(b.region == "EU" for b in bands_mod.list_bands("EU"))
    assert all(b.region == "US" for b in bands_mod.list_bands("US"))
    with pytest.raises(ValueError):
        bands_mod.list_bands("XX")


def test_eirp_caps_are_the_published_values():
    assert bands_mod.eirp_cap_dbm(2400.0, "EU") == pytest.approx(20.0)
    assert bands_mod.eirp_cap_dbm(2400.0, "US") == pytest.approx(36.0)
    assert bands_mod.eirp_cap_dbm(5800.0, "EU") == pytest.approx(14.0)
    assert bands_mod.eirp_cap_dbm(915.0, "US") == pytest.approx(36.0)


def test_band_lookup_by_name_and_region():
    band = bands_mod.band("2.4 GHz ISM", "EU")
    assert band.max_eirp_dbm == pytest.approx(20.0)
    assert "EN 300 328" in band.rule
    with pytest.raises(ValueError):
        bands_mod.band("2.4 GHz ISM", "XX")


def test_presets_all_compute_and_close_at_1km():
    for name in list_presets():
        spec = preset(name)
        result = compute_link(spec, 1000.0)
        assert result.closes, name
        assert result.max_range_m > 1000.0, name


def test_preset_video_link_needs_its_patch_antenna():
    spec = preset("video-5g8")
    # With a 2 dBi ground antenna instead of the 8 dBi patch, the
    # video link at 5 km does not close at 10 dB margin.
    weak = compute_link(
        LinkSpec(**{**spec.__dict__, "rx_gain_dbi": 2.0}), 5000.0)
    strong = compute_link(spec, 5000.0)
    assert strong.margin_db - weak.margin_db == pytest.approx(6.0)


def test_preset_unknown_name():
    with pytest.raises(ValueError):
        preset("no-such-preset")
