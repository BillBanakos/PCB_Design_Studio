"""
Ch. 5 — Guided PCB Design Labs (6 auto-checked labs with progressive hints & saved progress).
"""

import numpy as np
from PySide6.QtWidgets import QWidget, QFormLayout
from PySide6.QtCore import QSettings

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, combo, button, fslider, ispin, Debounce
from ..core import theme, substrates as S, transmission_lines as TL, discontinuities as D, matching as M, wave_1d as W1
from ..core.i18n import tr


def _lab_microstrip():
    def evaluate(p, fig):
        W, h = p["W"], p["h"]
        sub_idx = int(round(p["sub"]))
        sub = S.SUBSTRATES[sub_idx]
        st = TL.microstrip_static(W, h, sub.er, t_mm=0.035)
        freqs = np.linspace(0.5e9, 15e9, 200)
        ms = TL.microstrip_dispersive(W, h, sub.er, freqs, tand=sub.tand, rq_um=0.8)
        s21_10 = -float(TL.microstrip_dispersive(W, h, sub.er, 10e9, tand=sub.tand, rq_um=0.8)["alpha_tot_dB_cm"]) * 10.0

        ax = fig.add_subplot(111)
        ax.plot(freqs * 1e-9, -ms["alpha_tot_dB_cm"] * 10.0, color=theme.ACCENT, lw=2.2, label=f"{sub.name} (10 cm)")
        ax.axhline(-2.5, color=theme.ACCENT2, ls="--", lw=1.1, label="Spec: S₂₁ ≥ −2.5 dB @ 10 GHz")
        ax.axvline(10.0, color=theme.TEXT_DIM, ls=":", lw=1.0)
        ax.set_xlabel("f (GHz)")
        ax.set_ylabel("S₂₁ (dB / 10 cm)")
        ax.set_ylim(-12, 1)
        ax.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax, loc="lower left")

        return [
            (f"Z₀ = 50 ± 1.5 Ω  ({st['Z0']:.2f} Ω)", abs(st["Z0"] - 50.0) <= 1.5),
            (f"S₂₁ @ 10 GHz ≥ −2.5 dB  ({s21_10:.2f} dB)", s21_10 >= -2.5),
            (tr("Πρακτικό πλάτος W ∈ [0.3, 2.5] mm", "Practical width W ∈ [0.3, 2.5] mm") + f"  ({W:.2f} mm)", 0.3 <= W <= 2.5),
        ]

    return dict(
        title=tr("1 · Μικροταινία 50 Ω στα 10 GHz", "1 · 50 Ω Microstrip at 10 GHz"),
        goal=tr("Σχεδίασε μικροταινία 50 Ω (±1.5 Ω) μήκους 10 cm με απώλειες ≤ 2.5 dB στα 10 GHz "
                "και πρακτικό πλάτος W ∈ [0.3, 2.5] mm. Διάλεξε κατάλληλο υπόστρωμα (0=FR-4, 3=RO4350B, 5=RT5880).",
                "Design a 10 cm 50 Ω (±1.5 Ω) microstrip with ≤ 2.5 dB loss at 10 GHz and practical width W ∈ [0.3, 2.5] mm. "
                "Pick an RF laminate (0=FR-4, 3=RO4350B, 5=RT5880)."),
        hints=[
            tr("Το FR-4 (0) έχει tanδ=0.02 ⇒ χάνει >6 dB στα 10 GHz! Άλλαξε σε Rogers RO4350B (3) ή RT5880 (5).",
               "FR-4 (0) has tanδ=0.02 ⇒ >6 dB loss at 10 GHz! Switch to Rogers RO4350B (3) or RT5880 (5)."),
            tr("Σε RO4350B με h = 0.51 mm, το 50 Ω πλάτος είναι W ≈ 1.10 mm.",
               "On RO4350B with h = 0.51 mm, 50 Ω width is W ≈ 1.10 mm."),
        ],
        params=[
            ("sub", tr("Υπόστρωμα (0=FR4, 3=RO4350B, 5=RT5880)", "Substrate (0=FR4, 3=RO4350B, 5=RT5880)"), 0, 5, 0, 0, ""),
            ("h", "h", 0.20, 1.60, 0.51, 2, " mm"),
            ("W", "W", 0.15, 3.50, 0.80, 2, " mm"),
        ],
        evaluate=evaluate,
    )


def _lab_crosstalk():
    def evaluate(p, fig):
        S_w, topo_i, g_i = p["Sw"], int(round(p["topo"])), int(round(p["guard"]))
        W50 = TL.synthesize_microstrip_width(50.0, 0.30, 4.2)
        topo = "microstrip" if topo_i == 0 else "stripline"
        guard = ("none", "floating", "stitched")[g_i]
        xt = D.crosstalk_analysis(W50, S_w * W50, 0.30, 4.2, length_mm=70.0, tr_ps=60.0, topology=topo, guard=guard)

        ax = fig.add_subplot(111)
        ax.plot(xt["t_ns"], xt["v_next"] * 100, color=theme.ACCENT2, lw=2.2, label=f"NEXT ({xt['next_peak_pct']:.1f}%)")
        ax.plot(xt["t_ns"], xt["v_fext"] * 100, color=theme.ACCENT3, lw=2.2, label=f"FEXT ({xt['fext_peak_pct']:.1f}%)")
        ax.axhline(3.0, color=theme.GOOD, ls="--", lw=1.0)
        ax.axhline(-3.0, color=theme.GOOD, ls="--", lw=1.0)
        ax.set_xlabel("t (ns)")
        ax.set_ylabel("Noise (%)")
        ax.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax, loc="upper right")

        return [
            (f"NEXT < 3.0%  ({xt['next_peak_pct']:.2f}%)", xt["next_peak_pct"] < 3.0),
            (f"FEXT < 2.5%  ({xt['fext_peak_pct']:.2f}%)", xt["fext_peak_pct"] < 2.5),
            (tr("Όχι αγείωτο (floating) guard", "No floating guard trace"), guard != "floating"),
        ]

    return dict(
        title=tr("2 · Διόρθωση Crosstalk (NEXT & FEXT)", "2 · Fix the Crosstalk Violation"),
        goal=tr("Μείωσε το NEXT κάτω από 3% ΚΑΙ το FEXT κάτω από 2.5% σε ζεύγος μήκους 70 mm (t_r = 60 ps), "
                "χωρίς αγείωτο (floating) guard trace.",
                "Drive NEXT below 3% AND FEXT below 2.5% on a 70 mm coupled bus (t_r = 60 ps), without using a floating guard."),
        hints=[
            tr("Αύξησε το διάκενο S/W ≥ 3.0×W (κανόνας 3W) ή χρησιμοποίησε Stripline (topo=1) για μηδενικό FEXT!",
               "Increase gap S/W ≥ 3.0×W (3W rule) or route as Stripline (topo=1) to cancel FEXT completely!"),
            tr("Ένα γειωμένο via-stitched guard trace (guard=2) μειώνει περαιτέρω το NEXT.",
               "A via-stitched GND guard trace (guard=2) cuts NEXT dramatically."),
        ],
        params=[
            ("Sw", tr("Διάκενο S/W", "Spacing S/W"), 0.5, 4.5, 0.8, 2, "×W"),
            ("topo", tr("0=Microstrip, 1=Stripline", "0=Microstrip, 1=Stripline"), 0, 1, 0, 0, ""),
            ("guard", tr("0=None, 1=Floating, 2=Stitched", "0=None, 1=Floating, 2=Stitched"), 0, 2, 0, 0, ""),
        ],
        evaluate=evaluate,
    )


def _lab_via():
    def evaluate(p, fig):
        bd, ap, rd = p["bd"], p["ap"], p["rd"]
        freqs = np.linspace(0.5e9, 20e9, 300)
        v = D.via_model(freqs, board_h_mm=2.0, sig_exit_mm=0.35, antipad_mm=ap, er=3.8,
                        return_via_dist_mm=rd, backdrill_mm=bd)
        s21_db = 20 * np.log10(np.maximum(np.abs(v["S21"]), 1e-4))
        s11_db = 20 * np.log10(np.maximum(np.abs(v["S11"]), 1e-4))
        m15 = freqs <= 15e9
        min_s21 = float(np.min(s21_db[m15]))
        max_s11 = float(np.max(s11_db[m15]))

        ax = fig.add_subplot(111)
        ax.plot(freqs * 1e-9, s21_db, color=theme.ACCENT, lw=2.2, label="S₂₁ (dB)")
        ax.plot(freqs * 1e-9, s11_db, color=theme.ACCENT3, lw=1.7, ls="--", label="S₁₁ (dB)")
        ax.axhline(-1.5, color=theme.GOOD, ls=":", lw=1.0)
        ax.axvline(15.0, color=theme.ACCENT2, ls="-.", lw=1.0)
        ax.set_xlim(0.5, 20.0)
        ax.set_ylim(-35, 2)
        ax.set_xlabel("f (GHz)")
        ax.set_ylabel("dB")
        ax.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax, loc="lower left")

        return [
            (f"min |S₂₁| (≤15 GHz) ≥ −1.5 dB  ({min_s21:.2f} dB)", min_s21 >= -1.5),
            (f"max |S₁₁| (≤15 GHz) ≤ −12 dB  ({max_s11:.2f} dB)", max_s11 <= -12.0),
            (f"Stub ≤ 0.35 mm  ({v['stub_mm']:.2f} mm)", v["stub_mm"] <= 0.35),
        ]

    return dict(
        title=tr("3 · Εξάλειψη Via Stub Resonance", "3 · Kill the Via Stub Resonance"),
        goal=tr("Ένα via σε πλακέτα 2.0 mm βγαίνει σε βάθος 0.35 mm αφήνοντας stub 1.65 mm! "
                "Ρύθμισε Backdrill, Antipad και Return GND Via για |S₂₁| ≥ −1.5 dB και |S₁₁| ≤ −12 dB έως 15 GHz.",
                "A via on a 2.0 mm board exits at 0.35 mm leaving a 1.65 mm stub! Tune Backdrill, Antipad, "
                "and Return GND Via so |S₂₁| ≥ −1.5 dB and |S₁₁| ≤ −12 dB up to 15 GHz."),
        hints=[
            tr("Κάνε Backdrill ≥ 1.35 mm ώστε το υπόλοιπο stub να πέσει κάτω από 0.3 mm (f_notch > 40 GHz)!",
               "Backdrill ≥ 1.35 mm so the remaining stub drops below 0.3 mm (pushing f_notch > 40 GHz)!"),
            tr("Φέρε το Return GND Via κοντά (≤ 1.0 mm) και άνοιξε το Antipad (~1.1–1.4 mm) για 50 Ω!",
               "Pull the Return GND Via close (≤ 1.0 mm) and open the Antipad (~1.1–1.4 mm) for 50 Ω match!"),
        ],
        params=[
            ("bd", tr("Βάθος Backdrill", "Backdrill depth"), 0.0, 1.60, 0.0, 2, " mm"),
            ("ap", tr("Διάμετρος Antipad", "Antipad diameter"), 0.65, 2.00, 0.75, 2, " mm"),
            ("rd", tr("Απόσταση Return GND Via", "Return GND via dist"), 0.50, 4.50, 3.00, 2, " mm"),
        ],
        evaluate=evaluate,
    )


def _lab_tdr():
    def evaluate(p, fig):
        z2, cp = p["z2"], p["cp"]
        sections = [
            {"kind": "line", "Z0": 50.0, "len_mm": 25.0, "er_eff": 3.0},
            {"kind": "shunt_C", "C_pF": cp},
            {"kind": "line", "Z0": z2, "len_mm": 20.0, "er_eff": 3.0},
            {"kind": "line", "Z0": 50.0, "len_mm": 25.0, "er_eff": 3.0},
        ]
        _, dist_mm, _, Z_tdr, _, _, _ = W1.compute_tdr(sections, tr_ps=50.0, er_ref=3.0)
        m = (dist_mm >= 5) & (dist_mm <= 65)
        zmin, zmax = float(np.min(Z_tdr[m])), float(np.max(Z_tdr[m]))

        ax = fig.add_subplot(111)
        ax.axhspan(45, 55, color=theme.GOOD, alpha=0.12, label="Spec: 45–55 Ω")
        ax.plot(dist_mm[m], Z_tdr[m], color=theme.ACCENT, lw=2.3, label="TDR Z(x)")
        ax.set_ylim(20, 95)
        ax.set_xlabel("x (mm)")
        ax.set_ylabel("TDR Z (Ω)")
        ax.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax, loc="upper right")

        return [
            (f"TDR min ≥ 45 Ω  ({zmin:.1f} Ω)", zmin >= 45.0),
            (f"TDR max ≤ 55 Ω  ({zmax:.1f} Ω)", zmax <= 55.0),
        ]

    return dict(
        title=tr("4 · Ντετέκτιβ TDR (45–55 Ω)", "4 · TDR Detective (45–55 Ω Spec)"),
        goal=tr("Η γραμμή ξεκινά με στένεμα 72 Ω και μεγάλο pad 0.9 pF. Διόρθωσε Z₂ και C_pad (με reference cutout) "
                "ώστε όλο το TDR να μείνει εντός 45–55 Ω!",
                "This trace starts with a 72 Ω neck-down and an oversized 0.9 pF pad. Tune Z₂ and pad C_pad "
                "(by adding a GND void under the pad) to keep the entire TDR inside 45–55 Ω!"),
        hints=[
            tr("Χωρητική βύθιση κάτω από 45 Ω ⇒ μείωσε το C_pad κάτω από 0.25 pF.",
               "Capacitive dip below 45 Ω ⇒ trim C_pad below 0.25 pF."),
            tr("Επαγωγική ανύψωση πάνω από 55 Ω ⇒ φέρε το Z₂ κοντά στα 50 Ω.",
               "High-Z bump above 55 Ω ⇒ bring Z₂ back to ~50 Ω."),
        ],
        params=[
            ("z2", tr("Εμπέδηση Z₂", "Section impedance Z₂"), 25.0, 90.0, 72.0, 1, " Ω"),
            ("cp", tr("Χωρητικότητα C_pad", "Pad capacitance C_pad"), 0.0, 1.50, 0.90, 2, " pF"),
        ],
        evaluate=evaluate,
    )


def _lab_stub_match():
    ZL = 30.0 + 35.0j
    Z0 = 50.0

    def evaluate(p, fig):
        d, l = p["d"], p["l"]
        Zd = M.zin_line(ZL, Z0, 2 * np.pi * d)
        Y_in = 1.0 / Zd + 1j * np.tan(2 * np.pi * l) / Z0
        Zin = 1.0 / Y_in
        G = M.gamma(Zin, Z0)

        ax = fig.add_subplot(111)
        M.smith_grid(ax, color=theme.GRID, text_color=theme.TEXT_DIM)
        ts = np.linspace(0, d, 60)
        p1 = M.gamma(M.zin_line(ZL, Z0, 2 * np.pi * ts), Z0)
        ax.plot(p1.real, p1.imag, color=theme.ACCENT2, lw=2.3)
        gL = M.gamma(ZL, Z0)
        ax.scatter([gL.real], [gL.imag], color=theme.ACCENT3, s=60, zorder=5)
        ax.scatter([G.real], [G.imag], color=theme.ACCENT, s=65, zorder=6)

        return [(f"|Γ| < 0.10  ({abs(G):.3f}, RL={M.return_loss_db(G):.1f} dB)", abs(G) < 0.10)]

    return dict(
        title=tr("5 · Προσαρμογή Open Stub (Smith)", "5 · Open Microstrip Stub Match"),
        goal=tr("Προσάρμοσε Z_L = 30 + j35 Ω σε 50 Ω με ανοιχτό παράλληλο stub μικροταινίας (|Γ| < 0.10). "
                "Πρώτα ρύθμισε το d για να φτάσεις στον κύκλο g=1, μετά το μήκος stub l!",
                "Match Z_L = 30 + j35 Ω to 50 Ω using a shunt open microstrip stub (|Γ| < 0.10). "
                "First slide distance d onto the g=1 circle, then tune open stub length l!"),
        hints=[
            tr("Μία λύση βρίσκεται κοντά στο d ≈ 0.08–0.12 λg ή d ≈ 0.30–0.34 λg.",
               "A solution sits near d ≈ 0.08–0.12 λg or d ≈ 0.30–0.34 λg."),
            tr("Αφού το κίτρινο τόξο φτάσει τον κύκλο g=1, ρύθμισε το l μέχρι η κυανή κουκκίδα να χτυπήσει το κέντρο!",
               "Once the amber arc lands on g=1, sweep stub length l until the cyan dot hits the center!"),
        ],
        params=[
            ("d", tr("Απόσταση d", "Distance d"), 0.0, 0.50, 0.02, 3, " λg"),
            ("l", tr("Μήκος open stub l", "Open stub length l"), 0.0, 0.50, 0.02, 3, " λg"),
        ],
        evaluate=evaluate,
    )


def _lab_pdn():
    def evaluate(p, fig):
        tl, n100, n1 = p["tl"], int(round(p["n100"])), int(round(p["n1"]))
        freqs = np.logspace(6, 8.3, 350)  # 1 MHz to 200 MHz
        caps = [
            {"C_nF": 10000.0, "ESR_mohm": 30.0, "ESL_nH": 0.9, "qty": 1},
            {"C_nF": 100.0, "ESR_mohm": 20.0, "ESL_nH": 0.45, "qty": n100},
            {"C_nF": 1.0, "ESR_mohm": 25.0, "ESL_nH": 0.40, "qty": n1},
        ]
        res = D.pdn_impedance(freqs, caps, trace_len_mm=tl, trace_w_mm=0.6, via_h_mm=0.4)
        z_max = float(np.max(np.abs(res["Z_tot"])))

        ax = fig.add_subplot(111)
        ax.loglog(freqs * 1e-6, np.abs(res["Z_tot"]), color=theme.ACCENT, lw=2.3, label="|Z_PDN(f)|")
        ax.axhline(0.25, color=theme.GOOD, ls="--", lw=1.2, label="Spec ≤ 0.25 Ω")
        ax.set_xlabel("f (MHz)")
        ax.set_ylabel("|Z_PDN| (Ω)")
        ax.set_ylim(0.01, 5.0)
        ax.grid(True, which="both", color=theme.GRID, alpha=0.25)
        theme.legend(ax, loc="upper left")

        return [
            (f"max |Z_PDN| (1–200 MHz) ≤ 0.25 Ω  ({z_max:.3f} Ω)", z_max <= 0.25),
            (f"L_mount ≤ 1.2 nH  ({res['L_mount_nH']:.2f} nH)", res["L_mount_nH"] <= 1.2),
        ]

    return dict(
        title=tr("6 · Πρόκληση PDN & Αποσύζευξης", "6 · Decoupling PDN Challenge"),
        goal=tr("Κράτησε την εμπέδηση |Z_PDN| ≤ 0.25 Ω σε όλη τη ζώνη 1–200 MHz και το L_mount ≤ 1.2 nH!",
                "Keep |Z_PDN| ≤ 0.25 Ω across the entire 1–200 MHz band with L_mount ≤ 1.2 nH!"),
        hints=[
            tr("Φέρε τους πυκνωτές πολύ κοντά στο IC (μήκος γραμμής ≤ 1.0 mm)!",
               "Move the decoupling caps right next to the IC (trace length ≤ 1.0 mm)!"),
            tr("Βάλε αρκετούς παράλληλους 100 nF (π.χ. 6–10) για να ρίξεις την αυτεπαγωγή L/N!",
               "Parallel several 100 nF caps (e.g. 6–10) to divide mounting inductance by N!"),
        ],
        params=[
            ("tl", tr("Μήκος γραμμής έως IC", "Trace length to IC"), 0.3, 12.0, 6.0, 1, " mm"),
            ("n100", tr("Πλήθος 100 nF", "Qty 100 nF"), 1, 12, 1, 0, ""),
            ("n1", tr("Πλήθος 1 nF", "Qty 1 nF"), 0, 12, 1, 0, ""),
        ],
        evaluate=evaluate,
    )


LABS = [_lab_microstrip, _lab_crosstalk, _lab_via, _lab_tdr, _lab_stub_match, _lab_pdn]


class GuidedLabsPage(ModulePage):
    TITLE = ("Κεφ. 5 · Καθοδηγούμενα Εργαστήρια Σχεδίασης PCB",
             "Ch. 5 · Guided PCB RF & Signal Integrity Labs")
    SUBTITLE = ("Κάθε εργαστήριο ελέγχεται ζωντανά από τους πραγματικούς επιλυτές φυσικής. "
                "Σχεδίασε, πάτα «Έλεγχος» και ζήτα υπόδειξη αν κολλήσεις!",
                "Every lab is graded live by the real physics solvers. Tune your PCB parameters, "
                "press 'Check design', and use progressive hints if you get stuck!")

    def build_controls(self, form):
        self.settings = QSettings("PCBRFStudio", "PRS")
        self.labs = [fn() for fn in LABS]
        self.sel = combo(form, tr("Εργαστήριο:", "Lab:"), [self._label(i) for i in range(len(self.labs))], self._load)
        self.goal = theme.body("", color=theme.TEXT, size=12)
        form.addRow(self.goal)
        self.param_box = QWidget()
        self.param_form = QFormLayout(self.param_box)
        form.addRow(self.param_box)
        button(form, tr("✔ Έλεγχος σχεδίασης", "✔ Check design"), self._check)
        button(form, tr("💡 Υπόδειξη", "💡 Hint"), self._hint, secondary=True)
        self.result = theme.readout_label()
        form.addRow(self.result)
        self.hint_lbl = theme.body("")
        form.addRow(self.hint_lbl)
        self.deb = Debounce(self.update_plot, 130)

    def _label(self, i):
        done = self.settings.value(f"pcb_lab_done_{i}", False) in (True, "true")
        return ("✅ " if done else "◻ ") + self.labs[i]["title"]

    def build_canvas(self):
        self.canvas = MplCanvas(nrows=1, ncols=1, figsize=(9.2, 5.4))
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas)
        self._load()

    def _load(self):
        lab = self.labs[self.sel.currentIndex()]
        while self.param_form.rowCount():
            self.param_form.removeRow(0)
        self.ctrl = {}
        for key, label, lo, hi, val, dec, suf in lab["params"]:
            if dec == 0 and hi - lo <= 15:
                self.ctrl[key] = ispin(self.param_form, label + ":", int(lo), int(hi), int(val), self.deb)
            else:
                self.ctrl[key] = fslider(self.param_form, label + ":", lo, hi, val, max(dec, 0), suf, self.deb,
                                         steps=int(min(400, max(20, (hi - lo) * 10 ** max(dec, 0)))))
        self.goal.setText(f"<b>{tr('Στόχος', 'Goal')}:</b> {lab['goal']}")
        self.result.setText(tr("Σχεδίασε και πάτα «Έλεγχος».", "Design, then press 'Check design'."))
        self.hint_lbl.setText("")
        self._hint_idx = 0
        self.update_plot()

    def update_plot(self):
        if not hasattr(self, "ctrl"):
            return
        lab = self.labs[self.sel.currentIndex()]
        params = {k: float(w.value()) for k, w in self.ctrl.items()}
        self.canvas.fig.clf()
        self._checks = lab["evaluate"](params, self.canvas.fig)
        self.canvas.axes = self.canvas.fig.get_axes()
        theme.apply_mpl_style(self.canvas.fig)
        self.canvas.refresh()

    def _check(self):
        self.update_plot()
        ok = all(c for _, c in self._checks)
        lines = [f"<span style='color:{theme.GOOD if c else theme.DANGER}'>{'✓' if c else '✗'}</span> {t}"
                 for t, c in self._checks]
        if ok:
            lines.append(f"<br><b style='color:{theme.GOOD}'>🎉 {tr('Εργαστήριο ολοκληρώθηκε!', 'Lab complete!')}</b>")
            i = self.sel.currentIndex()
            self.settings.setValue(f"pcb_lab_done_{i}", True)
            self.sel.blockSignals(True)
            self.sel.setItemText(i, self._label(i))
            self.sel.blockSignals(False)
        self.result.setText("<br>".join(lines))

    def _hint(self):
        hints = self.labs[self.sel.currentIndex()]["hints"]
        self._hint_idx = min(self._hint_idx + 1, len(hints))
        self.hint_lbl.setText("<br>".join(f"💡 {h}" for h in hints[:self._hint_idx]))
