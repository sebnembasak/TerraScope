"""Every index threshold that decides what a report says.

Each group names its source. Groups marked "Uncalibrated" have no published source: their
values are working assumptions that need field data before they can support a decision.
"""

from typing import NamedTuple


class IndexClass(NamedTuple):
    """A display class that ends at ``upper``, inclusive, and starts where the last one ends."""

    label: str
    upper: float


# USGS, "NDVI, the Foundation for Remote Sensing Phenology": sparse vegetation starts at about
# 0.2, and 0.1 or less is barren rock, sand or snow.
VEGETATION_NDVI = 0.20

# USGS (see above): barren up to 0.1, sparse 0.2-0.5, dense or peak-stage 0.6-0.9. The source leaves
# two gaps, so they are shown as transitions instead of being given to a neighbour.
NDVI_CLASSES = (
    IndexClass("Çıplak kaya, kum veya kar", 0.1),
    IndexClass("Çıplak ile seyrek arası", 0.2),
    IndexClass("Seyrek bitki örtüsü", 0.5),
    IndexClass("Seyrek ile yoğun arası", 0.6),
    IndexClass("Yoğun bitki örtüsü", 1.0),
)

# Uncalibrated. Mean NDVI change per composite window, since the last peak or low, that counts as a
# trend.
NDVI_TREND = 0.01

# Uncalibrated. NDVI change between two dates that is marked as a decline. The change report
# shows the value and says that it is a choice of this application.
NDVI_DECLINE = -0.15

# Holland & Schepers (2013, Precision Agriculture 14, doi:10.1007/s11119-012-9301-6) take the 95th
# percentile of a vegetation index as the level of adequately fertilised plants in the field.
STRESS_REFERENCE_PERCENTILE = 95

# Uncalibrated. Leaf chlorophyll meters use 95% of the reference as the limit (Varvel et al., 1997),
# but 64-91% of the canopy pixels in Konya and Trabzon fall below that in satellite NDRE.
STRESS_LEVEL_PERCENT = 80

# USGS (see above) puts sparse vegetation at NDVI 0.2-0.5. There the indices follow soil cover
# rather than the condition of the plants.
DEVELOPED_CANOPY_NDVI = 0.5
MOSTLY_SPARSE_PERCENT = 50

# Uncalibrated. Other marking levels shown beside the chosen one, so that its effect is visible.
STRESS_ALTERNATIVE_LEVELS = (70, 90)

# Uncalibrated. Both limits come from the "Forest cut temporal detection" script by N. Karasiak
# (custom-scripts.sentinel-hub.com), which gives no validation. No forest map is used, so other
# dense vegetation passes the first one too.
DENSE_FOREST_NDVI = 0.7
FOREST_LOSS = -0.25
