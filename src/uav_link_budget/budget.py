"""Core link budget math: Friis, noise, capacity, range, geometry.

All powers in dBm, gains in dBi, losses in dB, distances in metres,
frequencies in hertz, unless a name says otherwise. Every function is
a direct statement of a published formula, with the source named in
its docstring.
"""

import math

SPEED_OF_LIGHT_M_S = 299_792_458.0
BOLTZMANN_J_PER_K = 1.380649e-23
REFERENCE_TEMP_K = 290.0


def _positive(value, name):
    if value <= 0:
        raise ValueError(f"{name} must be positive, got {value}")
    return value


def wavelength_m(freq_hz):
    """Wavelength in metres for a frequency in hertz."""
    _positive(freq_hz, "freq_hz")
    return SPEED_OF_LIGHT_M_S / freq_hz


def fspl_db(distance_m, freq_hz):
    """Free-space path loss in dB (Friis, ITU-R P.525).

    FSPL = 20 log10(4 pi d f / c). Check: 1 km at 2.4 GHz gives
    100.05 dB; 2 km at 5.8 GHz gives 113.73 dB.
    """
    _positive(distance_m, "distance_m")
    _positive(freq_hz, "freq_hz")
    return 20.0 * math.log10(4.0 * math.pi * distance_m * freq_hz / SPEED_OF_LIGHT_M_S)


def eirp_dbm(tx_power_dbm, tx_gain_dbi, tx_loss_db=0.0):
    """Effective isotropic radiated power in dBm.

    EIRP = transmit power + transmit antenna gain - cable and
    connector losses on the transmit side.
    """
    return tx_power_dbm + tx_gain_dbi - tx_loss_db


def received_power_dbm(tx_power_dbm, tx_gain_dbi, rx_gain_dbi,
                       distance_m, freq_hz, tx_loss_db=0.0,
                       rx_loss_db=0.0, extra_loss_db=0.0):
    """Received power in dBm on a clear free-space path.

    Prx = EIRP - FSPL + receive gain - receive losses - extra losses
    (terrain, body blocking, rain, pointing error, and anything else
    the operator wants to charge to the link).
    """
    loss = fspl_db(distance_m, freq_hz)
    return (eirp_dbm(tx_power_dbm, tx_gain_dbi, tx_loss_db)
            + rx_gain_dbi - loss - rx_loss_db - extra_loss_db)


def noise_floor_dbm(bandwidth_hz, noise_figure_db=0.0, temp_k=REFERENCE_TEMP_K):
    """Receiver noise floor in dBm: kTB plus the noise figure.

    At 290 K the thermal floor is -173.98 dBm/Hz, so a 1 MHz channel
    with a noiseless receiver sits at about -114 dBm. k is the exact
    SI Boltzmann constant, 1.380649e-23 J/K.
    """
    _positive(bandwidth_hz, "bandwidth_hz")
    _positive(temp_k, "temp_k")
    thermal_dbm = 10.0 * math.log10(BOLTZMANN_J_PER_K * temp_k * bandwidth_hz / 1e-3)
    return thermal_dbm + noise_figure_db


def snr_db(received_dbm, noise_floor_dbm_value):
    """Signal to noise ratio in dB: received power minus noise floor."""
    return received_dbm - noise_floor_dbm_value


def link_margin_db(received_dbm, sensitivity_dbm):
    """Link margin in dB: received power above receiver sensitivity.

    Positive means the link closes at this distance with that much
    headroom. A radio datasheet sensitivity is usually quoted at a
    stated packet error rate, so the margin is only as honest as the
    sensitivity figure it is measured against.
    """
    return received_dbm - sensitivity_dbm


def shannon_capacity_bps(bandwidth_hz, snr_db_value):
    """Shannon-Hartley capacity in bit/s: B log2(1 + SNR).

    This is the upper bound for the channel, not a promised data
    rate. Real modulation and coding reach a fraction of it.
    """
    _positive(bandwidth_hz, "bandwidth_hz")
    snr_linear = 10.0 ** (snr_db_value / 10.0)
    return bandwidth_hz * math.log2(1.0 + snr_linear)


def max_range_m(tx_power_dbm, tx_gain_dbi, rx_gain_dbi, freq_hz,
                sensitivity_dbm, required_margin_db=0.0,
                tx_loss_db=0.0, rx_loss_db=0.0, extra_loss_db=0.0):
    """Maximum range in metres at which the link still closes.

    Solves the budget in closed form: the range where received power
    equals sensitivity plus the required margin. FSPL grows as
    20 log10(d), so the range follows directly from the power left
    after every gain and loss is spent. Returns 0 when the budget
    cannot close even at zero distance (a negative power allowance).
    """
    _positive(freq_hz, "freq_hz")
    allowance_db = (eirp_dbm(tx_power_dbm, tx_gain_dbi, tx_loss_db)
                    + rx_gain_dbi - rx_loss_db - extra_loss_db
                    - sensitivity_dbm - required_margin_db)
    if allowance_db <= 0:
        return 0.0
    return (SPEED_OF_LIGHT_M_S / (4.0 * math.pi * freq_hz)
            * 10.0 ** (allowance_db / 20.0))


def radio_horizon_km(tx_height_m, rx_height_m):
    """Radio horizon in km for two antenna heights in metres.

    d = 4.12 (sqrt(ht) + sqrt(hr)), the geometric horizon with the
    4/3 Earth radius correction for standard refraction. No link
    budget, however generous, sees past this on a straight-line path.
    """
    if tx_height_m < 0 or rx_height_m < 0:
        raise ValueError("antenna heights must not be negative")
    return 4.12 * (math.sqrt(tx_height_m) + math.sqrt(rx_height_m))


def fresnel_radius_m(distance_m, freq_hz, d1_m=None):
    """First Fresnel zone radius in metres at a point along the path.

    r = sqrt(lambda d1 d2 / (d1 + d2)), where d1 is the distance from
    the transmitter to the point and d2 the distance from the point
    to the receiver. With d1 omitted the radius is taken at the path
    midpoint, where it is largest: sqrt(lambda d / 4).
    """
    _positive(distance_m, "distance_m")
    _positive(freq_hz, "freq_hz")
    if d1_m is None:
        d1_m = distance_m / 2.0
    if d1_m <= 0 or d1_m >= distance_m:
        raise ValueError("d1_m must lie strictly inside the path")
    d2_m = distance_m - d1_m
    lam = wavelength_m(freq_hz)
    return math.sqrt(lam * d1_m * d2_m / distance_m)


def fresnel_clearance_ok(clearance_m, radius_m, fraction=0.6):
    """True when the path clears the given fraction of the Fresnel zone.

    The working rule is 60 percent clearance: below that, the path
    no longer behaves as free space and the budget's FSPL term stops
    being honest. Returns False for a negative clearance.
    """
    if radius_m <= 0:
        raise ValueError("radius_m must be positive")
    if not 0.0 < fraction <= 1.0:
        raise ValueError("fraction must be in (0, 1]")
    return clearance_m >= fraction * radius_m


def two_ray_crossover_m(tx_height_m, rx_height_m, freq_hz):
    """Crossover distance in metres for the two-ray ground model.

    d_c = 4 pi ht hr / lambda. Inside this distance the free-space
    model applies; beyond it the ground reflection dominates and
    loss grows as d to the fourth power.
    """
    _positive(freq_hz, "freq_hz")
    if tx_height_m <= 0 or rx_height_m <= 0:
        raise ValueError("antenna heights must be positive for the two-ray model")
    return 4.0 * math.pi * tx_height_m * rx_height_m / wavelength_m(freq_hz)


def two_ray_path_loss_db(distance_m, freq_hz, tx_height_m, rx_height_m):
    """Path loss in dB from the two-ray ground reflection model.

    Inside the crossover distance this returns the free-space loss.
    Beyond it, Pr = Pt Gt Gr ht^2 hr^2 / d^4, so the loss is
    40 log10(d) - 20 log10(ht) - 20 log10(hr). The model assumes a
    flat, perfectly reflecting ground and low grazing angles; it is
    a planning bound for low-altitude links, not a measurement.
    """
    _positive(distance_m, "distance_m")
    crossover = two_ray_crossover_m(tx_height_m, rx_height_m, freq_hz)
    if distance_m <= crossover:
        return fspl_db(distance_m, freq_hz)
    return (40.0 * math.log10(distance_m)
            - 20.0 * math.log10(tx_height_m)
            - 20.0 * math.log10(rx_height_m))
