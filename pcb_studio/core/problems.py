"""
core/problems.py — Parameterized RF PCB & Signal Integrity problem generator
with step-by-step LaTeX solutions, answer verification, and Moodle XML / GIFT export.
"""

import html
import random
import numpy as np

from .substrates import C0, SUBSTRATES
from . import transmission_lines as TL
from . import discontinuities as D
from .i18n import tr


def _p_microstrip_z0(rng):
    sub = rng.choice(SUBSTRATES[:6])
    h = rng.choice(sub.h_options_mm)
    W = round(TL.synthesize_microstrip_width(rng.choice([40, 50, 60, 75]), h, sub.er), 2)
    st = TL.microstrip_static(W, h, sub.er, t_mm=0.035)
    ans = st["Z0"]
    q = tr(
        f"Μικροταινία σε {sub.name} (εr = {sub.er:.2f}, h = {h:.3f} mm) με πλάτος W = {W:.2f} mm (1 oz Cu). "
        f"Υπολογίστε τη χαρακτηριστική εμπέδηση Z₀ (Ω).",
        f"A microstrip on {sub.name} (εr = {sub.er:.2f}, h = {h:.3f} mm) has width W = {W:.2f} mm (1 oz Cu). "
        f"Find its characteristic impedance Z₀ (Ω).",
    )
    steps = [
        (tr("Λόγος πλάτους/ύψους", "Width-to-height ratio"), f"u = W/h = {W:.2f}/{h:.3f} = {W/h:.3f}"),
        (tr("Ενεργός ε_eff (Hammerstad–Jensen)", "Effective ε_eff (Hammerstad–Jensen)"), f"ε_eff = {st['er_eff']:.3f}"),
        (tr("Ταχύτητα φάσης", "Phase velocity"), f"v_p = c / √ε_eff = {st['vp']/1e8:.3f} × 10⁸ m/s"),
        (tr("Χαρακτηριστική εμπέδηση", "Characteristic impedance"), f"Z₀ = {ans:.2f} Ω"),
    ]
    return dict(chapter="2", question=q, answer=ans, unit="Ω", tol_pct=4.0, steps=steps)


def _p_guided_wavelength(rng):
    sub = rng.choice(SUBSTRATES[:7])
    f_ghz = rng.choice([2.45, 5.8, 10.0, 15.0, 24.0])
    h = sub.h_default_mm
    W50 = TL.synthesize_microstrip_width(50.0, h, sub.er)
    st = TL.microstrip_static(W50, h, sub.er)
    lam_g_mm = (st["vp"] / (f_ghz * 1e9)) * 1e3
    ans = 0.25 * lam_g_mm
    q = tr(
        f"Γραμμή μικροταινίας 50 Ω σε {sub.name} (εr = {sub.er:.2f}, h = {h:.3f} mm, ε_eff ≈ {st['er_eff']:.2f}) "
        f"στα f = {f_ghz:.2f} GHz. Ποιο είναι το φυσικό μήκος ενός λg/4 μετασχηματιστή (mm);",
        f"A 50 Ω microstrip on {sub.name} (εr = {sub.er:.2f}, h = {h:.3f} mm, ε_eff ≈ {st['er_eff']:.2f}) "
        f"operates at f = {f_ghz:.2f} GHz. What is the physical length of a λg/4 transformer (mm)?",
    )
    steps = [
        (tr("Μήκος κύματος στο κενό", "Free-space wavelength"), f"λ₀ = c/f = {C0/(f_ghz*1e9)*1e3:.2f} mm"),
        (tr("Οδηγούμενο μήκος κύματος", "Guided wavelength"), f"λg = λ₀ / √ε_eff = {lam_g_mm:.2f} mm"),
        (tr("Τέταρτο μήκους κύματος", "Quarter-wave length"), f"L = λg / 4 = {ans:.2f} mm"),
    ]
    return dict(chapter="1", question=q, answer=ans, unit="mm", tol_pct=3.0, steps=steps)


def _p_skin_depth(rng):
    f_mhz = rng.choice([10, 50, 100, 500, 1000, 2450, 10000])
    d_um = float(TL.skin_depth(f_mhz * 1e6) * 1e6)
    q = tr(
        f"Υπολογίστε το επιδερμικό βάθος δ (μm) σε χαλκό (σ = 5.8×10⁷ S/m) στη συχνότητα f = {f_mhz} MHz.",
        f"Calculate the skin depth δ (μm) in copper (σ = 5.8×10⁷ S/m) at f = {f_mhz} MHz.",
    )
    steps = [
        (tr("Τύπος επιδερμικού βάθους", "Skin depth formula"), "δ = 1 / √(π f μ₀ σ)"),
        (tr("Αντικατάσταση", "Substitution"), f"f = {f_mhz} MHz, σ = 5.8×10⁷ S/m"),
        (tr("Αποτέλεσμα", "Result"), f"δ = {d_um:.2f} μm"),
    ]
    return dict(chapter="1", question=q, answer=d_um, unit="μm", tol_pct=3.0, steps=steps)


def _p_via_stub(rng):
    er = rng.choice([3.66, 4.2, 4.4, 3.4])
    stub_mm = rng.choice([0.8, 1.0, 1.2, 1.5, 2.0])
    f_notch_ghz = C0 / (4.0 * stub_mm * 1e-3 * np.sqrt(er)) * 1e-9
    q = tr(
        f"Ένα through-hole via αφήνει αχρησιμοποίητο stub μήκους L_stub = {stub_mm:.1f} mm μέσα σε υπόστρωμα με εr = {er:.2f}. "
        f"Σε ποια συχνότητα (GHz) θα εμφανιστεί το πρώτο καταστροφικό λ/4 notch στο S₂₁;",
        f"A through-hole via leaves an unused stub of length L_stub = {stub_mm:.1f} mm in a board with εr = {er:.2f}. "
        f"At what frequency (GHz) does the first destructive λ/4 notch occur in S₂₁?",
    )
    steps = [
        (tr("Συνθήκη λ/4 ανοιχτού stub", "Open λ/4 stub resonance"), "f_notch = c / (4 · L_stub · √εr)"),
        (tr("Υπολογισμός", "Calculation"), f"f_notch = 3×10⁸ / (4 × {stub_mm:.1f}×10⁻³ × √{er:.2f})"),
        (tr("Συχνότητα παγίδας", "Notch frequency"), f"f_notch = {f_notch_ghz:.2f} GHz"),
    ]
    return dict(chapter="3", question=q, answer=f_notch_ghz, unit="GHz", tol_pct=3.0, steps=steps)


def _p_reflection_tdr(rng):
    Z0 = 50.0
    Z2 = rng.choice([25.0, 35.0, 75.0, 100.0])
    gamma = (Z2 - Z0) / (Z2 + Z0)
    rl_db = -20.0 * np.log10(abs(gamma))
    q = tr(
        f"Γραμμή PCB 50 Ω συνδέεται απότομα με τμήμα εμπέδησης Z₂ = {Z2:.0f} Ω (σφάλμα πλάτους). "
        f"Ποια είναι η απώλεια επιστροφής Return Loss = −20log₁₀|Γ| (dB);",
        f"A 50 Ω PCB trace abruptly steps into a Z₂ = {Z2:.0f} Ω section (wrong trace width). "
        f"What is the Return Loss = −20log₁₀|Γ| (dB)?",
    )
    steps = [
        (tr("Συντελεστής ανάκλασης", "Reflection coefficient"), f"Γ = (Z₂ − Z₀)/(Z₂ + Z₀) = ({Z2:.0f}−50)/({Z2:.0f}+50) = {gamma:+.3f}"),
        (tr("Return Loss", "Return Loss"), f"RL = −20 log₁₀|{gamma:.3f}| = {rl_db:.2f} dB"),
    ]
    return dict(chapter="3", question=q, answer=rl_db, unit="dB", tol_pct=3.0, steps=steps)


def _p_miter_bend(rng):
    W = rng.choice([0.5, 1.0, 1.5, 2.0, 3.0])
    h = rng.choice([0.508, 0.8, 1.6])
    M = D.optimal_miter_fraction(W, h) * 100.0
    q = tr(
        f"Μικροταινία με W = {W:.2f} mm και h = {h:.3f} mm κάνει γωνία 90°. "
        f"Ποιο είναι το βέλτιστο ποσοστό κοπής (miter M%) κατά Douville–James;",
        f"A microstrip with W = {W:.2f} mm and h = {h:.3f} mm makes a 90° bend. "
        f"What is the optimal Douville–James miter percentage M (%)?",
    )
    steps = [
        (tr("Τύπος Douville–James", "Douville–James formula"), "M(%) = 52 + 65 · exp(−1.35 · W/h)"),
        (tr("Λόγος W/h", "W/h ratio"), f"W/h = {W/h:.3f}"),
        (tr("Βέλτιστο miter", "Optimal miter"), f"M = {M:.1f} %"),
    ]
    return dict(chapter="3", question=q, answer=M, unit="%", tol_pct=3.0, steps=steps)


def _p_diff_skew(rng):
    skew_ps = rng.choice([25, 40, 50, 80, 100])
    # First frequency where |Scd21| = |sin(π f Δt)| = 1 (100% differential -> common mode!)
    f_max_ghz = 1.0 / (2.0 * skew_ps * 1e-12) * 1e-9
    q = tr(
        f"Διαφορικό ζεύγος PCB έχει ενδοζευγική ασυμμετρία (intra-pair skew) Δt = {skew_ps} ps. "
        f"Σε ποια συχνότητα (GHz) το διαφορικό σήμα μετατρέπεται 100% σε common-mode EMI (|S_cd21| = 1);",
        f"A PCB differential pair has intra-pair skew Δt = {skew_ps} ps. "
        f"At what frequency (GHz) does the differential signal convert 100% into common-mode EMI (|S_cd21| = 1)?",
    )
    steps = [
        (tr("Μετατροπή τρόπου", "Mode conversion"), "|S_cd21(f)| = |sin(π · f · Δt)| = 1  ⇒  f = 1 / (2·Δt)"),
        (tr("Υπολογισμός", "Calculation"), f"f = 1 / (2 × {skew_ps} ps) = {f_max_ghz:.2f} GHz"),
    ]
    return dict(chapter="3", question=q, answer=f_max_ghz, unit="GHz", tol_pct=3.0, steps=steps)


GENERATORS = [
    ("1", _p_guided_wavelength),
    ("1", _p_skin_depth),
    ("2", _p_microstrip_z0),
    ("3", _p_via_stub),
    ("3", _p_reflection_tdr),
    ("3", _p_miter_bend),
    ("3", _p_diff_skew),
]


def generate(chapter="all", seed=None):
    rng = random.Random(seed)
    pool = [fn for ch, fn in GENERATORS if chapter == "all" or ch == str(chapter)]
    if not pool:
        pool = [fn for _, fn in GENERATORS]
    return rng.choice(pool)(rng)


def check_answer(prob, user_text):
    try:
        val = float(str(user_text).replace(",", ".").strip().split()[0])
    except Exception:
        return False, None
    ans = prob["answer"]
    tol = max(abs(ans) * prob["tol_pct"] / 100.0, 1e-3)
    return abs(val - ans) <= tol, val


def export_moodle_xml(problems):
    """Export a list of problems to Moodle XML numerical quiz format."""
    parts = ['<?xml version="1.0" encoding="UTF-8"?>', "<quiz>"]
    for i, p in enumerate(problems, 1):
        tol = max(abs(p["answer"]) * p["tol_pct"] / 100.0, 1e-3)
        fb = "<br>".join(f"<b>{html.escape(k)}:</b> {html.escape(v)}" for k, v in p["steps"])
        parts.append(
            f'<question type="numerical">'
            f'<name><text>PCB RF Q{i}</text></name>'
            f'<questiontext format="html"><text><![CDATA[{p["question"]}]]></text></questiontext>'
            f'<generalfeedback format="html"><text><![CDATA[{fb}]]></text></generalfeedback>'
            f'<answer fraction="100"><text>{p["answer"]:.4g}</text><tolerance>{tol:.4g}</tolerance></answer>'
            f'</question>'
        )
    parts.append("</quiz>")
    return "\n".join(parts)


def export_gift(problems):
    """Export a list of problems to Moodle/eClass GIFT format."""
    out = []
    for i, p in enumerate(problems, 1):
        tol = max(abs(p["answer"]) * p["tol_pct"] / 100.0, 1e-3)
        q = p["question"].replace("{", "\\{").replace("}", "\\}")
        out.append(f"::PCB RF Q{i}::{q} {{#{p['answer']:.4g}:{tol:.4g}}}")
    return "\n\n".join(out)
