# ⚡ PCB RF & Signal Integrity Studio

Interactive desktop teaching & simulation studio (**PySide6 + NumPy + SciPy + Matplotlib**) for **RF PCB Design & Signal Integrity** — designed so teachers and students can *feel* the board as an electromagnetic wave and as a copper electron.

Bilingual **English / Ελληνικά** (live menu switcher), projector presentation mode (`F5`), PDF lab reports (`Ctrl+P`), and **real numerical solvers** (2D sparse Laplace PDE cross-section solver, 2D planar Yee FDTD wave solver, Telegrapher's wave & synthetic TDR engine, Hammerstad–Jensen / Kirschning–Jansen dispersive models).

## 🚀 Launch

```bash
cd PCB_Design_Studio
pip install -e .        # or: pip install -r requirements.txt
pcb-studio              # or: python run.py  /  python -m pcb_studio.main
```

## 🧭 Modules (28 Interactive Pages)

| Chapter | Modules | Real Physics & Visuals |
|---|---|---|
| **Ch. 1 · Be the Electron, Be the Wave** | Wave vs. Electron · Return Current (DC vs. RF) · Skin Effect & Roughness | Live animated E-field wave in dielectric vs. slow copper electron drift (mm/s), ground return current snapping from least-R to least-L (3H rule), 2D copper skin/proximity crowding + Hammerstad roughness loss |
| **Ch. 2 · 2D Fields & RF Substrates** | Microstrip Fringing Fields · Topologies (Microstrip / Stripline / CPWG / Diff) · Substrate Showdown | **Real 2D Laplace PDE solver** ($\nabla\cdot(\varepsilon\nabla\Phi)=0$) showing air fringing, solder mask shift, Even vs. Odd differential fields; 9 real laminates (FR-4, FR-408HR, Megtron 6, Rogers RO4350B / RO4003C / RT5880 / RO3010, Polyimide, Alumina) up to 40 GHz |
| **Ch. 3 · Good vs. Bad PCB Layout** | 90° vs. Mitered/Curved Bends · Split Ground Plane · TDR Mismatch · Vias & Via Stubs · Crosstalk & Guard Traces · Serpentine Meander Skew · Differential Skew & EMI · Decoupling PDN · IPC-2152 Heating & Thermal Reliefs | Side-by-side **live 2D FDTD waves**, synthetic TDR scope, $\lambda/4$ via-stub notch & backdrilling, Stripline vs. Microstrip FEXT, floating vs. stitched guard trace, accordion meander shortcut, fiber-weave & FCC 3m EMI, PDN anti-resonance, 2D thermal cross-section & thermal relief spokes |
| **Ch. 4 · RF Filters, Smith & FDTD** | Resonators & RF Microstrip Filters · Smith Chart & Microstrip Matching · Interactive 2D FDTD Sandbox · VNA Measurement vs. Model (`.s1p/.s2p`) | Stepped-Z LPF, Coupled-Line/Hairpin BPF, $\lambda/4$ stub notch, $\lambda/2$ resonator with animated voltage wave; physical mm stub/$\lambda/4$ copper layouts; **mouse-editable 2D FDTD canvas** (paint copper, cut GND slots, drop vias); Touchstone loader + $\varepsilon_r/\tan\delta$ fitter |
| **Ch. 5 · Teaching & Classroom** | Guided Design Labs (6) · Predict → Reveal (PCB Myths) · Step-by-Step LaTeX · Problem Generator · Practice Quiz | Auto-checked labs with progressive hints & progress tracking, misconception buster, dynamic LaTeX derivations, Moodle XML / GIFT / PDF batch problem export |

## ⌨️ Classroom Shortcuts

`F5` Presentation / Projector mode · `F6` Hide/show control panel · `F7` Hide/show navigation · `F11` Full screen · `Ctrl+F` Find page · `Ctrl+P` Export PDF lab report · `Ctrl+E` Export PNG

## 📦 Build Standalone Windows Installer & Portable `.exe` (Zero Python Install)

```powershell
cd PCB_Design_Studio
.\build_installer.ps1    # -> dist\PCB_RF_Studio_Setup.exe (Recommended Windows Installer)
.\build_exe.ps1          # -> dist\PCB_RF_Studio.exe (Portable single-file .exe)
```

## 🧪 Verification

```bash
python tests/test_core_physics.py     # Pozar / Wadell / Bogatin / IPC-2141 physics benchmarks
python tests/test_gui_smoke.py        # Headless Qt smoke test of all 28 pages in both EN & EL
python -m pytest                      # or run both via pytest
```

## 📄 License

© 2026 **Vasileios Banakos** — [Non-Commercial Source-Available License](LICENSE) (All Rights Reserved).  
Free for personal study, university teaching, and classroom demonstrations with attribution. Commercial use, rebranding, or republishing without written permission is prohibited.
