"""
core/fdtd_widget.py — Ultra-fast 60 FPS native Qt QImage/QPainter 2D FDTD viewport.

Bypasses Matplotlib's CPU redraw bottleneck by mapping Ez / <Ez^2> directly through
a precomputed 256-entry RGB LUT + vectorized copper/slot/via edge blending into a
QImage composited natively by Qt (~0.4 ms/frame -> silky 60 FPS + zero-lag mouse painting!).
"""

import time
import numpy as np
from PySide6.QtWidgets import QWidget, QSizePolicy
from PySide6.QtGui import QImage, QPainter, QColor, QFont, QPen
from PySide6.QtCore import Qt, QRect, Signal
import matplotlib

from . import theme, i18n


def _build_lut(cmap_obj):
    """Precompute a (256, 3) uint8 RGB lookup table from any matplotlib colormap."""
    rgba = cmap_obj(np.linspace(0.0, 1.0, 256))
    return (rgba[:, :3] * 255.0).astype(np.uint8)


_LUT_WAVE = _build_lut(theme.PCB_WAVE_CMAP)
_LUT_ENERGY = _build_lut(matplotlib.colormaps["inferno"])


def _mask_outline(mask):
    """Fast 1-pixel morphological boundary of a boolean 2D mask."""
    if not np.any(mask):
        return mask
    interior = np.zeros_like(mask)
    interior[1:-1, 1:-1] = (
        mask[1:-1, 1:-1]
        & mask[:-2, 1:-1] & mask[2:, 1:-1]
        & mask[1:-1, :-2] & mask[1:-1, 2:]
    )
    return mask & (~interior)


class FDTDWidget(QWidget):
    """Native 60 FPS Qt canvas for PCBFDTD2D with crisp copper/slot/via overlays
    and optional mouse click-and-drag painting."""

    cell_painted = Signal(int, int)  # (ix, iy) in FDTD grid coordinates

    def __init__(self, title="", title_color=None, paintable=False, parent=None):
        super().__init__(parent)
        self._title = title
        self._title_color = title_color or theme.TEXT
        self._paintable = paintable
        self._dragging = False
        self._sim = None
        self._energy_mode = False
        self._annotations = []  # list of (x_frac, y_frac, text, hex_color)
        self._rgb_buf = None    # keep reference alive for QImage zero-copy
        self._qimg = None
        self._t_last = time.perf_counter()
        self._fps_ema = 60.0
        self._show_hud = True

        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumHeight(185)
        if paintable:
            self.setCursor(Qt.CrossCursor)

    def set_title(self, text, color=None):
        self._title = text
        if color is not None:
            self._title_color = color
        self.update()

    def set_annotations(self, items):
        """items: list of (x_frac, y_frac, text, hex_color) with y_frac=0 at bottom."""
        self._annotations = list(items)
        self.update()

    def set_energy_mode(self, energy_on):
        self._energy_mode = bool(energy_on)

    def render_sim(self, sim):
        """Convert sim.Ez (or sqrt(sim.avg)) + copper/slot/via masks into a QImage in <0.5 ms."""
        self._sim = sim
        now = time.perf_counter()
        dt = now - self._t_last
        if dt > 1e-4:
            self._fps_ema = 0.88 * self._fps_ema + 0.12 * min(120.0, 1.0 / dt)
        self._t_last = now

        # Flip vertically so FDTD y=0 is at the bottom (matching origin="lower")
        if self._energy_mode:
            A = np.sqrt(sim.avg.T[::-1, :])
            vmax = max(float(np.percentile(A, 99.5)), 1e-4)
            idx = np.clip((A / vmax * 255.0), 0, 255).astype(np.uint8)
            rgb = _LUT_ENERGY[idx].copy()
        else:
            ez = sim.Ez.T[::-1, :]
            s = max(float(np.percentile(np.abs(ez), 99.6)), 0.045)
            idx = np.clip(((ez / s) * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
            rgb = _LUT_WAVE[idx].copy()

        # Overlay copper trace tint + crisp metallic copper border
        cu = sim.copper.T[::-1, :]
        if np.any(cu):
            # Subtle warm copper tint (alpha ~0.22)
            rgb[cu, 0] = np.minimum(255, (rgb[cu, 0].astype(np.uint16) * 198 + 224 * 58) >> 8).astype(np.uint8)
            rgb[cu, 1] = np.minimum(255, (rgb[cu, 1].astype(np.uint16) * 198 + 139 * 58) >> 8).astype(np.uint8)
            rgb[cu, 2] = np.minimum(255, (rgb[cu, 2].astype(np.uint16) * 198 + 67 * 58) >> 8).astype(np.uint8)
            edge_cu = _mask_outline(cu)
            rgb[edge_cu] = (245, 176, 110)

        # Overlay ground-plane slot (electric cyan tint + bright outline)
        sl = sim.slot.T[::-1, :]
        if np.any(sl):
            rgb[sl, 0] = ((rgb[sl, 0].astype(np.uint16) * 165) >> 8).astype(np.uint8)
            rgb[sl, 1] = np.minimum(255, (rgb[sl, 1].astype(np.uint16) * 165 + 245 * 91) >> 8).astype(np.uint8)
            rgb[sl, 2] = np.minimum(255, (rgb[sl, 2].astype(np.uint16) * 165 + 255 * 91) >> 8).astype(np.uint8)
            edge_sl = _mask_outline(sl)
            rgb[edge_sl] = (0, 245, 255)

        # Overlay stitching vias / PEC posts (crisp white-cyan cores)
        pec = sim.pec.T[::-1, :]
        if np.any(pec):
            rgb[pec] = (235, 255, 252)

        # Subtle dashed-style PML boundary frame
        n = sim.npml
        h, w, _ = rgb.shape
        if 2 * n < w and 2 * n < h:
            pml_col = (58, 74, 82)
            rgb[n, n:w - n:2] = pml_col
            rgb[h - n - 1, n:w - n:2] = pml_col
            rgb[n:h - n:2, n] = pml_col
            rgb[n:h - n:2, w - n - 1] = pml_col

        self._rgb_buf = np.ascontiguousarray(rgb)
        self._qimg = QImage(self._rgb_buf.data, w, h, 3 * w, QImage.Format_RGB888)
        self.update()

    def _image_rect(self):
        pad_top = 24 if self._title else 4
        pad_bot = 20  # Reserve crisp 1-line micro color key below the live wave
        return QRect(4, pad_top, max(10, self.width() - 8), max(10, self.height() - pad_top - pad_bot))

    def _draw_color_key(self, p, r):
        """Subtle 1-line color legend right below the live 60 FPS FDTD wave card."""
        y_top = r.bottom() + 2
        h_bar = max(14, self.height() - y_top - 1)
        f = QFont()
        f.setPointSize(7.5)
        p.setFont(f)
        fm = p.fontMetrics()

        if self._energy_mode:
            items = [
                ("#101216", i18n.tr("Σκούρο = Κενό/Null", "Dark = Null")),
                ("#ff7b29", i18n.tr("Κόκκινο/Κίτρινο = Ισχυρή Ενέργεια ⟨Ez²⟩", "Red/Gold = High Energy ⟨Ez²⟩")),
                ("#f5b06e", i18n.tr("Χαλκός", "Copper")),
                ("#00f5ff", i18n.tr("Σχισμή GND", "GND Slot")),
                ("#ebfffc", "Via"),
            ]
        else:
            items = [
                ("#00e5ff", "+Ez"),
                ("#ff9e3b", "−Ez"),
                ("#141920", i18n.tr("Σκούρο = 0", "Dark = 0")),
                ("#f5b06e", i18n.tr("Χαλκός", "Copper")),
                ("#00f5ff", i18n.tr("Σχισμή GND", "GND Slot")),
                ("#ebfffc", "Via"),
            ]

        # Measure total width so the micro-legend sits centered cleanly
        gap = 10
        sw = 7
        total_w = sum(sw + 4 + fm.horizontalAdvance(lbl) for _, lbl in items) + gap * (len(items) - 1)
        x = max(r.left() + 4, r.left() + (r.width() - total_w) // 2)
        cy = y_top + h_bar // 2

        for hex_col, lbl in items:
            if x + sw + 20 > r.right():
                break
            p.setPen(QPen(QColor(theme.GRID), 1))
            p.setBrush(QColor(hex_col))
            p.drawEllipse(x, cy - sw // 2, sw, sw)
            x += sw + 4
            p.setPen(QColor(theme.TEXT_DIM))
            tw = fm.horizontalAdvance(lbl)
            p.drawText(x, y_top, tw + 2, h_bar, Qt.AlignVCenter | Qt.AlignLeft, lbl)
            x += tw + gap

    def paintEvent(self, _ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        p.fillRect(self.rect(), QColor(theme.BG_PANEL))

        # Crisp title bar above viewport
        if self._title:
            f = QFont()
            f.setPointSize(9)
            f.setBold(True)
            p.setFont(f)
            p.setPen(QColor(self._title_color))
            p.drawText(QRect(6, 2, self.width() - 12, 20), Qt.AlignCenter, self._title)

        r = self._image_rect()
        if self._qimg is not None:
            p.drawImage(r, self._qimg)

        # Border frame
        p.setPen(QPen(QColor(theme.GRID), 1))
        p.drawRect(r)

        # Custom annotations (e.g. AGGRESSOR / VICTIM)
        if self._annotations:
            fa = QFont()
            fa.setPointSize(8)
            fa.setBold(True)
            p.setFont(fa)
            for xf, yf, txt, col in self._annotations:
                px = r.left() + int(xf * r.width())
                py = r.bottom() - int(yf * r.height())
                p.setPen(QColor(col))
                p.drawText(px, py, txt)

        # Subtle HUD chip in top-right corner of image (t in periods + live FPS)
        if self._show_hud and self._sim is not None:
            t_T = self._sim.t * self._sim.S / self._sim.ppw
            hud = f"t = {t_T:.1f} T  ·  {self._fps_ema:.0f} fps"
            fh = QFont("Consolas", 8)
            p.setFont(fh)
            fm = p.fontMetrics()
            tw = fm.horizontalAdvance(hud) + 12
            hr = QRect(r.right() - tw - 6, r.top() + 5, tw, 18)
            p.fillRect(hr, QColor(12, 16, 20, 175))
            p.setPen(QColor("#9beeff"))
            p.drawText(hr, Qt.AlignCenter, hud)

        # Subtle 1-line color key right at the bottom of the live wave card
        self._draw_color_key(p, r)

        p.end()

    def _emit_paint(self, pos):
        if not self._paintable or self._sim is None:
            return
        r = self._image_rect()
        if not r.contains(pos):
            return
        fx = (pos.x() - r.left()) / max(r.width(), 1)
        fy = 1.0 - (pos.y() - r.top()) / max(r.height(), 1)
        ix = int(np.clip(round(fx * (self._sim.nx - 1)), 0, self._sim.nx - 1))
        iy = int(np.clip(round(fy * (self._sim.ny - 1)), 0, self._sim.ny - 1))
        self.cell_painted.emit(ix, iy)

    def mousePressEvent(self, ev):
        if self._paintable and ev.button() == Qt.LeftButton:
            self._dragging = True
            self._emit_paint(ev.position().toPoint())

    def mouseMoveEvent(self, ev):
        if self._paintable and self._dragging:
            self._emit_paint(ev.position().toPoint())

    def mouseReleaseEvent(self, _ev):
        self._dragging = False
