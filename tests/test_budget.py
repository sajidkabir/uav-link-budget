"""Tests for the core budget math, pinned to published numbers."""

import math

import pytest

from uav_link_budget import budget


def test_fspl_1km_2g4_matches_published_value():
    # rftools.io worked example: 1 km at 2.4 GHz is 100.05 dB.
    assert budget.fspl_db(1000.0, 2.4e9) == pytest.approx(100.05, abs=0.01)


def test_fspl_2km_5g8_matches_published_value():
    # theconverterhub worked example: 2 km at 5.8 GHz is 113.73 dB.
    assert budget.fspl_db(2000.0, 5.8e9) == pytest.approx(113.73, abs=0.01)


def test_fspl_doubles_with_distance():
    # 6 dB per doubling of distance.
    assert budget.fspl_db(2000.0, 2.4e9) - budget.fspl_db(1000.0, 2.4e9) \
        == pytest.approx(6.0206, abs=1e-6)


def test_fspl_formula_agrees_with_km_mhz_form():
    # FSPL = 20 log10(d_km) + 20 log10(f_MHz) + 32.44.
    d, f = 3.7e3, 915e6
    classic = (20 * math.log10(d / 1000.0)
               + 20 * math.log10(f / 1e6) + 32.44)
    assert budget.fspl_db(d, f) == pytest.approx(classic, abs=0.01)


def test_fspl_rejects_nonpositive_inputs():
    with pytest.raises(ValueError):
        budget.fspl_db(0.0, 2.4e9)
    with pytest.raises(ValueError):
        budget.fspl_db(1000.0, 0.0)


def test_received_power_matches_published_example():
    # theconverterhub: 20 dBm TX, 12 dBi each end, 2 km at 5.8 GHz
    # gives -69.73 dBm at the receiver.
    got = budget.received_power_dbm(20.0, 12.0, 12.0, 2000.0, 5.8e9)
    assert got == pytest.approx(-69.73, abs=0.01)


def test_received_power_accounts_losses():
    base = budget.received_power_dbm(20.0, 2.0, 2.0, 1000.0, 2.4e9)
    with_losses = budget.received_power_dbm(
        20.0, 2.0, 2.0, 1000.0, 2.4e9, tx_loss_db=1.0, rx_loss_db=2.0,
        extra_loss_db=3.0)
    assert with_losses == pytest.approx(base - 6.0, abs=1e-9)


def test_eirp_is_power_plus_gain_minus_loss():
    assert budget.eirp_dbm(20.0, 2.0, 1.0) == pytest.approx(21.0)


def test_noise_floor_1mhz_is_about_minus_114_dbm():
    # kTB at 290 K: -173.98 dBm/Hz, plus 60 dB for 1 MHz.
    assert budget.noise_floor_dbm(1e6) == pytest.approx(-113.98, abs=0.01)


def test_noise_floor_scales_with_bandwidth_and_figure():
    assert (budget.noise_floor_dbm(20e6, 3.0)
            - budget.noise_floor_dbm(1e6, 0.0)) == pytest.approx(16.01, abs=0.01)


def test_snr_and_margin_are_differences():
    assert budget.snr_db(-80.0, -100.0) == pytest.approx(20.0)
    assert budget.link_margin_db(-80.0, -105.0) == pytest.approx(25.0)


def test_shannon_capacity_20mhz_20db():
    # 20 MHz, SNR 20 dB: 20e6 * log2(101) = 133.16 Mbit/s.
    got = budget.shannon_capacity_bps(20e6, 20.0)
    assert got == pytest.approx(133.16e6, rel=1e-3)


def test_shannon_capacity_zero_snr_is_zero():
    assert budget.shannon_capacity_bps(1e6, -100.0) == pytest.approx(0.0, abs=1.0)


def test_max_range_round_trips_through_received_power():
    spec = dict(tx_power_dbm=20.0, tx_gain_dbi=2.0, rx_gain_dbi=2.0,
                freq_hz=2.4e9, sensitivity_dbm=-105.0,
                required_margin_db=10.0)
    r = budget.max_range_m(**spec)
    assert r > 0
    received = budget.received_power_dbm(
        20.0, 2.0, 2.0, r, 2.4e9)
    assert received == pytest.approx(-105.0 + 10.0, abs=1e-6)


def test_max_range_falls_with_frequency_and_margin():
    base = budget.max_range_m(20.0, 2.0, 2.0, 2.4e9, -105.0, 10.0)
    higher_freq = budget.max_range_m(20.0, 2.0, 2.0, 5.8e9, -105.0, 10.0)
    assert higher_freq < base
    more_margin = budget.max_range_m(20.0, 2.0, 2.0, 2.4e9, -105.0, 20.0)
    assert more_margin == pytest.approx(base / 10 ** (10.0 / 20.0), rel=1e-9)


def test_max_range_zero_when_budget_cannot_close():
    # Sensitivity above the received power even at zero distance.
    assert budget.max_range_m(0.0, 0.0, 0.0, 2.4e9, 0.0, 0.0) == 0.0


def test_radio_horizon_matches_formula():
    # 4.12 * (sqrt(100) + sqrt(2)) = 47.03 km.
    assert budget.radio_horizon_km(100.0, 2.0) == pytest.approx(47.03, abs=0.01)
    assert budget.radio_horizon_km(0.0, 0.0) == pytest.approx(0.0)


def test_radio_horizon_rejects_negative_height():
    with pytest.raises(ValueError):
        budget.radio_horizon_km(-1.0, 2.0)


def test_fresnel_radius_midpoint_5km_2g4():
    # lambda 0.125 m, midpoint of 5 km: sqrt(0.125 * 5000 / 4) = 12.5 m.
    assert budget.fresnel_radius_m(5000.0, 2.4e9) == pytest.approx(12.5, abs=0.01)


def test_fresnel_radius_smaller_off_centre():
    mid = budget.fresnel_radius_m(5000.0, 2.4e9)
    edge = budget.fresnel_radius_m(5000.0, 2.4e9, d1_m=500.0)
    assert 0 < edge < mid


def test_fresnel_radius_rejects_point_outside_path():
    with pytest.raises(ValueError):
        budget.fresnel_radius_m(5000.0, 2.4e9, d1_m=5000.0)


def test_fresnel_clearance_60_percent_rule():
    assert budget.fresnel_clearance_ok(7.5, 12.5)
    assert not budget.fresnel_clearance_ok(7.4, 12.5)
    assert not budget.fresnel_clearance_ok(-1.0, 12.5)


def test_two_ray_crossover_matches_formula():
    # d_c = 4 pi ht hr / lambda.
    ht, hr, f = 100.0, 2.0, 2.4e9
    lam = budget.SPEED_OF_LIGHT_M_S / f
    expected = 4 * math.pi * ht * hr / lam
    assert budget.two_ray_crossover_m(ht, hr, f) == pytest.approx(expected)


def test_two_ray_equals_free_space_inside_crossover():
    ht, hr, f = 100.0, 2.0, 2.4e9
    crossover = budget.two_ray_crossover_m(ht, hr, f)
    d = crossover / 2.0
    assert budget.two_ray_path_loss_db(d, f, ht, hr) == pytest.approx(
        budget.fspl_db(d, f))


def test_two_ray_grows_12db_per_doubling_beyond_crossover():
    ht, hr, f = 100.0, 2.0, 2.4e9
    crossover = budget.two_ray_crossover_m(ht, hr, f)
    d = crossover * 2.0
    loss1 = budget.two_ray_path_loss_db(d, f, ht, hr)
    loss2 = budget.two_ray_path_loss_db(d * 2.0, f, ht, hr)
    assert loss2 - loss1 == pytest.approx(12.0412, abs=1e-4)
    # And it is worse than free space out there.
    assert loss1 > budget.fspl_db(d, f)
