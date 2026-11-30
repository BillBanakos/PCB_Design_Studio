# -*- mode: python ; coding: utf-8 -*-
"""
Fast --onedir PyInstaller spec for the Windows Installer (Inno Setup).

Unlike --onefile (which unpacks ~100 MB to %TEMP% on every launch), --onedir
launches in ~1.5 seconds and compresses smaller inside PCB_RF_Studio_Setup.exe!

Build:
    .\build_installer.ps1
Output:
    dist/PCB_RF_Studio/PCB_RF_Studio.exe  ->  dist/PCB_RF_Studio_Setup.exe
"""

import glob
import os
import sys

ROOT = os.path.abspath(SPECPATH)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

block_cipher = None

ICON_PATH = os.path.join(ROOT, "pcb_studio", "assets", "app_icon.ico")


def _discover_pkg_modules(pkg_rel):
    """Explicitly list package + every .py submodule so dynamic importlib loads always work."""
    pkg_name = pkg_rel.replace("/", ".").replace("\\", ".")
    mods = [pkg_name]
    for path in sorted(glob.glob(os.path.join(ROOT, pkg_rel, "*.py"))):
        stem = os.path.splitext(os.path.basename(path))[0]
        if stem != "__init__":
            mods.append(f"{pkg_name}.{stem}")
    return mods


MODULE_IMPORTS = _discover_pkg_modules("pcb_studio/modules")
CORE_IMPORTS = _discover_pkg_modules("pcb_studio/core")
assert len(MODULE_IMPORTS) >= 28, f"Expected >=28 modules, found {len(MODULE_IMPORTS)}"

a = Analysis(
    ["run.py"],
    pathex=[ROOT],
    binaries=[],
    datas=[
        ("pcb_studio/examples", "pcb_studio/examples"),
        ("pcb_studio/assets", "pcb_studio/assets"),
    ],
    hiddenimports=(
        ["pcb_studio"]
        + MODULE_IMPORTS
        + CORE_IMPORTS
        + [
            "scipy.sparse.linalg",
            "scipy.sparse.linalg._dsolve",
            "scipy.optimize",
            "scipy.special",
            "scipy.special._ufuncs",
            "matplotlib.backends.backend_qtagg",
            "matplotlib.backends.backend_pdf",
        ]
    ),
    hookspath=[],
    runtime_hooks=[],
    excludes=[
        # Unrelated heavy libraries
        "tkinter", "_tkinter", "PyQt5", "PyQt6", "wx", "gtk",
        "torch", "torchaudio", "torchvision", "tensorflow",
        "pandas", "sympy", "IPython", "jupyter", "notebook",
        "pytest", "selenium", "PIL.ImageQt", "cv2", "sklearn",
        # Unused PySide6 sub-modules (~150 MB savings!)
        "PySide6.QtWebEngine", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets",
        "PySide6.QtQuick", "PySide6.QtQml", "PySide6.QtMultimedia", "PySide6.QtMultimediaWidgets",
        "PySide6.Qt3DCore", "PySide6.Qt3DRender", "PySide6.Qt3DInput", "PySide6.Qt3DLogic",
        "PySide6.QtBluetooth", "PySide6.QtCharts", "PySide6.QtDataVisualization",
        "PySide6.QtDesigner", "PySide6.QtHelp", "PySide6.QtLocation", "PySide6.QtNfc",
        "PySide6.QtPositioning", "PySide6.QtRemoteObjects", "PySide6.QtSensors",
        "PySide6.QtSerialPort", "PySide6.QtSql", "PySide6.QtTest", "PySide6.QtWebChannel",
        "PySide6.QtWebSockets", "PySide6.QtPdf", "PySide6.QtPdfWidgets", "PySide6.QtGraphs",
    ],
    cipher=block_cipher,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="PCB_RF_Studio",
    icon=ICON_PATH if os.path.exists(ICON_PATH) else None,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    name="PCB_RF_Studio",
)
