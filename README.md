<p align="right">
  <b>English</b> | <a href="README.vi.md">Tiếng Việt</a>
</p>

# Cross-Special — Super-HD Solid White & Solid Black Cursor Collection

The **Special Editions** collection featuring **3 distinct geometric families** × **2 pure solid colorways** (**Solid White** & **Solid Black**, non-inverted) — **6 complete Windows cursor packs (102 cursors total)** rendered analytically via **Signed Distance Fields (SDF)** in **32-bit RGBA** up to **`256 × 256` px** with **60 FPS `.ani` animations** (`JifRate = 1`).

---

## 1. StarCross Special (`✦`) — `StarCross-White` & `StarCross-Black`

Replaces ordinary `+` crosshairs with a sculpted **4-pointed astroid sparkle star (`✦`)** — complete with twinkling orbiting constellation micro-stars (`working.ani`), spinning pulsing star choreography (`busy.ani`), and diamond-sparkle focus brackets (`link.ani`).

![StarCross Special 1920x1080 Preview](previews/starcross_1920x1080.gif)

---

## 2. CrossPlus Solid (`+`) — `CrossPlus-White` & `CrossPlus-Black`

The architectural square **`+`** reimagined in pure **Solid White** and **Solid Black** — zero 1bpp jaggedness, crisp contrasting hairline rim, soft ambient drop shadow, and silky 60 FPS sub-pixel `.ani` motion.

![CrossPlus Solid 1920x1080 Preview](previews/crossplus_1920x1080.gif)

---

## 3. HyphenCross Solid (`-`) — `HyphenCross-White` & `HyphenCross-Black`

The wide aerodynamic horizon cross (**`━━ · ━━`**) distilled into pure monochrome **Solid White** and **Solid Black** with razor-crisp opposite-polarity outlines.

![HyphenCross Solid 1920x1080 Preview](previews/hyphencross_1920x1080.gif)

---

## Technical Highlights

- **Pure Solid Monochrome (No Invert)** — Bold flat Solid White (`#FFFFFF`) with razor black hairline rim, or Solid Black (`#0C0D12`) with crisp pure white rim + soft ambient drop shadow so every pack remains legible on Light, Dark, and 50% Mid-Gray backgrounds.
- **Analytical SDF Anti-Aliasing** — Exact mathematical distance fields for curves, 45° chevrons, and razor-sharp `✦` star points.
- **Multi-DPI Super-HD** — Static `.cur` files embed **6 sizes (`32, 48, 64, 96, 128, 256 px`)**; 60 FPS `.ani` files embed **5 sizes (`32, 48, 64, 96, 128 px`)** in native 32-bit RGBA PNG-in-CUR/ANI format.
- **All 17 Windows Cursor Roles** per pack (13 static `.cur` + 4 animated 60 FPS `.ani`: `working.ani`, `busy.ani`, `link.ani`, `help.ani`).

---

## Installation

### Option 1 — Instant PowerShell Install (No Admin Required)

Pick any of the 6 folders (`StarCross-White`, `StarCross-Black`, `CrossPlus-White`, `CrossPlus-Black`, `HyphenCross-White`, `HyphenCross-Black`):

```powershell
powershell -ExecutionPolicy Bypass -File .\StarCross-White\Apply-Cursor.ps1
```

Restore Windows default cursors anytime:
```powershell
powershell -ExecutionPolicy Bypass -File .\StarCross-White\Apply-Cursor.ps1 -RestoreDefault
```

### Option 2 — Standard Windows `Install.inf`

1. Right-click **`Install.inf`** inside your chosen pack folder → **Install** *(Windows 11: **Show more options** → **Install**)*.
2. Press `Win + R`, run `main.cpl` → **Pointers** tab → pick the installed scheme → **OK**.

---

## Building from Source

Requires Python 3.10+, `numpy`, and `Pillow`:

```powershell
pip install numpy pillow
python generate_specials.py
```

---

## Full Cursor Ecosystem

- **[dotarma/crossplus](https://github.com/dotarma/crossplus)** — Original 1bpp hardware XOR inverted `+` cursor pack
- **[dotarma/hyphencross](https://github.com/dotarma/hyphencross)** — Super-HD satin obsidian & frost `HyphenCross (-)` with optical cyan/sapphire accents
- **[dotarma/CHRD](https://github.com/dotarma/CHRD)** — 144Hz/240Hz+ DWM VSync cursor daemon bypassing Windows' 60 FPS `.ani` cap

## License

Licensed under the **MIT License** — see [LICENSE.md](LICENSE.md) ([Bản dịch Tiếng Việt](LICENSE.vi.md)).
