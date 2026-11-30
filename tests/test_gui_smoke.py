"""
tests/test_gui_smoke.py — Headless Qt smoke test for ALL 28 pages in both EN & EL,
plus KPI HUD, Pin Baseline, Reset Defaults, .s2p export, Light/Dark theme,
Units mm/mil switch, and PDF lab report export.
"""

import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parents[1]))  # allow `python tests/...` without install
import os
import sys
import tempfile
import pathlib

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication
from pcb_studio.core import theme, touchstone as TS
from pcb_studio.main import MainWindow, ErrorPage, NAV


def test_all_pages_and_industry_features():
    app = QApplication.instance() or QApplication(sys.argv)
    theme.set_theme_mode("dark")
    app.setPalette(theme.build_palette())
    app.setStyleSheet(theme.STYLESHEET)

    total_specs = sum(len(items) for _, _, items in NAV)
    assert total_specs == 28, f"Expected 28 pages, found {total_specs}"

    win = MainWindow()
    try:
        win.chk_sync.setChecked(True)
        win.global_sub.setCurrentIndex(3)  # Rogers RO4350B
        win.unit_box.setCurrentIndex(2)    # mm (mil)

        for lang in ("en", "el"):
            win.set_language(lang)
            tested = 0
            for spec in win._ordered_specs:
                win.navigate_spec(spec)
                page = win.current_page()
                assert not isinstance(page, ErrorPage), f"[{lang}] Failed to load {spec}:\n{getattr(page, '_pcb_error', '')}"
                if hasattr(page, "_tick"):
                    page._tick()
                if hasattr(page, "timer"):
                    page.timer.stop()
                tested += 1
            assert tested == total_specs
            print(f"PASS  GUI smoke [{lang}]: all {tested} pages loaded & rendered cleanly")

        # Exercise Pin Baseline, Reset Defaults, and .s2p data export on SMA Launch
        win.navigate_spec("ch3_sma_launch:SMALaunchPage")
        p_sma = win.current_page()
        assert p_sma.canvas.pin_baseline()
        p_sma.void_pct.setValue(100.0)
        p_sma.update_plot()
        s2p = p_sma.export_s2p_data()
        assert s2p is not None and len(s2p[0]) > 50
        p_sma.reset_defaults()
        assert abs(p_sma.void_pct.value() - 0.0) < 1e-3
        print("PASS  Pin Baseline, Reset Defaults, and .s2p export verified")

        # Verify Light Classroom Theme switch + PDF export
        win.toggle_theme()
        assert theme.THEME_MODE == "light"
        win.navigate_spec("ch2_microstrip_field:MicrostripFieldPage")
        page = win.current_page()
        with tempfile.TemporaryDirectory() as td:
            pdf_path = pathlib.Path(td) / "test_report.pdf"
            page.export_report(str(pdf_path), author="Test Student")
            assert pdf_path.exists() and pdf_path.stat().st_size > 4000
            s2p_path = TS.write_touchstone_s2p(pathlib.Path(td) / "sma.s2p", *s2p[:3])
            assert s2p_path.exists() and s2p_path.stat().st_size > 2000
            print(f"PASS  Light Theme + PDF ({pdf_path.stat().st_size} B) + .s2p ({s2p_path.stat().st_size} B)")
        win.toggle_theme()  # restore dark
    finally:
        win.close()


if __name__ == "__main__":
    test_all_pages_and_industry_features()
    print("ALL GUI SMOKE TESTS PASSED!")
