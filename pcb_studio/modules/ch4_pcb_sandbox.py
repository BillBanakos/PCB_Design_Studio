"""
Ch. 4 — Interactive 60 FPS 2D PCB FDTD Wave Sandbox (Draw & Break Rules Live!).

Powered by the native Qt FDTDWidget for silky 60 FPS Maxwell wave propagation and
instant zero-lag mouse painting (Add Copper, Cut Ground Slot, Place Stitching Via, Erase)
paired with a live Virtual E-Field Scope Probe chart underneath!
"""

import numpy as np
from PySide6.QtCore import QTimer

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, combo, ispin, button
from ..core.fdtd_widget import FDTDWidget
from ..core import theme, substrates as S, pcb_fdtd as FD, guides
from ..core.i18n import tr

BRUSHES = [
    ("copper", "🟠 Ζωγραφική Χαλκού (Add Copper)", "🟠 Paint Copper Trace"),
    ("slot", "🔵 Κόψιμο Σχισμής GND (Cut Ground Slot)", "🔵 Cut Ground Plane Slot"),
    ("via", "⚪ Τοποθέτηση GND Via (Place Stitching Via)", "⚪ Place GND Stitching Via"),
    ("erase", "⬛ Σβήστρα (Erase)", "⬛ Eraser"),
]


class PCBSandboxPage(ModulePage):
    TITLE = ("Κεφ. 4 · Διαδραστικό Εργαστήριο 2D FDTD — Σχεδίασε & Σπάσε Κανόνες!",
             "Ch. 4 · Interactive 60 FPS 2D PCB FDTD Wave Sandbox — Draw & Break Rules!")
    SUBTITLE = ("Κάντε κλικ & σύρετε πάνω στην πλακέτα (60 FPS!) για να προσθέσετε χαλκό, να κόψετε το GND "
                "ή να βάλετε stitching vias — και δείτε αμέσως το ηλεκτρομαγνητικό κύμα να αντιδρά!",
                "Click and drag directly on the 60 FPS PCB canvas to paint copper traces, slice ground slots, "
                "or drop stitching vias — and watch Maxwell's equations react instantaneously!")

    def build_controls(self, form):
        self.preset = combo(form, tr("Προεπιλογή PCB:", "PCB Preset:"),
                            [tr(p[1], p[2]) for p in FD.PRESETS], self._reset, index=4,
                            tooltips=[tr(*guides.FDTD_PRESET_GUIDES[p[0]]) for p in FD.PRESETS])
        self.sub = combo(form, tr("Υπόστρωμα (εr):", "Substrate (εr):"), S.substrate_names(), self._reset, index=3)
        self.exc = combo(form, tr("Διέγερση:", "Source mode:"),
                         [tr("Συνεχές RF κύμα (CW)", "Continuous RF Wave (CW)"),
                          tr("Παλμός (Gaussian Pulse)", "Gaussian Pulse")], self._reset, index=0)
        self.view_mode = combo(form, tr("Προβολή πεδίου:", "Field view:"),
                               [tr("Στιγμιαίο Ez(x,y,t)", "Instantaneous Ez(x,y,t)"),
                                tr("Ενέργεια ⟨Ez²⟩ (Στάσιμα & Διαρροή EMI)", "Energy ⟨Ez²⟩ (Standing Waves & EMI)")],
                               self._view_changed)
        self.brush = combo(form, tr("Εργαλείο ποντικιού:", "Mouse paint tool:"),
                           [tr(a, b) for _, a, b in BRUSHES], self._refresh_guide, index=1,
                           tooltips=[tr(*guides.FDTD_BRUSH_GUIDES[k]) for k, _, _ in BRUSHES])
        self.brush_r = ispin(form, tr("Ακτίνα πινέλου:", "Brush radius:"), 2, 10, 4)
        self.speed = ispin(form, tr("Βήματα FDTD / καρέ:", "FDTD steps / frame:"), 1, 12, 3)

        button(form, tr("⏯ Παύση / Συνέχεια", "⏯ Pause / Resume"), self._toggle)
        button(form, tr("↺ Επαναφορά σεναρίου", "↺ Reset Preset"), self._reset, secondary=True)
        button(form, tr("🧹 Καθαρισμός πεδίων (κράτα σχέδιο)", "🧹 Clear Waves (keep drawing)"),
               self._clear_waves, secondary=True)

        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.add_theory(tr(
            "<b>Δοκιμάστε αυτά τα πειράματα με το ποντίκι:</b><br>"
            "1. Διαλέξτε <i>Ευθεία γραμμή</i> → κόψτε μια <b>σχισμή GND</b> κάθετα στη μέση ⇒ δείτε το κύμα να διαρρέει πλευρικά!<br>"
            "2. Σχεδιάστε ένα <b>ανοιχτό stub</b> κάθετα στη γραμμή ⇒ βρείτε το μήκος λ/4 που «μπλοκάρει» το κύμα!<br>"
            "3. Βάλτε <b>stitching vias</b> (λευκά σημεία) σε δύο σειρές γύρω από τη γραμμή ⇒ φτιάξτε κυματοδηγό SIW!",
            "<b>Try these live experiments with your mouse:</b><br>"
            "1. Load <i>Straight 50 Ω</i> → slice a <b>GND Slot</b> across it ⇒ watch the wave pour sideways!<br>"
            "2. Paint an <b>open stub</b> off the side of the trace ⇒ tune its length until it blocks transmission!<br>"
            "3. Drop two rows of <b>GND stitching vias</b> alongside a trace ⇒ build a live SIW/CPWG cage!"
        ))

        self.sim = FD.PCBFDTD2D(nx=195, ny=125, ppw=22, npml=15)
        self.running = True
        self._frame_cnt = 0
        self.timer = QTimer(self)
        self.timer.setInterval(16)  # Locked ~60 FPS!
        self.timer.timeout.connect(self._tick)

    def build_canvas(self):
        self.view = FDTDWidget(
            tr("2D PCB FDTD (60 FPS) — Κάντε κλικ & σύρετε για να σχεδιάσετε χαλκό / σχισμές / vias!",
               "2D PCB FDTD (60 FPS) — Click & drag on board to paint copper / GND slots / vias!"),
            theme.ACCENT, paintable=True,
        )
        self.view.cell_painted.connect(self._paint_at)
        self.canvas_container.addWidget(self.view, stretch=16)

        self.canvas = MplCanvas(nrows=1, ncols=1, figsize=(9.8, 2.2))
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas, stretch=7)
        self._reset()

    def _refresh_guide(self):
        key = FD.PRESETS[self.preset.currentIndex()][0]
        tool = BRUSHES[self.brush.currentIndex()][0]
        base = tr(*guides.FDTD_PRESET_GUIDES.get(key, guides.PAGE_GUIDES["PCBSandboxPage"]))
        btxt = tr(*guides.FDTD_BRUSH_GUIDES[tool])
        vtxt = (
            tr(" · <i>Ενέργεια ⟨Ez²⟩: φωτεινό = ισχυρά στάσιμα/διαρροή!</i>",
               " · <i>Energy ⟨Ez²⟩ view: bright hot spots = standing waves & EMI leakage!</i>")
            if self.view_mode.currentIndex() == 1 else ""
        )
        self.set_visual_guide(f"{base}  ·  <b>{btxt}</b>{vtxt}")

    def _view_changed(self):
        if hasattr(self, "view"):
            self.view.set_energy_mode(self.view_mode.currentIndex() == 1)
            self.view.render_sim(self.sim)
        self._refresh_guide()

    def _paint_at(self, ix, iy):
        if self.sim.npml < ix < self.sim.nx - self.sim.npml and self.sim.npml < iy < self.sim.ny - self.sim.npml:
            tool = BRUSHES[self.brush.currentIndex()][0]
            self.sim.paint_cell(ix, iy, tool=tool, radius=self.brush_r.value())
            self.view.render_sim(self.sim)

    def _reset(self):
        key = FD.PRESETS[self.preset.currentIndex()][0]
        sub = S.get_substrate(self.sub.currentIndex())
        mode = "cw" if self.exc.currentIndex() == 0 else "pulse"
        self.sim.setup(key, mode=mode, er_eff=max(1.5, 0.78 * sub.er + 0.22), w_cells=10, gap_cells=8, slot_len=52)
        self._frame_cnt = 0
        if hasattr(self, "view"):
            self.view.set_energy_mode(self.view_mode.currentIndex() == 1)
            self.view.render_sim(self.sim)
        self._refresh_guide()
        self._update_probes()

    def _clear_waves(self):
        self.sim.reset_fields()
        if hasattr(self, "view"):
            self.view.render_sim(self.sim)

    def _toggle(self):
        self.running = not self.running
        if self.running:
            self.timer.start()
        else:
            self.timer.stop()

    def showEvent(self, e):
        super().showEvent(e)
        if self.running:
            self.timer.start()

    def hideEvent(self, e):
        super().hideEvent(e)
        self.timer.stop()

    def _tick(self):
        self.sim.step(self.speed.value())
        if hasattr(self, "view"):
            self.view.render_sim(self.sim)
        self._frame_cnt += 1
        # Redraw probe chart gently (~4 Hz) so FDTD stays locked at silky 60 FPS!
        if self._frame_cnt % 14 == 0:
            self._update_probes()

    def _update_probes(self):
        if not hasattr(self, "canvas"):
            return
        ax = self.canvas.ax
        ax.clear()
        cols = [theme.ACCENT, theme.ACCENT2, theme.ACCENT3]
        info_parts = []
        for (k, (_, _, hist)), c in zip(self.sim.probes.items(), cols):
            if len(hist) > 2:
                tail = hist[-240:]
                ax.plot(tail, color=c, lw=1.8, label=f"Probe: {k}")
                info_parts.append(f"<b>{k}:</b> {max(abs(v) for v in tail):.3f}")
        ax.axhline(0, color=theme.GRID, lw=0.8)
        ax.set_xlabel(tr("Βήματα χρόνου (πρόσφατα)", "Time steps (recent)"))
        ax.set_ylabel("Ez")
        ax.set_title(tr("Εικονικός Παλμογράφος Αισθητήρων (Probes)", "Virtual E-Field Scope Probes"), fontsize=9)
        ax.grid(color=theme.GRID, alpha=0.25)
        if info_parts:
            theme.legend(ax, loc="upper right", ncol=3)
        t_T = self.sim.t * self.sim.S / self.sim.ppw
        self.readout.setText(
            f"<b>t:</b> {t_T:.1f} T  ·  <b>ε_eff:</b> {self.sim.er_eff:.2f}<br>"
            + ("  ·  ".join(info_parts) if info_parts else "Launching…")
        )
        self.canvas.refresh()

    def update_plot(self):
        self._update_probes()
