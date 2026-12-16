"""Typical starting-point link presets, by use case.

These are not datasheet values. A preset is a reasonable first
guess for a kind of UAV link, taken from the usual operating
practice in each band, so an operator can price a link before the
hardware is chosen. Replace the sensitivity, the gains, and the
transmit power with the numbers on your own hardware datasheets
before you trust a margin. Every preset carries the sensitivity it
assumes, so the assumption is visible in the output.
"""

from .link import LinkSpec

PRESETS = {
    "control-2g4": LinkSpec(
        freq_mhz=2400.0, tx_power_dbm=20.0, tx_gain_dbi=2.0,
        rx_gain_dbi=2.0, sensitivity_dbm=-105.0, bandwidth_hz=1_000_000,
        required_margin_db=10.0,
        description="2.4 GHz control link at the EU 100 mW EIRP cap, "
        "whip antennas both ends, 1 MHz channel.",
    ),
    "telemetry-915": LinkSpec(
        freq_mhz=915.0, tx_power_dbm=20.0, tx_gain_dbi=2.0,
        rx_gain_dbi=2.0, sensitivity_dbm=-110.0, bandwidth_hz=250_000,
        required_margin_db=10.0,
        description="915 MHz telemetry link, 100 mW, narrow channel, "
        "sensitive receiver. The long-range control band.",
    ),
    "telemetry-868": LinkSpec(
        freq_mhz=868.0, tx_power_dbm=14.0, tx_gain_dbi=2.0,
        rx_gain_dbi=2.0, sensitivity_dbm=-110.0, bandwidth_hz=250_000,
        required_margin_db=10.0,
        description="868 MHz telemetry link at the EU 25 mW ERP cap, "
        "narrow channel, sensitive receiver.",
    ),
    "video-5g8": LinkSpec(
        freq_mhz=5800.0, tx_power_dbm=20.0, tx_gain_dbi=2.0,
        rx_gain_dbi=8.0, sensitivity_dbm=-90.0, bandwidth_hz=20_000_000,
        required_margin_db=10.0,
        description="5.8 GHz video downlink, 100 mW air unit, 8 dBi "
        "ground patch antenna, 20 MHz channel.",
    ),
}


def list_presets():
    """Preset names, in definition order."""
    return list(PRESETS)


def preset(name):
    """One preset LinkSpec by name, or raise ValueError."""
    try:
        return PRESETS[name]
    except KeyError:
        raise ValueError(
            f"unknown preset {name!r}; available: {', '.join(PRESETS)}"
        ) from None
