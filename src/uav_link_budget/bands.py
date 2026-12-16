"""ISM and licence-exempt bands with regulatory EIRP caps.

The caps are planning values from the rules named in each row
(ETSI EN 300 220 / EN 300 328 / EN 300 440 for Europe, FCC Part 15
for the United States). They change, they carry conditions the table
does not encode (duty cycle, channelisation, antenna rules), and ERP
and EIRP differ by 2.15 dB, so a cap quoted here is a starting point
for a design check, not a compliance statement. Check the current
rule before flying.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Band:
    """One licence-exempt band in one region."""

    name: str
    freq_mhz: float
    region: str
    max_eirp_dbm: float
    rule: str
    note: str


BANDS = (
    Band("868 MHz SRD", 868.0, "EU", 16.2,
         "ETSI EN 300 220",
         "25 mW ERP, shown as 16.2 dBm EIRP (ERP + 2.15 dB). "
         "Duty cycle limits apply."),
    Band("915 MHz ISM", 915.0, "US", 36.0,
         "FCC Part 15.247",
         "1 W conducted with a 6 dBi antenna; higher gain antennas "
         "must reduce conducted power."),
    Band("2.4 GHz ISM", 2400.0, "EU", 20.0,
         "ETSI EN 300 328",
         "100 mW EIRP. The band most small-UAV control links use."),
    Band("2.4 GHz ISM", 2400.0, "US", 36.0,
         "FCC Part 15.247",
         "1 W conducted with a 6 dBi antenna; higher gain antennas "
         "must reduce conducted power."),
    Band("5.8 GHz SRD", 5800.0, "EU", 14.0,
         "ETSI EN 300 440",
         "25 mW EIRP in 5725-5875 MHz. The short-range device cap, "
         "much lower than the US cap."),
    Band("5.8 GHz ISM", 5800.0, "US", 36.0,
         "FCC Part 15.247",
         "1 W conducted with a 6 dBi antenna; higher gain antennas "
         "must reduce conducted power."),
)


def list_bands(region=None):
    """All bands, or only those for a region ("EU" or "US")."""
    if region is None:
        return list(BANDS)
    region = region.upper()
    found = [b for b in BANDS if b.region == region]
    if not found:
        raise ValueError(f"unknown region {region!r}; use EU or US")
    return found


def band(name, region):
    """One band by name and region, or raise ValueError."""
    for candidate in BANDS:
        if candidate.name == name and candidate.region == region.upper():
            return candidate
    raise ValueError(f"no band {name!r} in region {region!r}")


def eirp_cap_dbm(freq_mhz, region):
    """The EIRP cap in dBm for the band nearest a frequency.

    Picks the tabulated band whose centre frequency is closest to
    the given frequency, in the given region. The caller checks the
    result against the real band edges; this is a convenience, not a
    band lookup by regulation.
    """
    entries = list_bands(region)
    nearest = min(entries, key=lambda b: abs(b.freq_mhz - freq_mhz))
    return nearest.max_eirp_dbm
