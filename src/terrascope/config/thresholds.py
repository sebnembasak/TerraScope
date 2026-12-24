"""Every index threshold that decides what a report says.

Each group names its source. Groups marked "Uncalibrated" have no published source: their
values are working assumptions that need field data before they can support a decision.
"""

from typing import NamedTuple


class IndexClass(NamedTuple):
    """A display class that ends at ``upper``, inclusive, and starts where the last one ends."""

    label: str
    upper: float


class GradeBound(NamedTuple):
    """A letter grade given to means of at least ``lowest``."""

    lowest: float
    letter: str
    label: str


# USGS, "NDVI, the Foundation for Remote Sensing Phenology": sparse vegetation starts at about
# 0.2; 0.1 or less is barren rock, sand or snow.
VEGETATION_NDVI = 0.20

# Uncalibrated. USGS only separates sparse (0.2-0.5) from dense or peak-stage vegetation
# (0.6-0.9); the finer steps are assumptions, so the labels describe cover rather than stress.
NDVI_CLASSES = (
    IndexClass("Çıplak Toprak veya Çok Seyrek Örtü", 0.2),
    IndexClass("Seyrek Örtü", 0.3),
    IndexClass("Orta Yoğunlukta Örtü", 0.5),
    IndexClass("Yoğun Örtü", 1.0),
)
MAX_NDVI_CLASSES = (
    IndexClass("Düşük Potansiyel", 0.3),
    IndexClass("Orta Potansiyel", 0.5),
    IndexClass("Yüksek Potansiyel", 0.7),
    IndexClass("Mükemmel Potansiyel", 1.0),
)
NDVI_GRADES = (
    GradeBound(0.6, "A+", "Mükemmel"),
    GradeBound(0.45, "A", "Çok İyi"),
    GradeBound(0.3, "B", "İyi"),
    GradeBound(0.15, "C", "Düşük"),
    GradeBound(float("-inf"), "D", "Çok Düşük veya Çıplak Toprak"),
)
BARE_GROUND_ALERT_PERCENT = 20

# Uncalibrated. EVI must not reuse NDVI bounds: the two diverge wherever red reflectance is low
# (Jiang et al., 2008, Remote Sensing of Environment 112).
EVI_CLASSES = (
    IndexClass("Düşük Biokütle", 0.1),
    IndexClass("Orta Gelişim", 0.25),
    IndexClass("Yüksek Canlılık", 0.45),
    IndexClass("Çok Yüksek Gelişim", 1.0),
)

# Uncalibrated. Mean NDVI change per composite window, since the last peak or low, that counts as a
# trend.
NDVI_TREND = 0.01

# Uncalibrated. NDVI change between two dates that counts as a decline.
NDVI_DECLINE = -0.15
HIGH_RISK_ANOMALY_PERCENT = 10.0
MEDIUM_RISK_ANOMALY_PERCENT = 3.0
DOMINANT_CHANGE_PERCENT = 50.0

# Uncalibrated. Published NDRE limits depend on crop, growth stage and sensor; cotton trials
# instead compare plots with ones fertilised to a soil test (Bronson et al., 2020, Agronomy
# Journal, doi:10.1002/agj2.20120).
NDRE_HIGH = 0.45
NDRE_ADEQUATE = 0.35

# Uncalibrated. NDMI also rises with canopy cover, so a low value alone does not prove drought.
NDMI_DRY = 0.2
NDMI_WET = 0.6

# Uncalibrated. NDVI outside this range is excluded from the yield gap.
YIELD_NDVI_RANGE = (0.05, 0.95)
YIELD_GAP_SMALL_PERCENT = 5
YIELD_GAP_MILD_PERCENT = 15
YIELD_GAP_MODERATE_PERCENT = 30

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

# Uncalibrated. Parcel risk scores run from 0 to 100.
HIGH_RISK_SCORE = 75
MEDIUM_RISK_SCORE = 40

# Uncalibrated. Winter wheat yield does correlate more strongly with NDVI at flowering than at
# tillering in Konya (Turk J Agr Eng Res, 2020, doi:10.46592/turkager.2020.v01i02.013), but the
# study gives no limits. In Catalonia, early May NDVI separated cereals lost to drought best, again
# without a limit (Descals et al., 2025, Remote Sensing 17, 340).
WHEAT_NDVI_TILLERING_MIN = 0.40
WHEAT_NDVI_FLOWERING_MIN = 0.65
WHEAT_NDVI_FLOWERING_OPTIMAL = 0.80

# Uncalibrated.
SUNFLOWER_NDMI_STRESS = 0.10
SUNFLOWER_NDMI_LOW = 0.20
SUNFLOWER_NDVI_GREEN = 0.70

# Uncalibrated.
COTTON_NDRE_STRESS = 0.38

# Uncalibrated. NDRE replaces NDVI for nitrogen status once NDVI saturates.
MAIZE_NDVI_VEGETATIVE_MIN = 0.40
MAIZE_NDVI_GRAIN_FILL_MIN = 0.60
MAIZE_NDVI_SATURATION = 0.85
MAIZE_NDRE_NITROGEN_RISK = 0.50
MAIZE_NDMI_SILKING_MIN = 0.15
