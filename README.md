<p align="right">
  <b>English</b> | <a href="README.vi.md">Tiếng Việt</a>
</p>

# Cross-Special — Super-HD Special Editions Cursor Collection

The **Special Editions** collection featuring **7 distinct cursor families** and **3 clean variant series** (**NoShadows**, **NoBorders**, **NoShadows+Borders**) — **49 complete Windows cursor packs (833 cursors total)** rendered up to **`256 × 256` px** with native **60 FPS `.ani` animations** (`JifRate = 1`).

---

## Variant Series Matrix (`NoShadows`, `NoBorders`, `NoShadows+Borders`)

Every solid family ships in **4 styling editions** (both **Solid White** & **Solid Black**):

| Series | Folder | Border / Rim | Drop Shadow | Ideal For |
| --- | --- | :---: | :---: | --- |
| **Standard** | Root (`./<Family>-White`, `./<Family>-Black`) | On | On | Maximum contrast on Light, Dark & 50% Mid-Gray |
| **NoShadows Series** | [`NoShadows/`](NoShadows/) | On | Off | Ultra-crisp flat hairline silhouette with zero drop shadow |
| **NoBorders Series** | [`NoBorders/`](NoBorders/) | Off | On | Frameless floating minimalism over a soft ambient shadow |
| **NoShadows+Borders Series** | [`NoShadows+Borders/`](NoShadows+Borders/) | Off | Off | 100% raw pure flat solid geometry (zero outline, zero shadow) |

![Cross-Special Variant Series Matrix 1920x1080](previews/series_comparison_1920x1080.gif)

---

## 1. CrossPlus-Invert HD (`+` Hardware XOR) — `CrossPlus-Invert`

True **Windows 1bpp Hardware XOR Screen Inversion (`~ScreenColor`)** upgraded to **Super-HD multi-DPI analytical SDF geometry** up to **`256 × 256` px** with silky **60 FPS `.ani` animations** (including an analytically tapered orbiting XOR comet in `working.ani`). Zero lag, crystal-sharp at 125%–300% DPI scaling, and automatic complementary inversion across Light, Dark, and vivid RGB color backgrounds.

![CrossPlus-Invert HD 1920x1080 Preview](previews/crossplus_invert_1920x1080.gif)

---

## 2. CrossPixel HD (`+` Pixel Art) — `CrossPixel-White` & `CrossPixel-Black`

Artisan **High-Definition Pixel Art** crafted on an exact symmetrical `32 × 32` pixel grid (zero blur!) with watertight 1px pixel borders, crisp `(+1, +1)` stepped retro pixel shadows, quantized 4-tier pixel-art orbital comet, and razor-sharp Nearest-Neighbor scaling up to **`256 × 256` px** (`8 × 8` pixel blocks). Also included in all 3 Variant Series.

![CrossPixel HD 1920x1080 Preview](previews/crosspixel_1920x1080.gif)

---

## 3. Crossquare (`▪` 100% Square) — `Crossquare-White` & `Crossquare-Black`

Every single circle, arc, and rounded capsule turned into **razor-sharp 90° square & orthogonal geometry**: hollow square `Unavailable` frame, **90° square-track comet orbit** in `working.ani`, square corner pips in `busy.ani`, orthogonal squared `?` mark with a square dot in `help.ani`, hollow square map pin, and blocky geometric person badge. Also included in all 3 Variant Series.

![Crossquare 1920x1080 Preview](previews/crossquare_1920x1080.gif)

---

## 4. StarCross Minimalist (`✦` Minimal) — `StarCross-Minimalist-White` & `StarCross-Minimalist-Black`

A restrained, ultra-clean take on StarCross: keeps the sculpted **`✦`** where it shines (`Normal`, solitary turning `Busy`, single-star `Working`, clean L-bracket `Link`, delicate `Precision` center pinpoint, and `Help`/`Pin`/`Person` emblems) while stripping redundant extra 4-pointed stars from resize arrows, text I-beam, unavailable, alternate, and handwriting cursors. Also included in all 3 Variant Series.

![StarCross Minimalist 1920x1080 Preview](previews/starcross_minimalist_1920x1080.gif)

---

## 5. StarCross Special (`✦`) — `StarCross-White` & `StarCross-Black`

Full constellation edition with twinkling orbiting micro-stars (`working.ani`), 5-star counter-breathing spin (`busy.ani`), diamond-sparkle focus corners (`link.ani`), and `✦` accents across utility roles. Also included in all 3 Variant Series.

![StarCross Special 1920x1080 Preview](previews/starcross_1920x1080.gif)

---

## 6. CrossPlus Solid (`+`) — `CrossPlus-White` & `CrossPlus-Black`

The architectural square **`+`** in pure **Solid White** and **Solid Black** with analytical SDF anti-aliasing and 60 FPS sub-pixel `.ani` animations. Also included in all 3 Variant Series.

![CrossPlus Solid 1920x1080 Preview](previews/crossplus_1920x1080.gif)

---

## 7. HyphenCross Solid (`-`) — `HyphenCross-White` & `HyphenCross-Black`

The wide aerodynamic horizon cross (**`━━ · ━━`**) distilled into pure monochrome **Solid White** and **Solid Black**. Also included in all 3 Variant Series.

![HyphenCross Solid 1920x1080 Preview](previews/hyphencross_1920x1080.gif)

---

## Technical Highlights

- **49 Complete Packs / 833 Cursors** — All 17 Windows cursor roles per pack (13 static `.cur` + 4 animated 60 FPS `.ani`: `working.ani`, `busy.ani`, `link.ani`, `help.ani`), verified with native Win32 `LoadImageW`.
- **Multi-DPI Super-HD** — Static `.cur` files embed **6 sizes (`32, 48, 64, 96, 128, 256 px`)**; 60 FPS `.ani` files embed **5 sizes (`32, 48, 64, 96, 128 px`)** in 32-bit RGBA PNG-in-CUR/ANI (or true 1bpp hardware XOR DIB for `CrossPlus-Invert`).
- **Distinct Scheme Names per Series** — Installing e.g. `Crossquare White (NoShadows)` will never overwrite standard `Crossquare White`.

---

## Installation

### Option 1 — Instant PowerShell Install (No Admin Required)

Run `Apply-Cursor.ps1` inside any root pack or series pack folder:

```powershell
# Standard Edition example:
powershell -ExecutionPolicy Bypass -File .\Crossquare-White\Apply-Cursor.ps1

# Super-HD Hardware XOR Invert:
powershell -ExecutionPolicy Bypass -File .\CrossPlus-Invert\Apply-Cursor.ps1

# Variant Series example (NoShadows / NoBorders / NoShadows+Borders):
powershell -ExecutionPolicy Bypass -File .\NoBorders\StarCross-Minimalist-White\Apply-Cursor.ps1
```

Restore Windows default cursors anytime:
```powershell
powershell -ExecutionPolicy Bypass -File .\CrossPlus-White\Apply-Cursor.ps1 -RestoreDefault
```

### Option 2 — Standard Windows `Install.inf` or WCH GUI

1. Right-click **`Install.inf`** inside your chosen pack folder → **Install** *(Windows 11: **Show more options** → **Install**)*.
2. Press `Win + R`, run `main.cpl` → **Pointers** tab → pick the installed scheme → **OK** — or use **[WCH (Windows Cursor Helper)](https://github.com/dotarma/WCH)** for instant one-click folder import and exact pixel sizing (`16–256 px`).

---

## Building from Source

Requires Python 3.10+, `numpy`, and `Pillow` (runs across multiple CPU cores automatically):

```powershell
pip install numpy pillow
python generate_specials.py
```

---

## Full Cursor Ecosystem

- **[dotarma/WCH](https://github.com/dotarma/WCH)** — Lightweight native Rust + WinUI 3 Windows Cursor Helper (1px exact sizing, 1:1 raw curves, X-Mouse, 17-slot manager, `.ani` FPS patcher)
- **[dotarma/crossplus](https://github.com/dotarma/crossplus)** — Original minimalist 1bpp hardware XOR inverted `+` cursor pack
- **[dotarma/hyphencross](https://github.com/dotarma/hyphencross)** — Super-HD satin obsidian & frost `HyphenCross (-)` with optical cyan/sapphire accents
- **[dotarma/CHRD](https://github.com/dotarma/CHRD)** — 144Hz/240Hz+ DWM VSync cursor daemon bypassing Windows' 60 FPS `.ani` cap

## License

Licensed under the **MIT License** — see [LICENSE.md](LICENSE.md) ([Bản dịch Tiếng Việt](LICENSE.vi.md)).
