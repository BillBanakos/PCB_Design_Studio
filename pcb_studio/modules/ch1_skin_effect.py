"""
Ch. 1 — Skin Effect, Proximity Effect & Copper Surface Roughness Microscope.

Shows a zoomed micrometer cross-section of a copper PCB trace as current migrates
from uniform DC flow into a thin outer skin δ = 1/√(π f μ σ) and crowds toward
the bottom edges facing the ground plane — plus Hammerstad/Groisse roughness loss!
"""

import numpy as np

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, fslider, combo
from ..core import theme, substrates as S, transmission_lines as TL
from ..core.i18n import tr


class SkinEffectPage(ModulePage):
    TITLE = ("Κεφ. 1 · Επιδερμικό Φαινόμενο, Proximity & Τραχύτητα Χαλκού",
             "Ch. 1 · Skin Effect, Proximity & Copper Roughness Microscope")
    SUBTITLE = ("Στα 10 GHz το δ είναι μόλις 0.66 μm! Το ρεύμα «κρύβεται» στην κάτω επιφάνεια του χαλκού "
                "(proximity effect) όπου η τραχύτητα Rq των δοντιών χαλκού διπλασιάζει τις απώλειες.",
                "At 10 GHz skin depth δ is only 0.66 μm! Current hides on the bottom copper face facing GND "
                "(proximity effect), where foil tooth roughness Rq nearly doubles conductor loss.")

    def build_controls(self, form):
        self.log_f = fslider(form, tr("Συχνότητα log₁₀(f/Hz):", "Frequency log₁₀(f/Hz):"),
                             3.0, 10.6, 9.0, 2, "", self.update_plot, 190)
        self.cu = combo(form, tr("Πάχος χαλκού:", "Copper weight:"),
                        [c[0] for c in S.COPPER_WEIGHTS], self.update_plot, index=1)
        self.rough = combo(form, tr("Τραχύτητα χαλκού Rq:", "Copper roughness Rq:"),
                           [r[0] for r in S.COPPER_ROUGHNESS], self.update_plot, index=3)
        self.w_trace = fslider(form, tr("Πλάτος γραμμής W:", "Trace width W:"),
                               0.15, 2.0, 0.50, 2, " mm", self.update_plot, 185)
        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.add_theory(tr(
            "<b>Γιατί καίει η τραχύτητα στα RF;</b> Οι κατασκευαστές αγριεύουν την κάτω επιφάνεια του χαλκού "
            "(Rq ≈ 1.5–2.5 μm) για να κολλήσει στο διηλεκτρικό. Όταν το δ πέσει κάτω από το Rq (πάνω από ~1–2 GHz), "
            "τα ηλεκτρόνια αναγκάζονται να σκαρφαλώνουν τα «δόντια» του χαλκού ⇒ έως <b>2× μεγαλύτερη αντίσταση</b> "
            "και πιο αργή ταχύτητα φάσης!",
            "<b>Why copper roughness kills RF signals:</b> PCB fabs roughen the bottom copper foil (Rq ≈ 1.5–2.5 μm) "
            "so it adheres to resin. Once skin depth δ shrinks below Rq (above ~1–2 GHz), current must detour over every "
            "copper tooth ⇒ up to <b>2× conductor loss</b> and extra phase delay!"
        ))

    def build_canvas(self):
        self.canvas = MplCanvas(nrows=1, ncols=2, figsize=(10.2, 5.2))
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas)

    def update_plot(self):
        if not hasattr(self, "canvas"):
            return
        f_hz = 10.0 ** self.log_f.value()
        t_mm = S.COPPER_WEIGHTS[self.cu.currentIndex()][1]
        t_um = t_mm * 1e3
        rq_um = S.COPPER_ROUGHNESS[self.rough.currentIndex()][1]
        W_mm = self.w_trace.value()
        W_um = W_mm * 1e3

        delta_um = float(TL.skin_depth(f_hz) * 1e6)
        k_sr = float(TL.roughness_factor(f_hz, rq_um))

        # ---- Panel 1: 2D Cross-Section Current Density |J(x,y)| inside Copper Trace ----
        ax0 = self.canvas.axes[0]
        ax0.clear()
        nx, ny = 220, 90
        xu = np.linspace(-W_um / 2.0, W_um / 2.0, nx)
        yu = np.linspace(0.0, t_um, ny)
        X, Y = np.meshgrid(xu, yu)

        # Distance from each of the 4 copper surfaces
        d_bot = Y
        d_top = t_um - Y
        d_left = X + W_um / 2.0
        d_right = W_um / 2.0 - X

        # Physically realistic skin-depth decay + proximity bias toward bottom face (facing GND) & outer corners
        prox_w = min(1.0, (f_hz / 2e6) ** 0.7 / (1.0 + (f_hz / 2e6) ** 0.7))
        d_eff = max(delta_um, 0.35)
        # Current decays exponentially inward from all faces, biased strongly to bottom face & edges at RF
        J_bot = (1.0 + 1.4 * prox_w) * np.exp(-d_bot / d_eff)
        J_top = (1.0 - 0.55 * prox_w) * np.exp(-d_top / d_eff)
        J_side = (0.65 + 0.85 * prox_w) * (np.exp(-d_left / d_eff) + np.exp(-d_right / d_eff))
        # Edge crowding factor (1 / sqrt(1 - (2x/W)^2) regularized)
        edge_boost = 1.0 + 0.9 * prox_w * ((2.0 * X / W_um) ** 4)
        J = (J_bot + J_top + J_side) * edge_boost
        if delta_um > 1.5 * t_um:
            # Smooth blend to perfectly uniform DC current when δ >> t
            u_dc = np.exp(-t_um / delta_um)
            J = (1.0 - u_dc) * (J / np.max(J)) + u_dc * np.ones_like(J)
        J /= max(np.max(J), 1e-12)

        ax0.imshow(J, extent=[-W_um / 2, W_um / 2, 0, t_um], origin="lower",
                   cmap="magma", vmin=0, vmax=1.0, aspect="auto")
        # Draw exaggerated copper roughness teeth on the bottom interface!
        if rq_um > 0.05:
            xt = np.linspace(-W_um / 2, W_um / 2, 180)
            rng = np.random.default_rng(7)
            teeth = -rq_um * 1.6 * np.abs(np.sin(xt * 0.28) + 0.45 * rng.normal(size=len(xt)))
            ax0.fill_between(xt, teeth, 0, color=theme.COPPER, alpha=0.85)
            ax0.plot(xt, teeth, color=theme.COPPER_LIGHT, lw=0.8)

        ax0.axhline(0, color=theme.ACCENT, lw=1.0, ls="--")
        ax0.set_xlim(-W_um / 2 * 1.04, W_um / 2 * 1.04)
        ax0.set_ylim(-max(6.0, rq_um * 4.5), t_um * 1.15)
        ax0.set_xlabel(tr("Πλάτος χαλκού x (μm)", "Copper width x (μm)"))
        ax0.set_ylabel(tr("Πάχος χαλκού y (μm)", "Copper thickness y (μm)"))
        ax0.text(0, -max(3.5, rq_um * 2.5), tr("↓ Προς Διηλεκτρικό & Επίπεδο Γείωσης (GND) ↓",
                                               "↓ Toward Dielectric & Ground Plane (GND) ↓"),
                 color=theme.ACCENT, fontsize=8.5, ha="center", fontweight="bold")
        ax0.set_title(tr(f"Πυκνότητα ρεύματος |J(x,y)| στον χαλκό (δ = {delta_um:.2f} μm)",
                         f"Current Density |J(x,y)| Inside Copper Trace (δ = {delta_um:.2f} μm)"), fontsize=9.5)

        # ---- Panel 2: Skin Depth δ(f) & Roughness Loss Penalty vs Frequency ----
        ax1 = self.canvas.axes[1]
        ax1.clear()
        f_arr = np.logspace(5, 10.6, 300)
        d_arr = TL.skin_depth(f_arr) * 1e6
        ax1.loglog(f_arr * 1e-6, d_arr, color=theme.ACCENT, lw=2.3, label="δ(f) (μm)")
        ax1.axhline(t_um, color=theme.COPPER_LIGHT, ls="--", lw=1.2, label=f"Cu t = {t_um:.1f} μm")
        if rq_um > 0:
            ax1.axhline(rq_um, color=theme.ACCENT3, ls=":", lw=1.5, label=f"Roughness Rq = {rq_um:.1f} μm")
        ax1.scatter([f_hz * 1e-6], [delta_um], color=theme.ACCENT2, s=65, zorder=6)
        ax1.set_xlabel(tr("Συχνότητα f (MHz)", "Frequency f (MHz)"))
        ax1.set_ylabel(tr("Μήκος (μm)", "Depth / Thickness (μm)"))
        ax1.set_title(tr("Επιδερμικό βάθος δ vs Πάχος t & Τραχύτητα Rq",
                         "Skin Depth δ vs. Copper Thickness t & Roughness Rq"), fontsize=9.5)
        ax1.grid(True, which="both", color=theme.GRID, alpha=0.25)
        theme.legend(ax1, loc="upper right")

        f_str = (f"{f_hz/1e9:.2f} GHz" if f_hz >= 1e9 else
                 f"{f_hz/1e6:.2f} MHz" if f_hz >= 1e6 else f"{f_hz/1e3:.1f} kHz")
        eff_area_pct = min(100.0, 100.0 * (2.0 * delta_um / t_um))
        self.readout.setText(
            f"<b>f:</b> <span style='color:{theme.ACCENT}'>{f_str}</span>  ·  "
            f"<b>δ:</b> <span style='color:{theme.ACCENT2}'>{delta_um:.2f} μm</span><br>"
            f"<b>{tr('Ενεργό ποσοστό διατομής χαλκού', 'Active copper cross-section')}:</b> {eff_area_pct:.1f}%<br>"
            f"<b>{tr('Πολλαπλασιαστής τραχύτητας K_SR', 'Roughness loss multiplier K_SR')}:</b> "
            f"<span style='color:{theme.DANGER if k_sr > 1.35 else theme.GOOD}'>{k_sr:.2f}×</span> "
            f"({(k_sr - 1)*100:+.0f}% R)"
        )
        self.canvas.refresh()
