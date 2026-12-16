"""uav-link-budget: command and control link budgets for UAVs.

Friis free-space path loss, EIRP, received power, noise floor, link
margin, Shannon capacity, maximum range, Fresnel zone clearance, and
the radio horizon. Pure standard library, no dependencies.
"""

from .bands import Band, band, eirp_cap_dbm, list_bands
from .budget import (
    SPEED_OF_LIGHT_M_S,
    fresnel_radius_m,
    fspl_db,
    link_margin_db,
    max_range_m,
    noise_floor_dbm,
    radio_horizon_km,
    received_power_dbm,
    shannon_capacity_bps,
    snr_db,
    two_ray_path_loss_db,
)
from .link import LinkResult, LinkSpec, compute_link
from .presets import list_presets, preset

__version__ = "0.1.0"

__all__ = [
    "SPEED_OF_LIGHT_M_S",
    "Band",
    "LinkResult",
    "LinkSpec",
    "band",
    "list_bands",
    "compute_link",
    "eirp_cap_dbm",
    "fresnel_radius_m",
    "fspl_db",
    "link_margin_db",
    "list_presets",
    "max_range_m",
    "noise_floor_dbm",
    "preset",
    "radio_horizon_km",
    "received_power_dbm",
    "shannon_capacity_bps",
    "snr_db",
    "two_ray_path_loss_db",
]
