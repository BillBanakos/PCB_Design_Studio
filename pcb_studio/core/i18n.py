"""
core/i18n.py — Bilingual UI (Greek / English) + projector font scaling.

Every module uses tr(el, en) for clean, leak-free bilingual rendering.
"""

import re

LANG = "en"          # "el" | "en" (user can switch live in menu)
FONT_SCALE = 1.0     # 1.0 normal, ~1.45 presentation mode (F5)

_FONT_PX = re.compile(r"font-size\s*:\s*(\d+(?:\.\d+)?)px")
_HOOKED = False


def set_language(lang):
    global LANG
    LANG = "el" if str(lang).lower().startswith("el") else "en"


def set_font_scale(scale):
    global FONT_SCALE
    FONT_SCALE = float(scale)


def tr(el, en):
    """Return text for the active language."""
    return el if LANG == "el" else en


def scale_css(css):
    """Scale font-size:Npx declarations by FONT_SCALE."""
    if FONT_SCALE == 1.0 or not isinstance(css, str) or "font-size" not in css:
        return css
    return _FONT_PX.sub(lambda m: f"font-size:{float(m.group(1)) * FONT_SCALE:.0f}px", css)


def install_hooks():
    """Install lightweight font-scaling hooks for projector mode."""
    global _HOOKED
    if _HOOKED:
        return
    _HOOKED = True
    from PySide6.QtWidgets import QWidget

    orig_ss = QWidget.setStyleSheet

    def _set_ss(self, css):
        return orig_ss(self, scale_css(css))

    QWidget.setStyleSheet = _set_ss

    from matplotlib.figure import Figure
    orig_draw = Figure.draw

    def _fig_draw(self, renderer):
        try:
            prepare_figure(self)
        except Exception:
            pass
        return orig_draw(self, renderer)

    Figure.draw = _fig_draw


def prepare_figure(fig):
    """Scale matplotlib text sizes when presentation mode is active."""
    from matplotlib.text import Text
    if FONT_SCALE == 1.0:
        return
    for t in fig.findobj(Text):
        if getattr(t, "_pcb_scale", 1.0) != FONT_SCALE:
            base = t.get_fontsize() / getattr(t, "_pcb_scale", 1.0)
            t.set_fontsize(base * FONT_SCALE)
            t._pcb_scale = FONT_SCALE
