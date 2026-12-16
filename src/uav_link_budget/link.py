"""One link, end to end: spec in, full budget out."""

from dataclasses import dataclass

from . import budget


@dataclass(frozen=True)
class LinkSpec:
    """Everything a link budget needs, in one place.

    freq_mhz: carrier frequency. tx_power_dbm: conducted transmit
    power. tx_gain_dbi / rx_gain_dbi: antenna gains. sensitivity_dbm:
    receiver sensitivity at the stated data rate (from the hardware
    datasheet). bandwidth_hz: channel bandwidth, for the noise floor
    and the Shannon capacity. required_margin_db: the fade margin
    the operator wants held at maximum range. Losses default to
    zero and are charged explicitly when they are known.
    """

    freq_mhz: float
    tx_power_dbm: float
    tx_gain_dbi: float
    rx_gain_dbi: float
    sensitivity_dbm: float
    bandwidth_hz: float = 1_000_000.0
    required_margin_db: float = 10.0
    tx_loss_db: float = 0.0
    rx_loss_db: float = 0.0
    extra_loss_db: float = 0.0
    noise_figure_db: float = 0.0
    description: str = ""

    def __post_init__(self):
        if self.freq_mhz <= 0:
            raise ValueError("freq_mhz must be positive")
        if self.bandwidth_hz <= 0:
            raise ValueError("bandwidth_hz must be positive")
        for name in ("tx_loss_db", "rx_loss_db", "extra_loss_db",
                     "noise_figure_db"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name} must not be negative")


@dataclass(frozen=True)
class LinkResult:
    """Every number in the budget, for one distance."""

    distance_m: float
    fspl_db: float
    eirp_dbm: float
    received_dbm: float
    noise_floor_dbm: float
    snr_db: float
    margin_db: float
    shannon_mbps: float
    max_range_m: float
    radio_horizon_km: float | None
    fresnel_radius_m: float
    closes: bool


def compute_link(spec, distance_m, tx_height_m=None, rx_height_m=None):
    """Run the full budget for a spec at one distance.

    Pass both antenna heights to get the radio horizon as well; the
    horizon is None without them. The Fresnel radius is always the
    midpoint value. `closes` is True when the margin meets the
    required margin.
    """
    freq_hz = spec.freq_mhz * 1e6
    fspl = budget.fspl_db(distance_m, freq_hz)
    eirp = budget.eirp_dbm(spec.tx_power_dbm, spec.tx_gain_dbi,
                           spec.tx_loss_db)
    received = budget.received_power_dbm(
        spec.tx_power_dbm, spec.tx_gain_dbi, spec.rx_gain_dbi,
        distance_m, freq_hz, spec.tx_loss_db, spec.rx_loss_db,
        spec.extra_loss_db)
    noise = budget.noise_floor_dbm(spec.bandwidth_hz,
                                   spec.noise_figure_db)
    snr = budget.snr_db(received, noise)
    margin = budget.link_margin_db(received, spec.sensitivity_dbm)
    capacity = budget.shannon_capacity_bps(spec.bandwidth_hz, snr)
    max_range = budget.max_range_m(
        spec.tx_power_dbm, spec.tx_gain_dbi, spec.rx_gain_dbi, freq_hz,
        spec.sensitivity_dbm, spec.required_margin_db, spec.tx_loss_db,
        spec.rx_loss_db, spec.extra_loss_db)
    horizon = None
    if tx_height_m is not None and rx_height_m is not None:
        horizon = budget.radio_horizon_km(tx_height_m, rx_height_m)
    fresnel = budget.fresnel_radius_m(distance_m, freq_hz)
    return LinkResult(
        distance_m=distance_m, fspl_db=fspl, eirp_dbm=eirp,
        received_dbm=received, noise_floor_dbm=noise, snr_db=snr,
        margin_db=margin, shannon_mbps=capacity / 1e6,
        max_range_m=max_range, radio_horizon_km=horizon,
        fresnel_radius_m=fresnel,
        closes=margin >= spec.required_margin_db,
    )
