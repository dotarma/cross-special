<p align="right">
  <a href="README.md">English</a> | <b>Tiếng Việt</b>
</p>

# Cross-Special — Bộ Sưu Tập Con Trỏ Super-HD Phiên Bản Đặc Biệt

Bộ sưu tập **Phiên bản Đặc biệt (Specials)** gồm **4 bộ Hardware XOR Invert Super-HD** + **6 dòng Solid** trên **4 series phong cách** (**Standard**, **NoShadows**, **NoBorders**, **NoShadows+Borders**) — tổng cộng **52 bộ con trỏ Windows hoàn chỉnh (884 file cursor)** lên tới **`256 × 256` px** kèm **animation `.ani` 60 FPS** (`JifRate = 1`).

---

## Bảng So Sánh Variant Series (`NoShadows`, `NoBorders`, `NoShadows+Borders`)

Mỗi dòng màu Solid đều có đầy đủ **4 phiên bản phong cách** (cho cả **Solid White** & **Solid Black**):

| Series | Thư mục | Viền (Border) | Bóng đổ (Shadow) | Phong cách |
| --- | --- | :---: | :---: | --- |
| **Standard** | Thư mục gốc (`./<Dòng>-White`, `./<Dòng>-Black`) | Bật | Bật | Tương phản tối đa trên mọi nền Sáng, Tối & Xám 50% |
| **NoShadows Series** | [`NoShadows/`](NoShadows/) | Bật | Tắt | Viền mảnh sắc lẹm, phẳng gọn không bóng đổ |
| **NoBorders Series** | [`NoBorders/`](NoBorders/) | Tắt | Bật | Tối giản không viền nổi nhẹ trên lớp bóng mềm |
| **NoShadows+Borders Series** | [`NoShadows+Borders/`](NoShadows+Borders/) | Tắt | Tắt | Hình khối Solid phẳng thuần 100% không viền, không bóng |

![Bảng so sánh Variant Series 1920x1080](previews/series_comparison_1920x1080.gif)

---

## 1. Dòng Super-HD Hardware XOR Invert — `CrossPlus-Invert`, `CrossPixel-Invert`, `Crossquare-Invert`, `HyphenCross-Invert`

Con trỏ **đảo màu phần cứng thật 1bpp Hardware XOR (`~ScreenColor`)** dựng sắc nét tới **`256 × 256` px** kèm **animation `.ani` 60 FPS** — không độ trễ, nét chuẩn trên mọi mức DPI 125%–300% và đảo màu trực tiếp trên cả nền Sáng, Tối lẫn nền màu RGB:

- **`CrossPlus-Invert`** — Chữ thập `+` SDF giải tích với sao chổi XOR vuốt nhọn 60 FPS.
- **`CrossPixel-Invert`** — Pixel Art `32 × 32` sắc nét phóng Nearest-Neighbor lên tới `256 × 256`.
- **`Crossquare-Invert`** — Hình học vuông 100% không bo tròn, gồm **quỹ đạo sao chổi vuông 90°** trong `working.ani`.
- **`HyphenCross-Invert`** — Dáng cánh ngang (`━━ · ━━`) với sao chổi kép xoay đối cực trong `busy.ani`.

![CrossPlus-Invert HD 1920x1080 Preview](previews/crossplus_invert_1920x1080.gif)

<details>
<summary>Xem trước CrossPixel-Invert, Crossquare-Invert &amp; HyphenCross-Invert (GIF 1920×1080)</summary>

![CrossPixel-Invert HD 1920x1080 Preview](previews/crosspixel_invert_1920x1080.gif)

![Crossquare-Invert HD 1920x1080 Preview](previews/crossquare_invert_1920x1080.gif)

![HyphenCross-Invert HD 1920x1080 Preview](previews/hyphencross_invert_1920x1080.gif)

</details>

---

## 2. CrossPixel HD (`+` Pixel Art) — `CrossPixel-White` & `CrossPixel-Black`

Phong cách **Pixel Art độ nét cao** dựng chuẩn trên lưới `32 × 32` đối xứng tuyệt đối (không mờ nhòe!) với viền pixel 1px khép kín, bóng đổ bậc thang pixel `(+1, +1)`, sao chổi pixel 4 bậc sáng và phóng **Nearest-Neighbor** vuông vức lên tới **`256 × 256` px** (khối `8 × 8` pixel). Có đủ trong cả 3 Variant Series.

![CrossPixel HD 1920x1080 Preview](previews/crosspixel_1920x1080.gif)

---

## 3. Crossquare (`▪` Vuông 100%) — `Crossquare-White` & `Crossquare-Black`

Mọi chi tiết tròn, đường cong và đầu bo đều biến thành **hình học vuông góc 90° sắc cạnh**: khung vuông `Unavailable`, **quỹ đạo sao chổi chạy quanh viền hình vuông** trong `working.ani`, 4 hạt vuông góc trong `busy.ani`, dấu hỏi `?` vuông góc kèm chấm vuông trong `help.ani`, ghim vị trí vuông rỗng và biểu tượng người vuông khối. Có đủ trong cả 3 Variant Series.

![Crossquare 1920x1080 Preview](previews/crossquare_1920x1080.gif)

---

## 4. StarCross Minimalist (`✦` Tối giản) — `StarCross-Minimalist-White` & `StarCross-Minimalist-Black`

Phiên bản **StarCross tinh giản**: giữ lại ngôi sao **`✦`** ở những vị trí đắt giá (`Normal`, 1 sao xoay thở duy nhất ở `Busy`, 1 sao + vòng sao chổi ở `Working`, 1 sao + khung góc gọn ở `Link`, chấm sao nhỏ tinh tế ở `Precision` và biểu tượng `Help`/`Pin`/`Person`), đồng thời lược bớt các ngôi sao 4 cánh thừa trên các con trỏ kéo kích thước, nhập chữ, cấm, mũi tên lên và bút viết. Có đủ trong cả 3 Variant Series.

![StarCross Minimalist 1920x1080 Preview](previews/starcross_minimalist_1920x1080.gif)

---

## 5. StarCross Special (`✦`) — `StarCross-White` & `StarCross-Black`

Bản chòm sao đầy đủ với sao nhỏ xoay theo quỹ đạo (`working.ani`), 5 sao xoay nhịp thở (`busy.ani`), 4 góc sao lấp lánh (`link.ani`) và điểm nhấn `✦` trên các vai trò tiện ích. Có đủ trong cả 3 Variant Series.

![StarCross Special 1920x1080 Preview](previews/starcross_1920x1080.gif)

---

## 6. CrossPlus Solid (`+`) — `CrossPlus-White` & `CrossPlus-Black`

Chữ thập vuông **`+`** trong hai tông **Solid Trắng thuần** và **Solid Đen thuần**, khử răng cưa SDF giải tích và animation `.ani` 60 FPS siêu mượt. Có đủ trong cả 3 Variant Series.

![CrossPlus Solid 1920x1080 Preview](previews/crossplus_1920x1080.gif)

---

## 7. HyphenCross Solid (`-`) — `HyphenCross-White` & `HyphenCross-Black`

Dáng cánh ngang **`━━ · ━━`** của HyphenCross phiên bản **Solid Trắng & Đen thuần khiết**. Có đủ trong cả 3 Variant Series.

![HyphenCross Solid 1920x1080 Preview](previews/hyphencross_1920x1080.gif)

---

## Điểm nổi bật kỹ thuật

- **52 bộ hoàn chỉnh / 884 file cursor** — Đủ 17 vai trò con trỏ Windows mỗi bộ (13 `.cur` tĩnh + 4 `.ani` 60 FPS: `working.ani`, `busy.ani`, `link.ani`, `help.ani`), đã kiểm chứng 0 lỗi bằng Win32 `LoadImageW`.
- **Super-HD đa độ phân giải DPI** — File `.cur` tĩnh nhúng **6 cỡ (`32, 48, 64, 96, 128, 256 px`)**; file `.ani` 60 FPS nhúng **5 cỡ (`32, 48, 64, 96, 128 px`)** chuẩn 32-bit RGBA PNG-in-CUR/ANI (riêng `CrossPlus-Invert` dùng 1bpp Hardware XOR DIB thật).
- **Tên Scheme riêng cho từng Series** — Cài `Crossquare White (NoShadows)` sẽ không ghi đè bản `Crossquare White` chuẩn.

---

## Cách cài đặt

### Cách 1 — Cài & áp dụng ngay bằng PowerShell (không cần quyền Admin)

Chạy `Apply-Cursor.ps1` trong bất kỳ thư mục bộ con trỏ nào (ở thư mục gốc hoặc trong `NoShadows/`, `NoBorders/`, `NoShadows+Borders/`):

```powershell
# Ví dụ bản Standard:
powershell -ExecutionPolicy Bypass -File .\Crossquare-White\Apply-Cursor.ps1

# Bản Super-HD Hardware XOR Invert:
powershell -ExecutionPolicy Bypass -File .\CrossPlus-Invert\Apply-Cursor.ps1

# Ví dụ bản Variant Series (NoShadows / NoBorders / NoShadows+Borders):
powershell -ExecutionPolicy Bypass -File .\NoBorders\StarCross-Minimalist-White\Apply-Cursor.ps1
```

Khôi phục con trỏ mặc định Windows bất cứ lúc nào:
```powershell
powershell -ExecutionPolicy Bypass -File .\CrossPlus-White\Apply-Cursor.ps1 -RestoreDefault
```

### Cách 2 — Cài chuẩn Windows qua `Install.inf` hoặc app WCH

1. Chuột phải **`Install.inf`** trong thư mục phiên bản bạn thích → **Install** *(Windows 11: **Show more options** → **Install**)*.
2. Nhấn `Win + R`, gõ `main.cpl` → tab **Pointers** → chọn bộ con trỏ vừa cài → **OK** — hoặc dùng **[WCH (Windows Cursor Helper)](https://github.com/dotarma/WCH)** để import 1 chạm cả thư mục và chỉnh chính xác kích thước pixel (`16–256 px`).

---

## Tự build từ mã nguồn

Yêu cầu Python 3.10+, `numpy` và `Pillow` (tự động chạy song song đa nhân CPU):

```powershell
pip install numpy pillow
python generate_specials.py
```

---

## Hệ sinh thái con trỏ liên quan

- **[dotarma/WCH](https://github.com/dotarma/WCH)** — Công cụ Windows Cursor Helper gọn nhẹ viết bằng Rust + WinUI 3 (chỉnh từng 1px, Raw 1:1, X-Mouse, quản lý 17 slot, patch FPS `.ani`)
- **[dotarma/crossplus](https://github.com/dotarma/crossplus)** — Bản gốc `+` tối giản 1bpp hardware XOR invert thật
- **[dotarma/hyphencross](https://github.com/dotarma/hyphencross)** — Bản Super-HD satin Obsidian & Frost `HyphenCross (-)` có chấm tâm xanh quang học
- **[dotarma/CHRD](https://github.com/dotarma/CHRD)** — Daemon VSync 144Hz/240Hz+ phá trần 60 FPS `.ani` cho Windows

## Giấy phép

Phát hành theo **Giấy phép MIT** — xem [LICENSE.vi.md](LICENSE.vi.md) (Bản tiếng Anh chính thức: [LICENSE.md](LICENSE.md)).
