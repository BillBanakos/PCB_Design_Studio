"""
Home Dashboard — Interactive Clickable RF PCB Board Map.

Displays a realistic dark-emerald RF/High-Speed PCB board with 12 clickable
interactive features. Hovering highlights the feature and explains its physics;
clicking jumps straight into the corresponding live simulation module!
"""

import numpy as np
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame
from PySide6.QtCore import Signal, Qt

from ..core.mpl_canvas import MplCanvas
from ..core import theme, guides
from ..core.i18n import tr

# Hotspots: (key, (x0, y0, w, h), spec, title_el, title_en, desc_el, desc_en, color)
HOTSPOTS = [
    ("wave", (5, 72, 26, 18), "ch1_wave_electron:WaveElectronPage",
     "1 · Κύμα & Ηλεκτρόνιο", "1 · Wave & Electron",
     "Δείτε το κύμα E×H στο διηλεκτρικό vs. αργά ηλεκτρόνια χαλκού!",
     "Watch the EM wave glide through dielectric vs. slow copper electron drift!",
     theme.ACCENT),
    ("fringing", (35, 72, 28, 18), "ch2_microstrip_field:MicrostripFieldPage",
     "2 · Πεδία Κροσσών 2D", "2 · 2D Fringing Fields",
     "Πραγματική 2D επίλυση Laplace: πεδία στον αέρα, solder mask & Poynting!",
     "Real 2D Laplace PDE: air fringing, solder mask shift & Poynting power flow!",
     theme.ACCENT4),
    ("filter", (67, 72, 28, 18), "ch4_rf_filters:RFFiltersPage",
     "3 · RF Φίλτρα & Συντονιστές", "3 · RF Filters & Resonators",
     "Stepped-Z LPF, Hairpin BPF, λ/4 stub & λ/2 συντονιστής με ζωντανό κύμα!",
     "Stepped-Z LPF, Hairpin BPF, λ/4 stub & λ/2 resonator with live wave!",
     theme.ACCENT2),
    ("bend", (5, 44, 21, 22), "ch3_bends:TraceBendsPage",
     "4 · Γωνία 90° vs. Miter", "4 · 90° Bend vs. Miter",
     "2D FDTD σύγκριση αιχμηρής γωνίας 90° vs. 45° mitered & καμπύλης!",
     "Live side-by-side 2D FDTD: sharp 90° corner vs. mitered & curved arc!",
     theme.DANGER),
    ("split", (29, 44, 23, 22), "ch3_split_ground:SplitGroundPage",
     "5 · Κομμένο GND (Split)", "5 · Split Ground Slot",
     "Το #1 λάθος PCB: ρεύμα επιστροφής σε σχισμή GND ⇒ TDR αιχμή & EMI!",
     "The #1 killer PCB mistake: split GND return detour ⇒ TDR spike & EMI!",
     theme.DANGER),
    ("via", (55, 44, 19, 22), "ch3_vias:ViaTransitionsPage",
     "6 · Via Stubs (λ/4)", "6 · Via Stubs (λ/4)",
     "Αχρησιμοποίητο via stub σβήνει το S₂₁ — δοκιμάστε Backdrilling!",
     "Unused via barrel acts as a λ/4 notch killer — try Backdrilling & Antipad!",
     theme.ACCENT3),
    ("decoup", (77, 44, 18, 22), "ch3_decoupling:DecouplingPDNPage",
     "7 · Decoupling PDN", "7 · Decoupling PDN",
     "Αυτεπαγωγή βρόχου L_mount, SRF & κορυφές αντι-συντονισμού PDN!",
     "Mounting loop inductance L_mount, SRF & PDN anti-resonance spikes!",
     theme.ACCENT2),
    ("xtalk", (5, 16, 23, 22), "ch3_crosstalk:CrosstalkPage",
     "8 · Crosstalk & Guard", "8 · Crosstalk & Guard",
     "NEXT/FEXT, Stripline vs. Microstrip & γιατί αποτυγχάνει το floating guard!",
     "NEXT/FEXT, Stripline vs. Microstrip & why floating guard traces fail!",
     theme.ACCENT3),
    ("meander", (31, 16, 21, 22), "ch3_meander_skew:MeanderSkewPage",
     "9 · Μαίανδρος (Skew)", "9 · Serpentine Meander",
     "Αυτο-σύζευξη σκελών (accordion shortcut) όταν διάκενο S < 3W!",
     "Accordion self-coupling shortcut when meander gap S < 3W!",
     theme.ACCENT2),
    ("diff", (55, 16, 20, 22), "ch3_diff_emi:DifferentialSkewEMIPage",
     "10 · Diff Skew & EMI", "10 · Diff Skew & EMI",
     "Ενδοζευγικό skew, υαλούφασμα FR-4, PRBS Eye & ακτινοβολία FCC!",
     "Intra-pair skew, FR-4 fiber-weave, PRBS Eye & 3m FCC Class B EMI!",
     theme.ACCENT4),
    ("cavity", (78, 16, 17, 22), "ch4_plane_cavity:PlaneCavityPage",
     "11 · Cavity & Vias", "11 · Plane Cavity",
     "Κλικ στην πλακέτα για stitching vias & κατάρρευση συντονισμού TM_mn!",
     "Click on the board to drop stitching vias & shatter TM_mn cavity modes!",
     theme.ACCENT),
    ("sandbox", (5, 3, 90, 9), "ch4_pcb_sandbox:PCBSandboxPage",
     "⚡ ΑΝΟΙΓΜΑ ΔΙΑΔΡΑΣΤΙΚΟΥ 2D FDTD SANDBOX — Ζωγράφισε χαλκό, σχισμές & vias ζωντανά!",
     "⚡ LAUNCH INTERACTIVE 2D FDTD SANDBOX — Paint copper traces, GND slots & vias live!",
     "Πλήρες διαδραστικό εργαστήριο Maxwell 2D FDTD με πινέλο ποντικιού & probes.",
     "Full mouse-editable 2D Maxwell FDTD workbench with live virtual scope probes.",
     theme.GOOD),
]


class HomeDashboardPage(QWidget):
    """Clickable visual RF PCB dashboard landing page."""

    open_page_requested = Signal(str)

    def __init__(self):
        super().__init__()
        self._hovered = None
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 12)
        root.setSpacing(8)

        hdr = QHBoxLayout()
        hdr.addWidget(theme.heading(tr(
            "⚡ Διαδραστικός Χάρτης Πλακέτας RF PCB — Κάντε Κλικ σε Οποιοδήποτε Σημείο!",
            "⚡ Interactive RF PCB Board Explorer — Click Any Feature to Launch Its Live Solver!"
        ), size=14.5))
        hdr.addStretch()
        self.btn_guide = QPushButton(tr("? Οδηγός", "? Guide"))
        self.btn_guide.setObjectName("secondary")
        self.btn_guide.setCheckable(True)
        self.btn_guide.setToolTip(tr("Άνοιγμα/κλείσιμο Οδηγού Φοιτητή", "Open/close Student Guide"))
        hdr.addWidget(self.btn_guide)
        root.addLayout(hdr)

        self.guide_drawer = QFrame()
        self.guide_drawer.setStyleSheet(
            f"QFrame {{ background:{theme.BG_PANEL}; border:1px solid {theme.ACCENT}; "
            f"border-left:4px solid {theme.ACCENT}; border-radius:6px; }}"
        )
        gdl = QVBoxLayout(self.guide_drawer)
        gdl.setContentsMargins(12, 8, 12, 8)
        gdl.setSpacing(4)
        for txt in (
            tr("👁 <b>Τι βλέπεις:</b> Έναν ζωντανό χάρτη πραγματικής RF/High-Speed πλακέτας με 12 διαδραστικά σημεία — "
               "κάθε περιοχή (90° γωνία, κομμένο GND, via stub, crosstalk, RF φίλτρο, sandbox) ανοίγει το δικό της εργαστήριο!",
               "👁 <b>What you see:</b> A clickable real RF/High-Speed PCB board map with 12 live hotspots — "
               "every structure (90° bend, split GND, via stub, crosstalk, RF filter, sandbox) jumps straight to its simulator!"),
            guides.header_buttons_guide(),
            tr(f"🧪 <b>Δοκίμασε σε 30 δευτερόλεπτα:</b> {guides.page_try_this('HomeDashboardPage')}",
               f"🧪 <b>Try this (30-sec experiment):</b> {guides.page_try_this('HomeDashboardPage')}"),
        ):
            gl = QLabel(txt)
            gl.setWordWrap(True)
            gl.setTextFormat(Qt.RichText)
            gl.setStyleSheet(f"border:none; background:transparent; color:{theme.TEXT}; font-size:12px;")
            gdl.addWidget(gl)
        self.guide_drawer.setVisible(False)
        self.btn_guide.toggled.connect(self.guide_drawer.setVisible)
        root.addWidget(self.guide_drawer)

        self.hint_bar = QLabel(tr(
            "Περάστε το ποντίκι πάνω από ένα στοιχείο της πλακέτας για προεπισκόπηση ή κάντε κλικ για να ανοίξετε το εργαστήριο.",
            "Hover over any PCB structure below to preview its physics, or click to jump straight into its interactive simulator."
        ))
        self.hint_bar.setStyleSheet(
            f"background:{theme.BG_PANEL}; color:{theme.TEXT}; border:1px solid {theme.GRID};"
            f"border-radius:6px; padding:8px 12px; font-size:13px;"
        )
        root.addWidget(self.hint_bar)

        self.canvas = MplCanvas(nrows=1, ncols=1, figsize=(11.2, 6.2), tight=False)
        self.canvas.fig.subplots_adjust(left=0.01, right=0.99, top=0.98, bottom=0.02)
        root.addWidget(self.canvas, stretch=1)

        # Quick-jump bottom strip for Stackup / Substrates / SMA / Smith / Labs
        quick = QHBoxLayout()
        quick.setSpacing(7)
        for lbl_el, lbl_en, spec in [
            ("📚 Stackup 2/4/6/8L", "📚 Stackup Planner (2–8L)", "ch2_stackup_planner:StackupPlannerPage"),
            ("🔌 SMA Launch Void", "🔌 SMA Launch Cutout", "ch3_sma_launch:SMALaunchPage"),
            ("🧪 Υποστρώματα & Eye", "🧪 Substrates & Eye", "ch2_substrates:SubstrateShowdownPage"),
            ("🎯 Smith & Microstrip", "🎯 Smith & Microstrip", "ch4_smith_microstrip:SmithMicrostripPage"),
            ("🎓 6 Εργαστήρια PCB", "🎓 6 Guided Labs", "labs:GuidedLabsPage"),
            ("❓ Μύθοι PCB", "❓ Predict → Reveal", "predict:PredictRevealPage"),
        ]:
            b = QPushButton(tr(lbl_el, lbl_en))
            b.setObjectName("secondary")
            b.setToolTip(guides.sidebar_tooltip(spec))
            b.clicked.connect(lambda _=False, s=spec: self.open_page_requested.emit(s))
            quick.addWidget(b)
        root.addLayout(quick)

        self.canvas.mpl_connect("motion_notify_event", self._on_hover)
        self.canvas.mpl_connect("button_press_event", self._on_click)
        self._draw_board()

    def _hit_test(self, x, y):
        if x is None or y is None:
            return None
        for h in HOTSPOTS:
            x0, y0, w, hgt = h[1]
            if x0 <= x <= x0 + w and y0 <= y <= y0 + hgt:
                return h
        return None

    def _on_hover(self, ev):
        hit = self._hit_test(ev.xdata, ev.ydata)
        key = hit[0] if hit else None
        self.canvas.setCursor(Qt.PointingHandCursor if hit else Qt.ArrowCursor)
        if key != self._hovered:
            self._hovered = key
            if hit:
                self.hint_bar.setText(
                    f"<b style='color:{hit[7]}'>{tr(hit[3], hit[4])}</b>  —  {tr(hit[5], hit[6])}"
                )
            else:
                self.hint_bar.setText(tr(
                    "Κάντε κλικ σε οποιαδήποτε ζώνη της πλακέτας για να ανοίξετε τον αντίστοιχο επιλυτή.",
                    "Click any zone on the PCB board to jump straight into its live physics simulator."
                ))
            self._draw_board()

    def _on_click(self, ev):
        hit = self._hit_test(ev.xdata, ev.ydata)
        if hit:
            self.open_page_requested.emit(hit[2])

    def _draw_board(self):
        ax = self.canvas.ax
        ax.clear()
        ax.set_facecolor("#0f1419")

        # Realistic dark-emerald RF PCB substrate outline with mounting holes
        ax.add_patch(FancyBboxPatch((2, 1), 96, 94, boxstyle="round,pad=0.6,rounding_size=2.0",
                                    fc="#122b23", ec="#2b6e56", lw=2.2))
        for hx, hy in ((4.2, 92.5), (95.8, 92.5), (4.2, 2.8), (95.8, 2.8)):
            ax.add_patch(Circle((hx, hy), 1.35, fc="#0c1014", ec=theme.COPPER_LIGHT, lw=1.4, zorder=3))

        # Subtle background copper routing silkscreen lines connecting blocks
        ax.plot([31, 35], [81, 81], color=theme.COPPER, lw=2.4, alpha=0.5)
        ax.plot([63, 67], [81, 81], color=theme.COPPER, lw=2.4, alpha=0.5)
        ax.plot([26, 29], [55, 55], color=theme.COPPER, lw=2.4, alpha=0.5)
        ax.plot([52, 55], [55, 55], color=theme.COPPER, lw=2.4, alpha=0.5)
        ax.plot([28, 31], [27, 27], color=theme.COPPER, lw=2.4, alpha=0.5)

        for key, (x0, y0, w, hgt), _spec, t_el, t_en, _d_el, _d_en, col in HOTSPOTS:
            hov = (key == self._hovered)
            fc = "#1c3330" if hov else "#152326"
            lw = 2.6 if hov else 1.25
            ax.add_patch(FancyBboxPatch((x0, y0), w, hgt, boxstyle="round,pad=0.2,rounding_size=1.2",
                                        fc=fc, ec=col, lw=lw, alpha=0.96 if hov else 0.86, zorder=4))

            # Draw a miniature iconic PCB graphic inside each hotspot!
            cx, cy = x0 + w * 0.5, y0 + hgt * 0.45
            if key == "wave":
                xx = np.linspace(x0 + 2, x0 + w - 2, 40)
                ax.plot(xx, cy + 2.4 * np.sin((xx - x0) * 0.55), color=theme.ACCENT, lw=2.0, zorder=5)
                ax.plot([x0 + 2, x0 + w - 2], [cy + 3.2, cy + 3.2], color=theme.COPPER, lw=2.5, zorder=5)
                ax.plot([x0 + 2, x0 + w - 2], [cy - 3.2, cy - 3.2], color=theme.GND_METAL, lw=2.5, zorder=5)
            elif key == "fringing":
                ax.add_patch(Rectangle((cx - 4, cy), 8, 1.3, fc=theme.COPPER, ec="none", zorder=5))
                for dx_f in (-5, -2.5, 0, 2.5, 5):
                    ax.plot([cx + dx_f * 0.6, cx + dx_f], [cy, cy - 4.2], color="#7ef9ff", lw=1.0, alpha=0.8, zorder=5)
                th = np.linspace(0, np.pi, 24)
                ax.plot(cx + 6.5 * np.cos(th), cy + 3.8 * np.sin(th), color="#7ef9ff", lw=0.9, ls="--", zorder=5)
            elif key == "filter":
                px = x0 + 3
                for fw, fh in ((3, 1.2), (3.5, 5.2), (3.5, 1.0), (3.5, 5.2), (3, 1.2)):
                    ax.add_patch(Rectangle((px, cy - fh / 2), fw, fh, fc=theme.COPPER, ec=theme.COPPER_LIGHT, lw=0.6, zorder=5))
                    px += fw
            elif key == "bend":
                ax.plot([x0 + 3, cx + 1, cx + 1], [cy - 3, cy - 3, cy + 4.5], color=theme.DANGER, lw=3.2, zorder=5)
                ax.plot([cx + 4, cx + 6, cx + 6], [cy - 3, cy - 1, cy + 4.5], color=theme.GOOD, lw=3.2, zorder=5)
            elif key == "split":
                ax.plot([x0 + 2.5, x0 + w - 2.5], [cy, cy], color=theme.COPPER_LIGHT, lw=3.2, zorder=6)
                ax.add_patch(Rectangle((cx - 0.8, cy - 6), 1.6, 12, fc="#00f5ff", alpha=0.55, ec="#00f5ff", lw=1.0, zorder=5))
            elif key == "via":
                ax.plot([cx, cx], [cy - 5, cy + 5], color=theme.DANGER, lw=3.5, zorder=5)
                ax.plot([x0 + 3, cx], [cy + 4, cy + 4], color=theme.COPPER, lw=2.8, zorder=5)
                ax.plot([cx, x0 + w - 3], [cy + 1, cy + 1], color=theme.COPPER, lw=2.8, zorder=5)
                ax.plot([cx + 4, cx + 4], [cy - 5, cy + 5], color=theme.ACCENT4, lw=2.0, ls=":", zorder=5)
            elif key == "decoup":
                ax.add_patch(Rectangle((cx - 3.5, cy - 2.5), 7, 5, fc="#c89c52", ec="#ffe0a3", lw=1.0, zorder=5))
                ax.add_patch(Circle((cx - 5.2, cy), 0.9, fc=theme.ACCENT2, zorder=5))
                ax.add_patch(Circle((cx + 5.2, cy), 0.9, fc=theme.ACCENT4, zorder=5))
            elif key == "xtalk":
                ax.plot([x0 + 3, x0 + w - 3], [cy + 2.3, cy + 2.3], color=theme.COPPER_LIGHT, lw=2.8, zorder=5)
                ax.plot([x0 + 3, x0 + w - 3], [cy - 2.3, cy - 2.3], color=theme.ACCENT3, lw=2.8, zorder=5)
            elif key == "meander":
                mx = [x0 + 2.5, x0 + 5.5, x0 + 5.5, x0 + 9.0, x0 + 9.0, x0 + 12.5, x0 + 12.5, x0 + 16.0, x0 + 16.0, x0 + w - 2.5]
                my = [cy, cy, cy + 4.2, cy + 4.2, cy - 4.2, cy - 4.2, cy + 4.2, cy + 4.2, cy, cy]
                ax.plot(mx, my, color=theme.ACCENT2, lw=2.4, zorder=5)
            elif key == "diff":
                xx = np.linspace(x0 + 2.5, x0 + w - 2.5, 40)
                ax.plot(xx, cy + 2.2 * np.sin((xx - x0) * 0.65), color=theme.ACCENT4, lw=2.0, zorder=5)
                ax.plot(xx, cy - 2.2 * np.sin((xx - x0) * 0.65 - 0.6), color=theme.ACCENT2, lw=2.0, zorder=5)
            elif key == "cavity":
                for vx in (x0 + 3.5, cx, x0 + w - 3.5):
                    for vy in (cy - 3.5, cy + 3.5):
                        ax.add_patch(Circle((vx, vy), 0.8, fc="#00f5d4", ec="#0b1015", lw=0.7, zorder=5))

            # Hotspot title
            ty = y0 + hgt - 2.6 if key != "sandbox" else y0 + hgt * 0.5
            va = "top" if key != "sandbox" else "center"
            fs = 9.0 if key != "sandbox" else 10.5
            ax.text(cx, ty, tr(t_el, t_en), color="#ffffff" if hov else col,
                    fontsize=fs, ha="center", va=va, fontweight="bold", zorder=7)

        ax.set_xlim(0, 100)
        ax.set_ylim(0, 96)
        ax.axis("off")
        self.canvas.draw_idle()

    def update_plot(self):
        self._draw_board()
