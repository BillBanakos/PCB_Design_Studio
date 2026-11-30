"""
Ch. 5 — Predict → Reveal: PCB Misconception Buster.

Students predict which of 4 plots (A–D) is physically correct BEFORE looking.
Every wrong choice represents a real, famous PCB engineering misconception!
"""

import random
import numpy as np
from PySide6.QtWidgets import QPushButton, QHBoxLayout, QWidget, QLabel

from ..core.mpl_canvas import MplCanvas, ModulePage, combo, button
from ..core import theme, discontinuities as D, wave_1d as W1
from ..core.i18n import tr


def _sc_return_current(rng):
    x = np.linspace(-6, 6, 200)
    h = 0.5
    good = (x, 1.0 / (1.0 + (x / h) ** 2), "x (mm)", "J_ret")
    flat = (x, np.full_like(x, 0.45), "x (mm)", "J_ret")
    shifted = (x, 1.0 / (1.0 + ((x - 3.5) / h) ** 2), "x (mm)", "J_ret")
    inverted = (x, 1.0 - 0.85 / (1.0 + (x / h) ** 2), "x (mm)", "J_ret")
    opts = [
        (good, ""),
        (flat, tr("Ομοιόμορφη κατανομή ισχύει μόνο σε DC — στα 1 GHz κυριαρχεί η αυτεπαγωγή L!",
                  "Uniform spreading happens at DC — at 1 GHz loop inductance dominates!")),
        (shifted, tr("Το ρεύμα επιστροφής δεν μετατοπίζεται πλευρικά από μόνο του — αγκαλιάζει ακριβώς κάτω από τη γραμμή!",
                     "Return current doesn't drift off-center — it locks directly beneath the trace!")),
        (inverted, tr("Δεν υπάρχει «τρύπα» κάτω από τη γραμμή — εκεί ακριβώς είναι το μέγιστο!",
                      "There is no null under the trace — that is the exact peak of return current!")),
    ]
    text = tr("Γραμμή μικροταινίας (x = 0, h = 0.5 mm) μεταφέρει σήμα 1 GHz πάνω από συνεχές GND. "
              "Ποια είναι η εγκάρσια κατανομή του ρεύματος επιστροφής J_ret(x) στο επίπεδο γείωσης;",
              "A microstrip trace (at x = 0, h = 0.5 mm) carries a 1 GHz signal above a solid GND plane. "
              "Which plot shows the lateral return current density J_ret(x) in the ground plane?")
    expl = tr("Σε υψηλές συχνότητες το ρεύμα επιστροφής ελαχιστοποιεί την αυτεπαγωγή βρόχου ⇒ "
              "J_ret(x) ∝ 1 / [1 + (x/h)²], με κορυφή ακριβώς κάτω από τη γραμμή (x = 0).",
              "At high frequency return current minimizes loop inductance ⇒ J_ret(x) ∝ 1 / [1 + (x/h)²], "
              "peaking sharply directly beneath the trace at x = 0.")
    return text, opts, expl


def _sc_tdr_pad(rng):
    sections_c = [{"kind": "line", "Z0": 50, "len_mm": 25, "er_eff": 3.2},
                  {"kind": "shunt_C", "C_pF": 1.0},
                  {"kind": "line", "Z0": 50, "len_mm": 35, "er_eff": 3.2}]
    sections_l = [{"kind": "line", "Z0": 50, "len_mm": 25, "er_eff": 3.2},
                  {"kind": "series_L", "L_nH": 2.5},
                  {"kind": "line", "Z0": 50, "len_mm": 35, "er_eff": 3.2}]
    sections_step = [{"kind": "line", "Z0": 50, "len_mm": 25, "er_eff": 3.2},
                     {"kind": "line", "Z0": 75, "len_mm": 35, "er_eff": 3.2}]
    _, d, _, zc, _, _, _ = W1.compute_tdr(sections_c, tr_ps=50, er_ref=3.2)
    _, _, _, zl, _, _, _ = W1.compute_tdr(sections_l, tr_ps=50, er_ref=3.2)
    _, _, _, zs, _, _, _ = W1.compute_tdr(sections_step, tr_ps=50, er_ref=3.2)
    m = (d >= 0) & (d <= 60)
    opts = [
        ((d[m], zc[m], "x (mm)", "Z (Ω)"), ""),
        ((d[m], zl[m], "x (mm)", "Z (Ω)"), tr("Αυτή είναι επαγωγική αιχμή (π.χ. σχισμή GND ή μακρύ lead)!",
                                               "That is an inductive spike (e.g., split GND or series L)!")),
        ((d[m], zs[m], "x (mm)", "Z (Ω)"), tr("Αυτό είναι μόνιμο βήμα εμπέδησης (50 → 75 Ω), όχι τοπικό pad!",
                                               "That is a permanent impedance step (50 → 75 Ω), not a localized pad!")),
        ((d[m], np.full_like(d[m], 50.0), "x (mm)", "Z (Ω)"), tr("Ένα μεγάλο SMD pad 1 pF φαίνεται καθαρά στο TDR με t_r = 50 ps!",
                                                                  "A 1 pF SMD pad is clearly visible on a 50 ps TDR!")),
    ]
    text = tr("Γραμμή 50 Ω περνά από ένα μεγάλο SMD pad με πλεονάζουσα χωρητικότητα C_pad = 1 pF στο x = 25 mm. "
              "Ποια κυματομορφή TDR Z(x) θα δείξει ο παλμογράφος;",
              "A 50 Ω trace passes an oversized SMD pad with excess shunt capacitance C_pad = 1 pF at x = 25 mm. "
              "Which TDR impedance curve Z(x) will the oscilloscope display?")
    expl = tr("Πλεονάζουσα χωρητικότητα C ⇒ τοπικά χαμηλότερη εμπέδηση Z = √(L/C) ⇒ αρνητική ΒΥΘΙΣΗ κάτω από 50 Ω!",
              "Excess shunt capacitance C lowers local impedance Z = √(L/C) ⇒ a downward DIP below 50 Ω!")
    return text, opts, expl


def _sc_via_stub(rng):
    f = np.linspace(0.5, 22, 250)
    v_bad = D.via_model(f * 1e9, board_h_mm=2.0, sig_exit_mm=0.35, er=4.0, backdrill_mm=0.0)
    v_good = D.via_model(f * 1e9, board_h_mm=2.0, sig_exit_mm=0.35, er=4.0, backdrill_mm=1.60)
    s21_bad = 20 * np.log10(np.maximum(np.abs(v_bad["S21"]), 1e-4))
    s21_good = 20 * np.log10(np.maximum(np.abs(v_good["S21"]), 1e-4))
    s21_lin = -0.5 * f
    s21_hp = -25 * np.exp(-f / 3.0)
    opts = [
        ((f, s21_bad, "f (GHz)", "S₂₁ (dB)"), ""),
        ((f, s21_good, "f (GHz)", "S₂₁ (dB)"), tr("Αυτό συμβαίνει μόνο ΜΕΤΑ από backdrilling!",
                                                   "That flat response only happens AFTER backdrilling!")),
        ((f, s21_lin, "f (GHz)", "S₂₁ (dB)"), tr("Ομαλή κλίση δίνουν οι απώλειες υποστρώματος — το stub φτιάχνει οξύ notch!",
                                                  "Smooth slope is laminate loss — a via stub creates a sharp resonant notch!")),
        ((f, s21_hp, "f (GHz)", "S₂₁ (dB)"), tr("Ένα via δεν κόβει το DC — περνάει κανονικά το DC!",
                                                 "A copper via passes DC freely — it is not a high-pass filter!")),
    ]
    text = tr("Through-hole via σε πλακέτα 2.0 mm (εr=4) βγαίνει σε βάθος 0.35 mm, αφήνοντας αχρησιμοποίητο stub 1.65 mm. "
              "Ποια είναι η απόκριση |S₂₁(f)|;",
              "A through-hole via in a 2.0 mm board (εr=4) exits at 0.35 mm, leaving an unused 1.65 mm stub. "
              "Which curve is its transmission response |S₂₁(f)|?")
    expl = tr("Το ανοιχτό stub μήκους 1.65 mm γίνεται βραχυκύκλωμα λ/4 στα f = c/(4·1.65mm·√4) ≈ 22.7 GHz (βαθύ notch)!",
              "The 1.65 mm open stub acts as a λ/4 short-circuit notch near f = c/(4·1.65mm·√4) ≈ 22.7 GHz!")
    return text, opts, expl


def _sc_fext_stripline(rng):
    xt_ms = D.crosstalk_analysis(0.4, 0.4, 0.3, 4.2, topology="microstrip")
    xt_sl = D.crosstalk_analysis(0.4, 0.4, 0.3, 4.2, topology="stripline")
    t = xt_sl["t_ns"]
    opts = [
        ((t, xt_sl["v_fext"] * 100, "t (ns)", "FEXT (%)"), ""),
        ((t, xt_ms["v_fext"] * 100, "t (ns)", "FEXT (%)"), tr("Αυτός ο αρνητικός παλμός είναι Microstrip (ε_even ≠ ε_odd)!",
                                                               "That negative FEXT spike happens in Microstrip (ε_even ≠ ε_odd)!")),
        ((t, xt_sl["v_next"] * 100, "t (ns)", "FEXT (%)"), tr("Αυτό είναι το NEXT (ορθογώνιος παλμός πλάτους 2·td), όχι FEXT!",
                                                               "That plateau of duration 2·td is NEXT, not FEXT!")),
        ((t, -xt_ms["v_fext"] * 100, "t (ns)", "FEXT (%)"), tr("Σε καθαρό Stripline δεν υπάρχει θετικός παλμός — μηδενίζεται!",
                                                                "In homogeneous Stripline FEXT cancels to zero!")),
    ]
    text = tr("Δύο συζευγμένες γραμμές σε καθαρό Stripline (ομοιογενές διηλεκτρικό ανάμεσα σε 2 GND planes). "
              "Ποια είναι η κυματομορφή FEXT (far-end crosstalk) στη γραμμή Victim;",
              "Two coupled traces run inside a homogeneous Stripline (sandwiched between two GND planes). "
              "Which waveform shows the Far-End Crosstalk (FEXT) on the Victim line?")
    expl = tr("Στο Stripline ισχύει v_even = v_odd (C_m/C = L_m/L) ⇒ η χωρητική και η επαγωγική σύζευξη "
              "αλληλοαναιρούνται στο μακρινό άκρο ⇒ FEXT = 0!",
              "In homogeneous Stripline, v_even = v_odd (C_m/C = L_m/L) ⇒ capacitive and inductive coupling "
              "cancel out at the far end ⇒ FEXT = 0!")
    return text, opts, expl


def _sc_decoupling_srf(rng):
    f = np.logspace(5, 9, 250)
    r_bad = D.pdn_impedance(f, [{"C_nF": 100, "ESR_mohm": 20, "ESL_nH": 0.45, "qty": 1}], trace_len_mm=12.0, via_h_mm=1.0)
    z_ideal = 1.0 / (2 * np.pi * f * 100e-9)
    z_flat = np.full_like(f, 0.2)
    z_ind = 2 * np.pi * f * 8e-9
    fm = np.log10(f * 1e-6)
    opts = [
        ((fm, np.log10(np.abs(r_bad["Z_tot"])), "log10 f(MHz)", "log10 |Z|"), ""),
        ((fm, np.log10(z_ideal), "log10 f(MHz)", "log10 |Z|"), tr("Ιδανικός πυκνωτής χωρίς ESL/L_mount δεν υπάρχει σε PCB!",
                                                                   "An ideal capacitor with zero loop inductance doesn't exist on a PCB!")),
        ((fm, np.log10(z_flat), "log10 f(MHz)", "log10 |Z|"), tr("Μόνο καθαρή ωμική αντίσταση έχει επίπεδη εμπέδηση!",
                                                                  "Only a pure resistor has flat impedance vs frequency!")),
        ((fm, np.log10(z_ind), "log10 f(MHz)", "log10 |Z|"), tr("Σε χαμηλές συχνότητες κυριαρχεί η 1/(ωC), όχι το πηνίο!",
                                                                "At low frequency 1/(ωC) dominates before SRF!")),
    ]
    text = tr("Ένας πυκνωτής αποσύζευξης 100 nF τοποθετείται 12 mm μακριά από το IC σε PCB. "
              "Πώς μοιάζει το log|Z(f)| του από 0.1 MHz έως 1 GHz;",
              "A 100 nF decoupling capacitor is placed 12 mm away from an IC on a PCB. "
              "What does its log|Z(f)| curve look like from 0.1 MHz to 1 GHz?")
    expl = tr("Σχήμα «V»: κάτω από την SRF (~5 MHz λόγω L_mount!) λειτουργεί ως πυκνωτής, και ΠΑΝΩ από την SRF "
              "ανεβαίνει ως πηνίο ωL!",
              "Classic 'V' shape: capacitive below SRF (~5 MHz due to long loop L_mount!), then rises inductively as ωL above SRF!")
    return text, opts, expl


SCENARIOS = [
    ("Ρεύμα επιστροφής 1 GHz", "1 GHz Return Current", _sc_return_current),
    ("TDR σε χωρητικό Pad", "TDR of Capacitive Pad", _sc_tdr_pad),
    ("Via Stub Resonance", "Via Stub Resonance", _sc_via_stub),
    ("FEXT σε Stripline", "Stripline FEXT", _sc_fext_stripline),
    ("Πυκνωτής αποσύζευξης & SRF", "Decoupling Cap & SRF", _sc_decoupling_srf),
]


class PredictRevealPage(ModulePage):
    TITLE = ("Κεφ. 5 · Πρόβλεψη → Αποκάλυψη (Κατάρριψη Μύθων PCB)",
             "Ch. 5 · Predict → Reveal (PCB Misconception Buster)")
    SUBTITLE = ("Πρώτα πρόβλεψε το σωστό γράφημα (A–D), μετά αποκάλυψε τη φυσική! "
                "Κάθε λάθος επιλογή αντιστοιχεί σε μια πραγματική, συχνή παρανόηση σχεδίασης PCB.",
                "Predict the physically correct plot (A–D) BEFORE revealing! "
                "Every wrong option targets a real-world PCB design misconception.")

    def build_controls(self, form):
        self.kind = combo(form, tr("Θέμα:", "Topic:"), [tr("Τυχαίο", "Random")] + [tr(a, b) for a, b, _ in SCENARIOS])
        button(form, tr("➜ Νέο σενάριο", "➜ New scenario"), self._new)
        self.score = theme.readout_label()
        form.addRow(self.score)
        self.expl = theme.readout_label()
        form.addRow(self.expl)
        self.n_ok = self.n_all = 0

    def build_canvas(self):
        self.prompt = QLabel()
        self.prompt.setWordWrap(True)
        self.prompt.setStyleSheet(f"font-size:14px; color:{theme.TEXT}; padding:6px;")
        self.canvas_container.addWidget(self.prompt)
        self.canvas = MplCanvas(nrows=2, ncols=2, figsize=(9.0, 6.2))
        self.canvas_container.addWidget(self.canvas, stretch=1)
        row = QWidget()
        lay = QHBoxLayout(row)
        lay.setContentsMargins(0, 0, 0, 0)
        for k, L in enumerate("ABCD"):
            b = QPushButton(L)
            b.clicked.connect(lambda _=False, i=k: self._answer(i))
            lay.addWidget(b)
        self.canvas_container.addWidget(row)
        self._new()

    def _new(self):
        rng = random.Random()
        k = self.kind.currentIndex()
        fn = rng.choice(SCENARIOS)[2] if k == 0 else SCENARIOS[k - 1][2]
        text, opts, expl = fn(rng)
        order = list(range(4))
        rng.shuffle(order)
        self.opts = [opts[i] for i in order]
        self.correct = order.index(0)
        self.explanation = expl
        self.answered = False
        self.prompt.setText("<b>" + tr("Πρόβλεψη:", "Predict:") + "</b> " + text)
        self.expl.setText(tr("Διάλεξε A–D.", "Pick A–D."))
        self._draw()

    def _draw(self, chosen=None):
        for i, ax in enumerate(self.canvas.axes):
            ax.clear()
            (x, y, xl, yl), _ = self.opts[i]
            col = theme.ACCENT4
            if self.answered:
                col = theme.GOOD if i == self.correct else (theme.DANGER if i == chosen else theme.TEXT_DIM)
            ax.plot(x, y, color=col, lw=2.3)
            ax.set_title("ABCD"[i], color=col, fontsize=11, fontweight="bold")
            ax.set_xlabel(xl, fontsize=8)
            ax.set_ylabel(yl, fontsize=8)
            ax.grid(color=theme.GRID, alpha=0.25)
        self.canvas.refresh()

    def _answer(self, i):
        if self.answered:
            return
        self.answered = True
        self.n_all += 1
        ok = (i == self.correct)
        self.n_ok += int(ok)
        msg = (f"<span style='color:{theme.GOOD}'><b>✓ {tr('Σωστό!', 'Correct!')}</b></span><br>" if ok else
               f"<span style='color:{theme.DANGER}'><b>✗ {tr('Όχι', 'No')} — {tr('σωστό το', 'correct is')} "
               f"{'ABCD'[self.correct]}</b></span><br><i>{self.opts[i][1]}</i><br>")
        self.expl.setText(msg + self.explanation)
        self.score.setText(f"<b>{tr('Σκορ', 'Score')}:</b> {self.n_ok} / {self.n_all}")
        self._draw(chosen=i)

    def update_plot(self):
        pass
