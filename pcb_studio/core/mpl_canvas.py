"""
core/mpl_canvas.py — Industry-grade Matplotlib Qt canvas, VNA crosshair/markers,
Pin Baseline ghost memory traces, Top KPI Telemetry HUD strip, click-to-type
sliders, collapsible Physics/Rule drawer, 1-click Reset, .s2p & PDF export.
"""

import csv
import datetime
import html
import re
import time

import numpy as np
import matplotlib
matplotlib.use("QtAgg")
matplotlib.rcParams["figure.dpi"] = 100
matplotlib.rcParams["savefig.dpi"] = 200
from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT as NavToolbar

from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QScrollArea, QSplitter, QFrame,
    QSlider, QLabel, QComboBox, QFormLayout, QSizePolicy, QInputDialog,
    QSpinBox, QDoubleSpinBox, QCheckBox, QPushButton, QLineEdit, QFileDialog,
    QMessageBox,
)
from PySide6.QtCore import Qt, QTimer

from . import theme, i18n, touchstone as TS, guides


class MplCanvas(FigureCanvas):
    """Themed matplotlib FigureCanvas with constrained layout, Pin Baseline ghost traces,
    and automatic VNA-style hover crosshair + M1/M2 delta markers on 1D plots."""

    def __init__(self, nrows=1, ncols=1, projection=None, figsize=(8.0, 5.6), tight=True):
        # Use modern constrained_layout when tight=True (zero tight_layout UserWarnings!)
        self.fig = Figure(figsize=figsize, layout="constrained" if tight else None)
        super().__init__(self.fig)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.axes = []
        idx = 1
        for _ in range(nrows * ncols):
            proj = projection if not isinstance(projection, (list, tuple)) else projection[idx - 1]
            ax = self.fig.add_subplot(nrows, ncols, idx, projection=proj)
            self.axes.append(ax)
            idx += 1

        self._pinned_traces = None          # list of [(ax_idx, x, y, label), ...]
        self._vna_label = None              # optional QLabel or callable(html_str)
        self._vna_enabled = True
        self._markers = {}                  # ax -> [(x, y), ...] up to 2 markers (M1, M2)
        self._crosshair_artists = {}        # ax -> vline artist

        self.mpl_connect("motion_notify_event", self._on_vna_hover)
        self.mpl_connect("button_press_event", self._on_vna_click)
        theme.apply_mpl_style(self.fig, self.axes)

    @property
    def ax(self):
        return self.axes[0]

    def attach_vna_readout(self, label_widget):
        self._vna_label = label_widget

    @staticmethod
    def _is_1d_plot_ax(ax):
        """True if ax is a standard 1D Cartesian curve plot (not 2D imshow, Smith, or schematic)."""
        if not ax.get_visible():
            return False
        if ax.images or ax.collections:
            # Skip 2D FDTD/Laplace heatmaps and streamplot axes
            if ax.images:
                return False
        if not ax.lines:
            return False
        # Skip Smith chart (square equal aspect around [-1.12, 1.12]) and axis-off schematics
        if not ax.axison:
            return False
        if ax.get_aspect() == "equal" or ax.get_aspect() == 1.0:
            xl = ax.get_xlim()
            if abs(xl[0] + 1.12) < 0.05 and abs(xl[1] - 1.12) < 0.05:
                return False
        return True

    def pin_baseline(self):
        """Freeze all current 1D curve lines across all axes as dashed ghost memory traces."""
        snap = []
        for idx, ax in enumerate(self.axes):
            if not self._is_1d_plot_ax(ax):
                continue
            for ln in ax.lines:
                if getattr(ln, "_pcb_ghost", False) or getattr(ln, "_pcb_vna", False):
                    continue
                xd = np.asarray(ln.get_xdata(), dtype=float)
                yd = np.asarray(ln.get_ydata(), dtype=float)
                if len(xd) >= 8 and len(xd) == len(yd):
                    snap.append((idx, xd.copy(), yd.copy(), ln.get_label()))
        self._pinned_traces = snap if snap else None
        self.refresh()
        return bool(self._pinned_traces)

    def clear_baseline(self):
        self._pinned_traces = None
        self.refresh()

    def _draw_pinned_ghosts(self):
        if not self._pinned_traces:
            return
        # Remove old ghost lines first so we never duplicate
        for ax in self.axes:
            for ln in list(ax.lines):
                if getattr(ln, "_pcb_ghost", False):
                    ln.remove()
        for idx, xd, yd, _lbl in self._pinned_traces:
            if idx < len(self.axes) and self.axes[idx].get_visible():
                ax = self.axes[idx]
                gln, = ax.plot(xd, yd, color=theme.TEXT_DIM, lw=1.25, ls=":", alpha=0.60, zorder=1)
                gln._pcb_ghost = True

    def _sample_lines_at(self, ax, xval):
        """Interpolate primary 1D data lines at xval."""
        hits = []
        for ln in ax.lines:
            if getattr(ln, "_pcb_ghost", False) or getattr(ln, "_pcb_vna", False):
                continue
            xd = np.asarray(ln.get_xdata(), dtype=float)
            yd = np.asarray(ln.get_ydata(), dtype=float)
            if len(xd) < 8 or len(xd) != len(yd):
                continue
            if xd[0] <= xval <= xd[-1] or xd[-1] <= xval <= xd[0]:
                i = int(np.argmin(np.abs(xd - xval)))
                lbl = ln.get_label()
                if not lbl or lbl.startswith("_"):
                    lbl = "y"
                hits.append((lbl[:22], float(xd[i]), float(yd[i])))
            if len(hits) >= 3:
                break
        return hits

    def _emit_vna(self, text):
        if self._vna_label is None:
            return
        if callable(self._vna_label):
            self._vna_label(text)
        else:
            self._vna_label.setText(text)

    def _on_vna_hover(self, ev):
        if not self._vna_enabled or self._vna_label is None:
            return
        ax = ev.inaxes
        if ax is None or ev.xdata is None or not self._is_1d_plot_ax(ax):
            return
        hits = self._sample_lines_at(ax, ev.xdata)
        if not hits:
            return
        # Update lightweight vertical crosshair on this axis
        old = self._crosshair_artists.get(ax)
        if old is not None:
            try:
                old.remove()
            except Exception:
                pass
        vl = ax.axvline(ev.xdata, color=theme.ACCENT, lw=0.85, ls="--", alpha=0.65, zorder=9)
        vl._pcb_vna = True
        self._crosshair_artists[ax] = vl

        xl = ax.get_xlabel() or "x"
        parts = [f"<b>{xl}:</b> <span style='color:{theme.ACCENT}'>{hits[0][1]:.3g}</span>"]
        for lbl, _, yv in hits:
            parts.append(f"<b>{lbl}:</b> {yv:.3g}")
        mk = self._markers.get(ax, [])
        if len(mk) == 1:
            parts.append(f"<span style='color:{theme.ACCENT2}'>M1=({mk[0][0]:.3g}, {mk[0][1]:.3g})</span>")
        elif len(mk) == 2:
            dx = mk[1][0] - mk[0][0]
            dy = mk[1][1] - mk[0][1]
            parts.append(f"<span style='color:{theme.ACCENT2}'>Δx={dx:+.3g}, Δy={dy:+.3g}</span>")
        self._emit_vna("  ·  ".join(parts))
        self.draw_idle()

    def _on_vna_click(self, ev):
        if not self._vna_enabled or self._vna_label is None:
            return
        ax = ev.inaxes
        if ax is None or ev.xdata is None or not self._is_1d_plot_ax(ax):
            return
        # Skip if matplotlib pan/zoom toolbar tool is active
        tb = getattr(self, "toolbar", None)
        if tb is not None and getattr(tb, "mode", ""):
            return
        if ev.button == 3:  # Right-click clears M1/M2 markers on this axis
            self._markers[ax] = []
            for ln in list(ax.lines):
                if getattr(ln, "_pcb_vna_mk", False):
                    ln.remove()
            self._emit_vna(i18n.tr("Markers καθαρίστηκαν (αριστερό κλικ = M1/M2).",
                                   "Markers cleared (left-click any 1D plot = drop M1/M2)."))
            self.draw_idle()
            return
        if ev.button != 1:
            return
        hits = self._sample_lines_at(ax, ev.xdata)
        if not hits:
            return
        mk = self._markers.setdefault(ax, [])
        if len(mk) >= 2:
            mk.clear()
            for ln in list(ax.lines):
                if getattr(ln, "_pcb_vna_mk", False):
                    ln.remove()
        pt = (hits[0][1], hits[0][2])
        mk.append(pt)
        col = theme.ACCENT2 if len(mk) == 1 else theme.ACCENT3
        ml, = ax.plot([pt[0]], [pt[1]], marker="v", ms=8, color=col, mec="#ffffff", mew=0.8, zorder=10)
        ml._pcb_vna = True
        ml._pcb_vna_mk = True
        self._on_vna_hover(ev)

    def refresh(self):
        self._crosshair_artists.clear()
        self._draw_pinned_ghosts()
        theme.apply_mpl_style(self.fig, self.axes)
        self.draw_idle()


class StyledNavToolbar(NavToolbar):
    """Themed matplotlib navigation toolbar (hidden by default; toggled via 🔍 Zoom)."""

    def __init__(self, canvas, parent=None):
        super().__init__(canvas, parent)
        self.setStyleSheet(f"background:{theme.BG_PANEL}; border:none; spacing:2px;")
        self.setVisible(False)  # Clean canvas by default — 1-click 🔍 button toggles it!


def labeled_slider(form, label, lo, hi, val, step=1, fmt="{}", suffix="",
                   on_change=None, scale=1.0):
    """Add an integer QSlider with a clickable exact-entry numeric pill."""
    s = QSlider(Qt.Horizontal)
    s.setRange(int(lo), int(hi))
    s.setValue(int(val))
    s.setSingleStep(step)
    s._pcb_default = int(val)

    vbtn = QPushButton(fmt.format(val * scale) + suffix)
    vbtn.setObjectName("pill")
    vbtn.setCursor(Qt.PointingHandCursor)
    tip = guides.param_tooltip(label)
    pill_tip = i18n.tr("Κλικ για πληκτρολόγηση ακριβούς τιμής", "Click to type exact value")
    vbtn.setToolTip(f"{pill_tip}\n{tip}" if tip else pill_tip)
    if tip:
        s.setToolTip(tip)

    def _upd(v):
        vbtn.setText(fmt.format(v * scale) + suffix)
        if on_change:
            on_change(v)

    def _type_exact():
        cur_real = s.value() * scale
        new_val, ok = QInputDialog.getDouble(
            vbtn, label.strip(" :"),
            f"{label.strip(' :')} ({lo * scale:.4g} … {hi * scale:.4g}{suffix}):",
            cur_real, lo * scale, hi * scale, 4,
        )
        if ok:
            s.setValue(int(round(new_val / scale)))

    vbtn.clicked.connect(_type_exact)
    s.valueChanged.connect(_upd)
    row = QHBoxLayout()
    row.setContentsMargins(0, 0, 0, 0)
    name_lbl = QLabel(label)
    if tip:
        name_lbl.setToolTip(tip)
    row.addWidget(name_lbl)
    row.addStretch()
    row.addWidget(vbtn)
    wrap = QWidget()
    wrap.setLayout(row)
    wrap._pcb_param = (name_lbl, vbtn)
    form.addRow(wrap)
    form.addRow(s)
    return s, vbtn


def fslider(form, label, lo, hi, val, decimals=2, suffix="", on_change=None, steps=None):
    """Float slider over [lo, hi] with clickable exact numeric entry pill."""
    n = int(steps) if steps else max(10, int(round((hi - lo) * 10 ** decimals)))
    scale = (hi - lo) / n
    init = int(round((val - lo) / scale))
    s, vbtn = labeled_slider(
        form, label, 0, n, init,
        fmt="{:." + str(decimals) + "f}", suffix=suffix,
        on_change=(lambda _v: on_change()) if on_change else None,
        scale=1.0,
    )
    s._pcb_default = init

    class _F:
        def value(self_):
            return lo + s.value() * scale

        def setValue(self_, x):
            x_c = max(lo, min(hi, float(x)))
            s.setValue(int(round((x_c - lo) / scale)))

        def setEnabled(self_, flag):
            s.setEnabled(flag)
            vbtn.setEnabled(flag)

        slider = s
        label = vbtn

    def _upd(v):
        vbtn.setText(("{:." + str(decimals) + "f}").format(lo + v * scale) + suffix)

    # Re-wire click-to-type in real engineering units [lo, hi]
    vbtn.clicked.disconnect()

    def _type_exact():
        cur_real = lo + s.value() * scale
        new_val, ok = QInputDialog.getDouble(
            vbtn, label.strip(" :"),
            f"{label.strip(' :')} ({lo:.4g} … {hi:.4g}{suffix}):",
            cur_real, lo, hi, max(decimals + 1, 3),
        )
        if ok:
            s.setValue(int(round((new_val - lo) / scale)))

    vbtn.clicked.connect(_type_exact)
    s.valueChanged.connect(_upd)
    _upd(s.value())
    return _F()


def dspin(form, label, lo, hi, val, step=0.1, decimals=2, suffix="", on_change=None):
    w = QDoubleSpinBox()
    w.setRange(lo, hi)
    w.setDecimals(decimals)
    w.setSingleStep(step)
    w.setValue(val)
    w._pcb_default = val
    if suffix:
        w.setSuffix(suffix)
    w.setKeyboardTracking(False)
    if on_change:
        w.valueChanged.connect(lambda *_: on_change())
    lbl = QLabel(label)
    tip = guides.param_tooltip(label)
    if tip:
        w.setToolTip(tip)
        lbl.setToolTip(tip)
    form.addRow(lbl, w)
    return w


def ispin(form, label, lo, hi, val, on_change=None, suffix=""):
    w = QSpinBox()
    w.setRange(lo, hi)
    w.setValue(val)
    w._pcb_default = val
    if suffix:
        w.setSuffix(suffix)
    w.setKeyboardTracking(False)
    if on_change:
        w.valueChanged.connect(lambda *_: on_change())
    lbl = QLabel(label)
    tip = guides.param_tooltip(label)
    if tip:
        w.setToolTip(tip)
        lbl.setToolTip(tip)
    form.addRow(lbl, w)
    return w


def set_combo_tooltips(cb, tooltips):
    """Attach plain-text hover tooltips to every dropdown option (and to the box itself)."""
    if not tooltips:
        return
    clean = [guides.strip_html(t) for t in tooltips]
    for i, tip in enumerate(clean):
        if i < cb.count():
            cb.setItemData(i, tip, Qt.ToolTipRole)

    def _sync_tip(idx):
        if 0 <= idx < len(clean):
            cb.setToolTip(clean[idx])

    cb.currentIndexChanged.connect(_sync_tip)
    _sync_tip(cb.currentIndex())


def combo(form, label, items, on_change=None, index=0, tooltips=None):
    w = QComboBox()
    w.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    w.setMinimumContentsLength(12)
    w.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    w.addItems(items)
    w.setCurrentIndex(index)
    w._pcb_default = index
    lbl = QLabel(label)
    lbl.setWordWrap(True)
    ptip = guides.param_tooltip(label)
    if ptip:
        lbl.setToolTip(ptip)
    if tooltips:
        set_combo_tooltips(w, tooltips)
    elif ptip:
        w.setToolTip(ptip)
    if on_change:
        w.currentIndexChanged.connect(lambda *_: on_change())
    form.addRow(lbl, w)
    return w


def check(form, text, checked=False, on_change=None):
    w = QCheckBox(text)
    w.setChecked(checked)
    w._pcb_default = checked
    w.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    tip = guides.param_tooltip(text)
    if tip:
        w.setToolTip(tip)
    if on_change:
        w.toggled.connect(lambda *_: on_change())
    form.addRow(w)
    return w


def button(form, text, on_click, secondary=False, danger=False):
    b = QPushButton(text)
    if danger:
        b.setObjectName("danger")
    elif secondary:
        b.setObjectName("secondary")
    b.clicked.connect(lambda *_: on_click())
    form.addRow(b)
    return b


def section_label(form, text):
    """Compact section divider inside the control panel."""
    lbl = QLabel(text)
    lbl.setStyleSheet(
        f"color:{theme.ACCENT}; font-size:11px; font-weight:700; "
        f"padding-top:6px; border-bottom:1px solid {theme.GRID};"
    )
    form.addRow(lbl)
    return lbl


class Debounce:
    """Delay heavy computations while dragging sliders."""

    def __init__(self, fn, ms=130):
        self.t = QTimer()
        self.t.setSingleShot(True)
        self.t.setInterval(ms)
        self.t.timeout.connect(fn)

    def __call__(self, *_):
        self.t.start()


class KPICard(QFrame):
    """Single compact industry-style telemetry readout card."""

    def __init__(self, title, value, tone="accent"):
        super().__init__()
        self._tone = tone
        self._apply_style()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 5, 10, 5)
        lay.setSpacing(1)
        self.lbl_t = QLabel(title.upper())
        self.lbl_t.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:10px; font-weight:700; border:none; background:transparent;")
        self.lbl_v = QLabel(value)
        col = self._tone_color()
        self.lbl_v.setStyleSheet(
            f"color:{col}; font-size:14px; font-weight:700; font-family:Consolas,monospace; border:none; background:transparent;"
        )
        lay.addWidget(self.lbl_t)
        lay.addWidget(self.lbl_v)
        ktip = guides.kpi_tooltip(title, value)
        if ktip:
            self.setToolTip(ktip)

    def _tone_color(self):
        return {
            "accent": theme.ACCENT,
            "good": theme.GOOD,
            "warn": theme.ACCENT2,
            "bad": theme.DANGER,
            "blue": theme.ACCENT4,
        }.get(self._tone, theme.TEXT)

    def _apply_style(self):
        col = self._tone_color()
        self.setStyleSheet(
            f"KPICard {{ background:{theme.BG_BASE}; border:1px solid {theme.GRID}; "
            f"border-left:3px solid {col}; border-radius:6px; }}"
        )


class ModulePage(QWidget):
    """Base interactive engineering page with KPI HUD cards, VNA crosshair bar,
    Pin Baseline ghost overlay, 1-click Reset, .s2p export, and collapsible Theory drawer."""

    TITLE = ("Ενότητα", "Module")
    SUBTITLE = ("", "")

    @staticmethod
    def _t(x):
        if isinstance(x, (tuple, list)):
            return i18n.tr(*x)
        return x

    def __init__(self):
        super().__init__()
        self._last_solve_ms = 0.0
        self._solve_callback = None
        self._vna_callback = None
        self._pro_mode = False
        self._has_kpis = False

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 8, 12, 8)
        root.setSpacing(5)

        # ---- Clean single-row Page Header: Title + Compact Action Pills ----
        hdr = QHBoxLayout()
        hdr.setSpacing(6)
        hdr.addWidget(theme.heading(self._t(self.TITLE), size=13.5))
        hdr.addStretch()

        self.btn_guide = QPushButton(i18n.tr("? Οδηγός", "? Guide"))
        self.btn_guide.setObjectName("secondary")
        self.btn_guide.setCheckable(True)
        self.btn_guide.setChecked(False)
        self.btn_guide.setToolTip(i18n.tr(
            "Άνοιγμα/κλείσιμο Οδηγού Φοιτητή (👁 Τι βλέπεις · 🎛 Χειριστήρια · 🧪 Δοκίμασε αυτό!)",
            "Open/close Student Guide drawer (👁 What you see · 🎛 Controls · 🧪 Try this!)"
        ))
        self.btn_guide.toggled.connect(self._toggle_guide_drawer)
        hdr.addWidget(self.btn_guide)

        self.btn_zoom = QPushButton("🔍")
        self.btn_zoom.setObjectName("secondary")
        self.btn_zoom.setCheckable(True)
        self.btn_zoom.setFixedWidth(34)
        self.btn_zoom.setToolTip(i18n.tr("Εμφάνιση/απόκρυψη εργαλείων Zoom & Pan", "Show/hide Matplotlib Zoom & Pan toolbar"))
        self.btn_zoom.toggled.connect(self._toggle_zoom_bar)
        hdr.addWidget(self.btn_zoom)

        self.btn_pin = QPushButton(i18n.tr("📌 Αναφορά", "📌 Pin Baseline"))
        self.btn_pin.setObjectName("secondary")
        self.btn_pin.setCheckable(True)
        self.btn_pin.setToolTip(i18n.tr("Παγώνει τις τρέχουσες 1D καμπύλες ως διακεκομμένη σύγκριση",
                                        "Freeze current 1D curves as dashed ghost reference"))
        self.btn_pin.toggled.connect(self._toggle_pin)
        hdr.addWidget(self.btn_pin)

        self.btn_s2p = QPushButton("⤓ .s2p")
        self.btn_s2p.setObjectName("secondary")
        self.btn_s2p.setToolTip(i18n.tr("Εξαγωγή Touchstone .s2p (ADS / QUCS / scikit-rf)",
                                        "Export Touchstone .s2p (ADS / QUCS / scikit-rf)"))
        self.btn_s2p.clicked.connect(self.export_s2p)
        hdr.addWidget(self.btn_s2p)

        self.btn_reset = QPushButton(i18n.tr("↺ Επαναφορά", "↺ Reset"))
        self.btn_reset.setObjectName("secondary")
        self.btn_reset.setToolTip(i18n.tr("Επαναφορά όλων των παραμέτρων", "Reset all controls to defaults"))
        self.btn_reset.clicked.connect(self.reset_defaults)
        hdr.addWidget(self.btn_reset)
        root.addLayout(hdr)

        # Live 1-line "👁 What You're Seeing" strip (updates dynamically on dropdown changes!)
        self._current_seeing_html = guides.page_guide(self.__class__.__name__) or self._t(self.SUBTITLE)
        self.visual_guide_lbl = QLabel()
        self.visual_guide_lbl.setWordWrap(True)
        self.visual_guide_lbl.setTextFormat(Qt.RichText)
        self.visual_guide_lbl.setStyleSheet(
            f"background:{theme.BG_PANEL}; color:{theme.TEXT}; border:1px solid {theme.GRID};"
            f"border-left:3px solid {theme.ACCENT}; border-radius:5px; padding:5px 10px; font-size:11.5px;"
        )
        if self._current_seeing_html:
            self.visual_guide_lbl.setText("👁 " + self._current_seeing_html)
        else:
            self.visual_guide_lbl.setVisible(False)
        root.addWidget(self.visual_guide_lbl)

        # Collapsible 3-section "? Guide" Student Drawer (hidden by default; 1 click opens!)
        self.guide_drawer = QFrame()
        self.guide_drawer.setStyleSheet(
            f"QFrame {{ background:{theme.BG_PANEL}; border:1px solid {theme.ACCENT}; "
            f"border-left:4px solid {theme.ACCENT}; border-radius:6px; }}"
        )
        gd_lay = QVBoxLayout(self.guide_drawer)
        gd_lay.setContentsMargins(12, 8, 12, 8)
        gd_lay.setSpacing(5)
        self.guide_seeing_lbl = QLabel()
        self.guide_seeing_lbl.setWordWrap(True)
        self.guide_seeing_lbl.setTextFormat(Qt.RichText)
        self.guide_seeing_lbl.setStyleSheet(f"border:none; background:transparent; color:{theme.TEXT}; font-size:12px;")

        self.guide_controls_lbl = QLabel()
        self.guide_controls_lbl.setWordWrap(True)
        self.guide_controls_lbl.setTextFormat(Qt.RichText)
        self.guide_controls_lbl.setStyleSheet(f"border:none; background:transparent; color:{theme.TEXT}; font-size:11.5px;")

        self.guide_try_lbl = QLabel()
        self.guide_try_lbl.setWordWrap(True)
        self.guide_try_lbl.setTextFormat(Qt.RichText)
        self.guide_try_lbl.setStyleSheet(
            f"border:none; background:{theme.BG_BASE}; color:{theme.TEXT}; "
            f"border-radius:4px; padding:5px 8px; font-size:12px;"
        )

        gd_lay.addWidget(self.guide_seeing_lbl)
        gd_lay.addWidget(self.guide_controls_lbl)
        gd_lay.addWidget(self.guide_try_lbl)
        self.guide_drawer.setVisible(False)
        root.addWidget(self.guide_drawer)

        # ---- Main Horizontal Splitter: Controls | Canvas Workspace ----
        self.splitter = QSplitter(Qt.Horizontal)
        self.splitter.setChildrenCollapsible(False)

        self.control_box = QWidget()
        self.control_form = QFormLayout(self.control_box)
        self.control_form.setSpacing(6)
        self.control_form.setContentsMargins(4, 4, 8, 6)
        self.control_form.setLabelAlignment(Qt.AlignLeft)
        self.control_form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)
        self.control_form.setRowWrapPolicy(QFormLayout.DontWrapRows)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidget(self.control_box)
        scroll.setMinimumWidth(285)
        self.control_scroll = scroll

        # Right workspace: KPI HUD strip -> Plots -> Collapsible Theory Drawer (VNA lives in StatusBar!)
        self.canvas_host = QWidget()
        right_v = QVBoxLayout(self.canvas_host)
        right_v.setContentsMargins(6, 0, 0, 0)
        right_v.setSpacing(4)

        self.kpi_strip = QWidget()
        self.kpi_layout = QHBoxLayout(self.kpi_strip)
        self.kpi_layout.setContentsMargins(0, 0, 0, 2)
        self.kpi_layout.setSpacing(8)
        self.kpi_strip.setVisible(False)
        right_v.addWidget(self.kpi_strip)

        self.canvas_container = QVBoxLayout()
        self.canvas_container.setContentsMargins(0, 0, 0, 0)
        self.canvas_container.setSpacing(2)
        right_v.addLayout(self.canvas_container, stretch=1)

        # Collapsible Theory / Design Rule bottom drawer
        self.theory_wrap = QWidget()
        tw_l = QVBoxLayout(self.theory_wrap)
        tw_l.setContentsMargins(0, 2, 0, 0)
        tw_l.setSpacing(3)
        self.theory_btn = QPushButton(i18n.tr("📖 Φυσική & Κανόνας Σχεδίασης ▸", "📖 Physics & Design Rule ▸"))
        self.theory_btn.setObjectName("secondary")
        self.theory_btn.setCheckable(True)
        self.theory_btn.setChecked(False)
        self.theory_btn.setStyleSheet("text-align:left; padding:4px 10px; font-size:11.5px;")
        self.theory_body = theme.body("", color=theme.TEXT, size=12)
        self.theory_body.setStyleSheet(
            f"background:{theme.BG_PANEL}; color:{theme.TEXT}; border:1px solid {theme.GRID};"
            f"border-radius:6px; padding:8px 10px; font-size:12px;"
        )
        self.theory_body.setVisible(False)
        self.theory_btn.toggled.connect(self._toggle_theory)
        tw_l.addWidget(self.theory_btn)
        tw_l.addWidget(self.theory_body)
        self.theory_wrap.setVisible(False)
        right_v.addWidget(self.theory_wrap)

        self.splitter.addWidget(scroll)
        self.splitter.addWidget(self.canvas_host)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setSizes([315, 960])

        root.addWidget(self.splitter, stretch=1)

        self.build_controls(self.control_form)
        self.build_canvas()
        if hasattr(self, "canvas") and isinstance(self.canvas, MplCanvas):
            self.canvas.attach_vna_readout(self._forward_vna)
        else:
            self.btn_zoom.setVisible(False)
            self.btn_pin.setVisible(False)

        self._populate_guide_drawer()
        self._apply_ui_density()
        self._run_timed_update()

    def _forward_vna(self, html_text):
        if self._vna_callback:
            self._vna_callback(html_text)

    def _toggle_zoom_bar(self, visible):
        for tb in self.findChildren(StyledNavToolbar):
            tb.setVisible(bool(visible))

    def set_pro_mode(self, pro):
        """Progressive disclosure: Student mode hides duplicate/pro chrome; Pro shows everything."""
        self._pro_mode = bool(pro)
        self._apply_ui_density()

    def _apply_ui_density(self):
        has_canvas = hasattr(self, "canvas") and isinstance(self.canvas, MplCanvas)
        self.btn_pin.setVisible(has_canvas and self._pro_mode)
        self.btn_s2p.setVisible(hasattr(self, "export_s2p_data") and self._pro_mode)
        # Eliminate duplicate numeric box in Student mode whenever Top KPI HUD Cards already show the metrics!
        if hasattr(self, "readout") and self.readout is not None:
            self.readout.setVisible((not self._has_kpis) or self._pro_mode)

    def _run_timed_update(self):
        t0 = time.perf_counter()
        self.update_plot()
        self._last_solve_ms = (time.perf_counter() - t0) * 1000.0
        if self._solve_callback:
            self._solve_callback(self._last_solve_ms)

    def _toggle_theory(self, open_):
        self.theory_body.setVisible(open_)
        self.theory_btn.setText(
            i18n.tr("📖 Φυσική & Κανόνας Σχεδίασης ▾", "📖 Physics & Design Rule ▾") if open_
            else i18n.tr("📖 Φυσική & Κανόνας Σχεδίασης ▸", "📖 Physics & Design Rule ▸")
        )

    def _toggle_pin(self, checked):
        if not hasattr(self, "canvas") or not isinstance(self.canvas, MplCanvas):
            return
        if checked:
            ok = self.canvas.pin_baseline()
            if ok:
                self.btn_pin.setText(i18n.tr("📌 Αναφορά Ενεργή (κλικ=αφαίρεση)", "📌 Baseline Pinned (click=clear)"))
            else:
                self.btn_pin.setChecked(False)
        else:
            self.canvas.clear_baseline()
            self.btn_pin.setText(i18n.tr("📌 Καρφίτσωμα Αναφοράς", "📌 Pin Baseline"))

    def _toggle_guide_drawer(self, open_):
        self.guide_drawer.setVisible(bool(open_))
        # Hide the slim 1-line strip while the full 3-section drawer is open so there is zero duplication!
        if self._current_seeing_html:
            self.visual_guide_lbl.setVisible(not bool(open_))

    def _populate_guide_drawer(self):
        """Fill the 3-section Student Guide Drawer with this page's live visual guide, controls, and 30s experiment."""
        self.guide_seeing_lbl.setText("👁 " + (self._current_seeing_html or self._t(self.SUBTITLE)))
        # Auto-summarize this page's actual left-panel parameters + header buttons
        ctrl_names = []
        for i in range(self.control_form.rowCount()):
            li = self.control_form.itemAt(i, QFormLayout.LabelRole)
            fi = self.control_form.itemAt(i, QFormLayout.FieldRole)
            if li and li.widget() and isinstance(li.widget(), QLabel):
                txt = li.widget().text().strip(" :")
                if txt and len(txt) < 42:
                    ctrl_names.append(txt)
            elif fi and fi.widget() and hasattr(fi.widget(), "_pcb_param"):
                txt = fi.widget()._pcb_param[0].text().strip(" :")
                if txt:
                    ctrl_names.append(txt)
        ctrl_names = ctrl_names[:7]
        if ctrl_names:
            c_list = " · ".join(f"<i>{c}</i>" for c in ctrl_names)
            c_html = i18n.tr(
                f"<b>🎛 Χειριστήρια σελίδας:</b> {c_list}<br>",
                f"<b>🎛 Page Controls:</b> {c_list}<br>",
            )
        else:
            c_html = ""
        self.guide_controls_lbl.setText(c_html + guides.header_buttons_guide())

        try_txt = guides.page_try_this(self.__class__.__name__)
        if try_txt:
            self.guide_try_lbl.setText(
                i18n.tr(f"<b>🧪 Δοκίμασε σε 30 δευτερόλεπτα:</b> {try_txt}",
                        f"<b>🧪 Try this (30-sec experiment):</b> {try_txt}")
            )
            self.guide_try_lbl.setVisible(True)
        else:
            self.guide_try_lbl.setVisible(False)

    def set_visual_guide(self, html_text):
        """Update BOTH the live 1-line strip AND the '? Guide' drawer whenever a dropdown/mode changes."""
        if not html_text:
            return
        self._current_seeing_html = html_text
        self.visual_guide_lbl.setText("👁 " + html_text)
        self.guide_seeing_lbl.setText("👁 " + html_text)
        if not self.btn_guide.isChecked():
            self.visual_guide_lbl.setVisible(True)

    def set_kpis(self, items):
        """Render top KPI telemetry HUD cards: items = [(title, value, tone), ...]."""
        while self.kpi_layout.count():
            it = self.kpi_layout.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        if not items:
            self._has_kpis = False
            self.kpi_strip.setVisible(False)
            self._apply_ui_density()
            return
        for title, value, tone in items:
            self.kpi_layout.addWidget(KPICard(title, value, tone), stretch=1)
        self._has_kpis = True
        self.kpi_strip.setVisible(True)
        self._apply_ui_density()

    def reset_defaults(self):
        """Restore every slider, spinbox, combo, and checkbox to its initial default."""
        for w in self.control_box.findChildren(QWidget):
            if not hasattr(w, "_pcb_default"):
                continue
            d = w._pcb_default
            w.blockSignals(True)
            if isinstance(w, QSlider):
                w.setValue(d)
            elif isinstance(w, (QSpinBox, QDoubleSpinBox)):
                w.setValue(d)
            elif isinstance(w, QComboBox):
                w.setCurrentIndex(d)
            elif isinstance(w, QCheckBox):
                w.setChecked(d)
            w.blockSignals(False)
            if isinstance(w, QSlider):
                # Trigger valueChanged once to sync numeric pill text
                w.valueChanged.emit(w.value())
        if hasattr(self, "_reset_sim"):
            self._reset_sim()
        elif hasattr(self, "_reset"):
            self._reset()
        else:
            self._run_timed_update()

    def apply_global_substrate(self, sub_index):
        """Sync page's substrate combo (if it has `self.sub`) with the global stackup bar."""
        if hasattr(self, "sub") and isinstance(self.sub, QComboBox):
            if 0 <= sub_index < self.sub.count() and self.sub.currentIndex() != sub_index:
                self.sub.setCurrentIndex(sub_index)

    def set_controls_visible(self, visible):
        self.control_scroll.setVisible(visible)

    def page_title(self):
        return self._t(self.TITLE)

    def export_s2p(self):
        if not hasattr(self, "export_s2p_data"):
            return
        res = self.export_s2p_data()
        if not res:
            return
        freqs_hz, S11, S21, comment = res
        path, _ = QFileDialog.getSaveFileName(
            self, i18n.tr("Εξαγωγή Touchstone .s2p", "Export Touchstone .s2p"),
            "pcb_network.s2p", "Touchstone (*.s2p)"
        )
        if path:
            TS.write_touchstone_s2p(path, freqs_hz, S11, S21, comment=comment)
            QMessageBox.information(self, "Touchstone .s2p",
                                    i18n.tr(f"Εξήχθη επιτυχώς στο:\n{path}", f"Exported Touchstone .s2p to:\n{path}"))

    def collect_parameters(self):
        out = []
        for w in self.control_box.findChildren(QWidget):
            p = getattr(w, "_pcb_param", None)
            if p:
                out.append((p[0].text().strip(" :"), p[1].text()))
        form = self.control_form
        for r in range(form.rowCount()):
            li = form.itemAt(r, QFormLayout.LabelRole)
            fi = form.itemAt(r, QFormLayout.FieldRole)
            lab = li.widget() if li else None
            fld = fi.widget() if fi else None
            if fld is None:
                continue
            name = lab.text().strip(" :") if isinstance(lab, QLabel) else ""
            if isinstance(fld, QComboBox):
                out.append((name, fld.currentText()))
            elif isinstance(fld, (QSpinBox, QDoubleSpinBox)):
                out.append((name, fld.text()))
            elif isinstance(fld, QLineEdit):
                out.append((name, fld.text()))
            elif isinstance(fld, QCheckBox):
                out.append((fld.text(), "✓" if fld.isChecked() else "✗"))
        return out

    def collect_readouts(self):
        res = []
        for w in self.control_box.findChildren(QLabel):
            t = w.text()
            if "<b>" in t:
                t = re.sub(r"<br\s*/?>", "\n", t)
                t = html.unescape(re.sub(r"<[^>]+>", "", t))
                res.append(t.strip())
        return res

    def figures(self):
        return [c.figure for c in self.findChildren(FigureCanvas)]

    def export_report(self, path, author=""):
        """Export PDF lab report with parameters, readouts, and figures."""
        from matplotlib.backends.backend_pdf import PdfPages
        from matplotlib.figure import Figure as _Fig

        params = self.collect_parameters()
        reads = self.collect_readouts()
        with PdfPages(path) as pdf:
            cover = _Fig(figsize=(8.27, 11.69))
            ax = cover.add_axes([0.08, 0.05, 0.84, 0.9])
            ax.axis("off")
            y = 0.98
            ax.text(0, y, "PCB RF & Signal Integrity Studio", fontsize=11, color="#00a886",
                    weight="bold", va="top")
            y -= 0.035
            ax.text(0, y, self.page_title(), fontsize=15, weight="bold", va="top", wrap=True)
            y -= 0.05
            meta = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            if author:
                meta = f"{author}  ·  {meta}"
            ax.text(0, y, meta, fontsize=10, color="#555555", va="top")
            y -= 0.05
            ax.text(0, y, i18n.tr("Παράμετροι", "Parameters"), fontsize=12, weight="bold", va="top")
            y -= 0.03
            for name, val in params[:40]:
                ax.text(0.02, y, f"{name}", fontsize=9.5, va="top")
                ax.text(0.62, y, f"{val}", fontsize=9.5, va="top", family="monospace")
                y -= 0.022
            if reads:
                y -= 0.02
                ax.text(0, y, i18n.tr("Αποτελέσματα", "Results"), fontsize=12, weight="bold", va="top")
                y -= 0.03
                for block in reads:
                    for line in block.splitlines():
                        if y < 0.02:
                            break
                        ax.text(0.02, y, line, fontsize=9.5, va="top")
                        y -= 0.021
                    y -= 0.008
            pdf.savefig(cover)
            for fig in self.figures():
                theme.light_print_style(fig)
                pdf.savefig(fig, facecolor="white")
        self.update_plot()
        for fig in self.figures():
            theme.apply_mpl_style(fig)
            fig.canvas.draw_idle()

    def build_controls(self, form):
        pass

    def build_canvas(self):
        pass

    def update_plot(self):
        pass

    def add_theory(self, html_text):
        """Place theory/design rule cleanly into the collapsible bottom drawer."""
        self.theory_body.setText(html_text)
        self.theory_wrap.setVisible(True)

    def add_export_button(self, data_fn, label=None):
        if label is None:
            label = i18n.tr("⤓ Εξαγωγή CSV", "⤓ Export CSV")
        btn = QPushButton(label)
        btn.setObjectName("secondary")

        def _save():
            try:
                header, rows = data_fn()
            except Exception:
                return
            path, _ = QFileDialog.getSaveFileName(
                self, i18n.tr("Αποθήκευση CSV", "Save CSV"), "pcb_data.csv", "CSV (*.csv)"
            )
            if not path:
                return
            with open(path, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(header)
                w.writerows(rows)

        btn.clicked.connect(_save)
        self.control_form.addRow(btn)
        return btn
