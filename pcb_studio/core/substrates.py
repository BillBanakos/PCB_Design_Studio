"""
core/substrates.py — Real-world RF & high-speed digital PCB substrate database.

Includes dielectric constant ε_r (design), loss tangent tanδ (@10 GHz),
typical thicknesses, glass-weave skew propensity, thermal conductivity,
and copper cladding / surface roughness presets.
"""

from dataclasses import dataclass

C0 = 299_792_458.0          # m/s
MU0 = 4.0e-7 * 3.141592653589793
EPS0 = 1.0 / (MU0 * C0 * C0)
SIGMA_CU = 5.8e7            # S/m (annealed copper)


@dataclass(frozen=True)
class Substrate:
    key: str
    name: str
    category: str
    er: float               # Design relative permittivity (typical @ 10 GHz)
    tand: float             # Dissipation factor tan(delta)
    h_default_mm: float     # Common dielectric height (mm)
    h_options_mm: tuple     # Standard thicknesses (mm)
    k_thermal: float        # Thermal conductivity W/(m·K)
    weave_skew_ps_cm: float # Typical fiber-weave skew (ps/cm)
    color: str              # Hex color for visual stackup diagrams
    note_el: str
    note_en: str


SUBSTRATES = [
    Substrate(
        key="fr4",
        name="FR-4 (Standard Tg150)",
        category="Economy / Digital",
        er=4.40, tand=0.0200, h_default_mm=1.60, h_options_mm=(0.20, 0.80, 1.60),
        k_thermal=0.30, weave_skew_ps_cm=4.5, color="#23533a",
        note_el="Φθηνό και πανταχού παρόν, αλλά υψηλές διηλεκτρικές απώλειες και διασπορά πάνω από ~2–3 GHz.",
        note_en="Cheap and ubiquitous, but high dielectric loss and strong dispersion above ~2–3 GHz.",
    ),
    Substrate(
        key="fr408hr",
        name="Isola FR-408HR",
        category="High-Speed Digital",
        er=3.68, tand=0.0092, h_default_mm=0.20, h_options_mm=(0.10, 0.20, 0.80, 1.50),
        k_thermal=0.40, weave_skew_ps_cm=2.2, color="#2d6649",
        note_el="Χαμηλότερες απώλειες από FR-4, δημοφιλές για PCIe, DDR και πλακέτες 5–10 Gbps.",
        note_en="Lower loss than FR-4; popular for PCIe, DDR, and 5–10 Gbps high-speed boards.",
    ),
    Substrate(
        key="megtron6",
        name="Panasonic Megtron 6",
        category="Ultra-Low-Loss Digital",
        er=3.40, tand=0.0020, h_default_mm=0.15, h_options_mm=(0.10, 0.15, 0.50),
        k_thermal=0.45, weave_skew_ps_cm=1.0, color="#265466",
        note_el="Κορυφαίο υλικό backplanes & 25–56 Gbps SerDes με ελάχιστη διασπορά.",
        note_en="Top-tier material for 25–56 Gbps SerDes backplanes with minimal dispersion.",
    ),
    Substrate(
        key="ro4350b",
        name="Rogers RO4350B",
        category="RF Workhorse",
        er=3.66, tand=0.0037, h_default_mm=0.508, h_options_mm=(0.254, 0.508, 0.762, 1.524),
        k_thermal=0.69, weave_skew_ps_cm=0.8, color="#3a5166",
        note_el="Το «άλογο εργασίας» των RF PCBs (2.4–24 GHz): σταθερή εr = 3.66 (design), επεξεργασία τύπου FR-4.",
        note_en="The RF PCB workhorse (2.4–24 GHz): tight εr = 3.66 (design) with FR-4-like fabrication.",
    ),
    Substrate(
        key="ro4003c",
        name="Rogers RO4003C",
        category="Low-Loss RF",
        er=3.55, tand=0.0027, h_default_mm=0.508, h_options_mm=(0.203, 0.508, 0.813, 1.524),
        k_thermal=0.71, weave_skew_ps_cm=0.7, color="#425c73",
        note_el="Ακόμα χαμηλότερες απώλειες από RO4350B (χωρίς επιβραδυντικά φλόγας), ιδανικό για φίλτρα/κεραίες.",
        note_en="Even lower loss than RO4350B (non-brominated), ideal for microstrip filters & antennas.",
    ),
    Substrate(
        key="rt5880",
        name="Rogers RT/duroid 5880",
        category="mmWave / PTFE",
        er=2.20, tand=0.0009, h_default_mm=0.254, h_options_mm=(0.127, 0.254, 0.508, 0.787),
        k_thermal=0.20, weave_skew_ps_cm=0.2, color="#2e4d5c",
        note_el="Χρυσό πρότυπο PTFE για mmWave (24–77 GHz), ραντάρ & δορυφορικά· ελάχιστες απώλειες.",
        note_en="PTFE gold standard for mmWave (24–77 GHz), radar & satcom; ultra-low εr and loss.",
    ),
    Substrate(
        key="ro3010",
        name="Rogers RO3010",
        category="High-εr Compact RF",
        er=11.20, tand=0.0022, h_default_mm=0.635, h_options_mm=(0.254, 0.635, 1.27),
        k_thermal=0.95, weave_skew_ps_cm=0.1, color="#524163",
        note_el="Υψηλή εr (design 11.2, process 10.2): συρρικνώνει το λg κατά >3× για συμπαγή κυκλώματα & κεραίες.",
        note_en="High εr (design 11.2, process 10.2) shrinks guided wavelength λg by >3× for compact RF circuits & patches.",
    ),
    Substrate(
        key="polyimide",
        name="Polyimide / Flex (Kapton)",
        category="Flex PCB",
        er=3.40, tand=0.0040, h_default_mm=0.100, h_options_mm=(0.050, 0.075, 0.100),
        k_thermal=0.16, weave_skew_ps_cm=0.0, color="#735327",
        note_el="Εύκαμπτο φιλμ χωρίς υαλούφασμα (μηδενικό weave skew), πολύ λεπτό ⇒ στενές γραμμές 50 Ω.",
        note_en="Flexible glass-free film (zero weave skew), very thin ⇒ narrow 50 Ω traces.",
    ),
    Substrate(
        key="alumina",
        name="Alumina (Al₂O₃ 99.6%)",
        category="Microwave Hybrid (MIC)",
        er=9.80, tand=0.0002, h_default_mm=0.635, h_options_mm=(0.254, 0.635, 1.00),
        k_thermal=30.0, weave_skew_ps_cm=0.0, color="#6d6f78",
        note_el="Κεραμικό υπόστρωμα για μικροκυματικά MICs με εξαιρετική θερμική αγωγιμότητα και ελάχιστη tanδ.",
        note_en="Ceramic microwave substrate with ultra-low tanδ and high thermal conductivity.",
    ),
]

SUBSTRATE_MAP = {s.key: s for s in SUBSTRATES}

# Copper weight presets (thickness in mm)
COPPER_WEIGHTS = [
    ("0.5 oz (17.5 μm)", 0.0175),
    ("1.0 oz (35.0 μm)", 0.0350),
    ("2.0 oz (70.0 μm)", 0.0700),
]

# Copper surface roughness Rq (RMS, micrometers)
COPPER_ROUGHNESS = [
    ("Ideal smooth (0.0 μm)", 0.0),
    ("Rolled / HVLP (0.4 μm)", 0.4),
    ("RTF / VLP (1.0 μm)", 1.0),
    ("Standard ED copper (2.0 μm)", 2.0),
    ("Coarse ED copper (3.5 μm)", 3.5),
]


def get_substrate(key_or_index):
    if isinstance(key_or_index, int):
        return SUBSTRATES[max(0, min(len(SUBSTRATES) - 1, key_or_index))]
    return SUBSTRATE_MAP.get(key_or_index, SUBSTRATES[0])


def substrate_names():
    return [f"{s.name}  (εr={s.er:.2f}, tanδ={s.tand:.4f})" for s in SUBSTRATES]


# ============================================================================
#  Engineering Units (mm <-> mil) & Real Fab Stackup Presets
# ============================================================================

UNIT_MODE = "mm"   # "mm" | "mil" | "both"
MM_PER_MIL = 0.0254


def set_unit_mode(mode):
    global UNIT_MODE
    UNIT_MODE = mode if mode in ("mm", "mil", "both") else "mm"


def mm_to_mil(mm):
    return float(mm) / MM_PER_MIL


def fmt_len(mm, decimals_mm=2):
    """Format a length in mm according to global UNIT_MODE ('mm', 'mil', or 'both')."""
    mil = mm_to_mil(mm)
    if UNIT_MODE == "mil":
        return f"{mil:.1f} mil"
    if UNIT_MODE == "both":
        return f"{mm:.{decimals_mm}f} mm ({mil:.1f} mil)"
    return f"{mm:.{decimals_mm}f} mm"


# Real-world PCB fab stackups:
# Each entry: dict(key, name, layers=[("L1 Top","SIG",1.0), ...], dielectrics=[(h_mm, er, tand, label), ...])
FAB_STACKUPS = [
    dict(
        key="jlc_4l_7628",
        name="JLCPCB 4-Layer JLC04161H-7628 (1.6 mm)",
        layers=[("L1 Top", "SIG", 1.0), ("L2 GND", "GND", 0.5), ("L3 PWR", "PWR", 0.5), ("L4 Bot", "SIG", 1.0)],
        dielectrics=[(0.2104, 4.40, 0.020, "Prepreg 7628"), (1.065, 4.40, 0.020, "FR-4 Core"), (0.2104, 4.40, 0.020, "Prepreg 7628")],
    ),
    dict(
        key="jlc_4l_3313",
        name="JLCPCB 4-Layer JLC04161H-3313 (RF/50Ω Friendly, 1.6 mm)",
        layers=[("L1 Top", "SIG", 1.0), ("L2 GND", "GND", 0.5), ("L3 GND/PWR", "GND", 0.5), ("L4 Bot", "SIG", 1.0)],
        dielectrics=[(0.0994, 4.05, 0.018, "Prepreg 3313"), (1.265, 4.40, 0.020, "FR-4 Core"), (0.0994, 4.05, 0.018, "Prepreg 3313")],
    ),
    dict(
        key="osh_4l_fr408",
        name="OSH Park 4-Layer FR408HR (1.6 mm)",
        layers=[("L1 Top", "SIG", 1.0), ("L2 GND", "GND", 0.5), ("L3 PWR", "PWR", 0.5), ("L4 Bot", "SIG", 1.0)],
        dielectrics=[(0.170, 3.68, 0.0092, "FR408HR Prepreg"), (1.190, 3.68, 0.0092, "FR408HR Core"), (0.170, 3.68, 0.0092, "FR408HR Prepreg")],
    ),
    dict(
        key="rogers_2l_20mil",
        name="Rogers RO4350B 2-Layer RF (20 mil / 0.508 mm)",
        layers=[("L1 RF Top", "SIG", 1.0), ("L2 Solid GND", "GND", 1.0)],
        dielectrics=[(0.508, 3.66, 0.0037, "RO4350B 20 mil Core")],
    ),
    dict(
        key="bad_4l_sig_sig",
        name="✗ BAD 4-Layer Stackup (SIG-SIG-PWR-GND — Crosstalk Trap!)",
        layers=[("L1 Top", "SIG", 1.0), ("L2 Inner SIG", "SIG", 0.5), ("L3 PWR", "PWR", 0.5), ("L4 GND", "GND", 1.0)],
        dielectrics=[(0.150, 4.40, 0.020, "Thin Prepreg"), (1.150, 4.40, 0.020, "Thick Core!"), (0.150, 4.40, 0.020, "Prepreg")],
    ),
    dict(
        key="rf_6l_hybrid",
        name="6-Layer RF / High-Speed (SIG-GND-SIG-SIG-GND-SIG)",
        layers=[
            ("L1 RF Top", "SIG", 1.0), ("L2 GND", "GND", 0.5),
            ("L3 Stripline", "SIG", 0.5), ("L4 GND", "GND", 0.5),
            ("L5 PWR", "PWR", 0.5), ("L6 Bot", "SIG", 1.0),
        ],
        dielectrics=[
            (0.254, 3.66, 0.0037, "RO4350B 10 mil"), (0.200, 3.68, 0.009, "Prepreg"),
            (0.200, 3.68, 0.009, "Core"), (0.120, 3.68, 0.009, "Tight GND-PWR!"),
            (0.254, 3.66, 0.0037, "RO4350B 10 mil"),
        ],
    ),
    dict(
        key="hs_8l_megtron6",
        name="8-Layer Server / 25G SerDes (Megtron 6)",
        layers=[
            ("L1 Top", "SIG", 1.0), ("L2 GND", "GND", 0.5),
            ("L3 HS-Sig", "SIG", 0.5), ("L4 GND", "GND", 0.5),
            ("L5 PWR", "PWR", 0.5), ("L6 HS-Sig", "SIG", 0.5),
            ("L7 GND", "GND", 0.5), ("L8 Bot", "SIG", 1.0),
        ],
        dielectrics=[
            (0.125, 3.40, 0.0020, "Megtron 6 PP"), (0.150, 3.40, 0.0020, "Core"),
            (0.150, 3.40, 0.0020, "PP"), (0.100, 3.40, 0.0020, "Tight Plane Pair"),
            (0.150, 3.40, 0.0020, "PP"), (0.150, 3.40, 0.0020, "Core"),
            (0.125, 3.40, 0.0020, "Megtron 6 PP"),
        ],
    ),
]
