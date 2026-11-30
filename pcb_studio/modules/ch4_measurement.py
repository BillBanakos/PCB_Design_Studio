"""
Ch. 4 — Measurement vs. Model (Touchstone .s1p / .s2p VNA Import & Parameter Extraction).

Lets teachers/students load real VNA Touchstone files (or 3 built-in synthetic PCB demos:
Clean Rogers RO4350B, Lossy FR-4, and Bad Via-Stub Notch!) and automatically fit ε_r,
tanδ, and copper roughness Rq directly to the measured S21 magnitude & unwrapped phase!
"""

import pathlib
import numpy as np
from PySide6.QtWidgets import QFileDialog, QMessageBox

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, combo, fslider, button
from ..core import theme, touchstone as TS, transmission_lines as TL, guides
from ..core.i18n import tr

EXAMPLES_DIR = pathlib.Path(__file__).resolve().parent.parent / "examples"


class MeasurementPage(ModulePage):
    TITLE = ("Κεφ. 4 · Μέτρηση VNA vs. Μοντέλο (Touchstone .s1p / .s2p)",
             "Ch. 4 · VNA Measurement vs. PCB Model (Touchstone .s1p / .s2p)")
    SUBTITLE = ("Φορτώστε αρχείο VNA (.s2p/.s1p) ή ένα από τα 3 ενσωματωμένα παραδείγματα PCB και "
                "εξαγάγετε αυτόματα την πραγματική εr, tanδ και τραχύτητα χαλκού Rq!",
                "Load any VNA Touchstone (.s2p/.s1p) file or one of 3 built-in PCB demos, and automatically "
                "extract real substrate εr, loss tangent tanδ, and copper roughness Rq!")

    def build_controls(self, form):
        self.demo = combo(form, tr("Ενσωματωμένο demo:", "Built-in VNA demo:"),
                          [tr("Rogers RO4350B (Καθαρή γραμμή 8 cm)", "Rogers RO4350B (Clean 8 cm line)"),
                           tr("FR-4 (Υψηλές διηλεκτρικές απώλειες)", "FR-4 (High dielectric loss)"),
                           tr("Κακό Via Stub (Παγίδα λ/4 στο S₂₁!)", "Bad Via Stub (λ/4 Notch in S₂₁!)")],
                          self._load_demo, index=0,
                          tooltips=[tr(*g) for g in guides.VNA_DEMO_GUIDES])
        button(form, tr("📂 Φόρτωση αρχείου .s1p / .s2p…", "📂 Load Touchstone .s1p / .s2p…"), self._open_file, secondary=True)
        self.len_cm = fslider(form, tr("Μήκος γραμμής L:", "Trace length L:"), 1.0, 25.0, 8.0, 1, " cm", self.update_plot, 120)
        self.W_mm = fslider(form, tr("Πλάτος γραμμής W:", "Trace width W:"), 0.10, 3.50, 1.10, 2, " mm", self.update_plot, 170)
        self.h_mm = fslider(form, tr("Ύψος διηλεκτρικού h:", "Substrate height h:"), 0.10, 2.00, 0.508, 3, " mm", self.update_plot, 190)
        button(form, tr("⚡ Αυτόματη προσαρμογή εr / tanδ / Rq", "⚡ Auto-Fit εr / tanδ / Rq to VNA"), self._fit_model)

        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.add_theory(tr(
            "<b>Εργαστηριακή αξία:</b> Στον πραγματικό κόσμο η εr και η tanδ διαφέρουν από το datasheet λόγω ρητίνης, "
            "τραχύτητας χαλκού και solder mask. Με τη σύγκριση VNA (|S₂₁| + φάση) βλέπετε αμέσως αν μια απώλεια "
            "οφείλεται σε κακό υλικό (ομαλή κλίση) ή σε γεωμετρικό λάθος όπως via stub (οξύ notch)!",
            "<b>Lab value:</b> Real fabricated PCBs differ from datasheets due to resin content, foil roughness, and "
            "solder mask. Comparing VNA |S₂₁| & phase immediately reveals whether loss is smooth laminate dissipation "
            "or a sharp layout defect like an un-backdrilled via stub!"
        ))

        self.data = None
        self.fit = None

    def build_canvas(self):
        self.canvas = MplCanvas(nrows=2, ncols=1, figsize=(9.8, 6.2))
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas)
        self._load_demo()

    def _load_demo(self):
        files = [
            ("demo_ro4350b_clean.s2p", 1.10, 0.508),
            ("demo_fr4_lossy.s2p", 0.36, 0.200),
            ("demo_via_stub_bad.s2p", 1.10, 0.508),
        ]
        fname, w, h = files[self.demo.currentIndex()]
        p = EXAMPLES_DIR / fname
        if not p.exists():
            TS.generate_demo_s2p(p, fname.replace("demo_", "").replace(".s2p", ""))
        self.data = TS.parse_touchstone(p)
        self.fit = None
        if 0 <= self.demo.currentIndex() < len(guides.VNA_DEMO_GUIDES):
            self.set_visual_guide(tr(*guides.VNA_DEMO_GUIDES[self.demo.currentIndex()]))
        self.W_mm.setValue(w)
        self.h_mm.setValue(h)
        self._fit_model()

    def _open_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, tr("Άνοιγμα Touchstone", "Open Touchstone"), "", "Touchstone (*.s1p *.s2p);;All (*.*)"
        )
        if not path:
            return
        try:
            self.data = TS.parse_touchstone(path)
            self.fit = None
            self.update_plot()
        except Exception as exc:
            QMessageBox.warning(self, "Error", str(exc))

    def _fit_model(self):
        if self.data is None or self.data["S21"] is None:
            self.update_plot()
            return
        self.fit = TS.fit_pcb_loss_model(
            self.data["freqs_hz"], self.data["S21"],
            self.len_cm.value(), self.W_mm.value(), self.h_mm.value()
        )
        self.update_plot()

    def update_plot(self):
        if not hasattr(self, "canvas") or self.data is None:
            return
        f_ghz = self.data["freqs_hz"] * 1e-9
        S11 = self.data["S11"]
        S21 = self.data["S21"]

        ax0, ax1 = self.canvas.axes
        ax0.clear()
        ax1.clear()

        ax0.plot(f_ghz, 20 * np.log10(np.maximum(np.abs(S11), 1e-5)), color=theme.ACCENT3, lw=1.6, ls="--", label="VNA |S₁₁|")
        if S21 is not None:
            ax0.plot(f_ghz, 20 * np.log10(np.maximum(np.abs(S21), 1e-5)), color=theme.ACCENT, lw=2.2, label="VNA |S₂₁|")
            if self.fit is not None:
                ax0.plot(f_ghz, self.fit["s21_db_model"], color=theme.ACCENT2, lw=2.0, ls="-.",
                         label=f"Fitted PCB Model (εr={self.fit['er']:.2f}, tanδ={self.fit['tand']:.4f})")
        ax0.set_ylim(-45, 2)
        ax0.set_xlabel("f (GHz)")
        ax0.set_ylabel("dB")
        ax0.set_title(tr("Μέτρηση VNA vs. Αναλυτικό Μοντέλο Μικροταινίας", "VNA Measurement vs. Analytical PCB Model"), fontsize=9.5)
        ax0.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax0, loc="lower left")

        if S21 is not None:
            ph_meas = np.degrees(np.unwrap(np.angle(S21)))
            ax1.plot(f_ghz, ph_meas, color=theme.ACCENT4, lw=2.1, label="VNA Unwrapped Phase ∠S₂₁")
            if self.fit is not None:
                ph_mod = np.degrees(self.fit["phase_rad_model"])
                ph_mod = ph_mod - ph_mod[0] + ph_meas[0]
                ax1.plot(f_ghz, ph_mod, color=theme.ACCENT2, lw=1.8, ls="--", label="Model Phase")
            ax1.set_ylabel("Phase (deg)")
        else:
            ax1.plot(f_ghz, np.degrees(np.angle(S11)), color=theme.ACCENT4, lw=1.8, label="∠S₁₁ (deg)")
            ax1.set_ylabel("∠S₁₁ (deg)")
        ax1.set_xlabel("f (GHz)")
        ax1.set_title(tr("Φάση Διάδοσης (Καθορίζει την εr!)", "Propagation Phase (Extracts Effective εr!)"), fontsize=9.5)
        ax1.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax1, loc="lower left")

        if self.fit is not None:
            self.readout.setText(
                f"<b>{tr('Εξαγόμενη εr', 'Extracted εr')}:</b> <span style='color:{theme.ACCENT}'>{self.fit['er']:.3f}</span><br>"
                f"<b>{tr('Εξαγόμενη tanδ', 'Extracted tanδ')}:</b> <span style='color:{theme.ACCENT2}'>{self.fit['tand']:.4f}</span><br>"
                f"<b>{tr('Τραχύτητα Rq', 'Roughness Rq')}:</b> {self.fit['rq_um']:.2f} μm"
            )
        else:
            self.readout.setText(f"<b>Points:</b> {len(f_ghz)}  ·  <b>Ports:</b> {self.data['nports']}")
        self.canvas.refresh()
