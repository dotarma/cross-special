<p align="right">
  <a href="README.md">English</a> | <b>Tiếng Việt</b>
</p>

# Cross-Special — Bộ Sưu Tập Con Trỏ Super-HD Màu Solid Trắng & Đen

Bộ sưu tập **Phiên bản Đặc biệt (Specials)** gồm **3 dòng thiết kế riêng biệt** × **2 tông màu Solid thuần** (**Solid White** & **Solid Black**, không dùng invert) — tổng cộng **6 bộ con trỏ Windows hoàn chỉnh (102 file cursor)** được dựng giải tích bằng **Signed Distance Fields (SDF)** chuẩn **32-bit RGBA** lên tới **`256 × 256` px** kèm **animation `.ani` 60 FPS** (`JifRate = 1`).

---

## 1. StarCross Special (`✦`) — `StarCross-White` & `StarCross-Black`

Thay thế dấu `+` quen thuộc bằng **ngôi sao 4 cánh lõm sắc nét (`✦`)** — đi kèm chòm sao nhỏ lấp lánh xoay quanh quỹ đạo (`working.ani`), sao `✦` xoay nhịp thở cùng 4 sao góc (`busy.ani`) và chòm sao khung co giãn (`link.ani`).

![StarCross Special 1920x1080 Preview](previews/starcross_1920x1080.gif)

---

## 2. CrossPlus Solid (`+`) — `CrossPlus-White` & `CrossPlus-Black`

Chữ thập vuông **`+`** cổ điển được tái thiết kế với **màu Solid Trắng thuần** và **Solid Đen thuần** — khử răng cưa mượt tuyệt đối ở mọi DPI, viền đối cực mảnh sắc nét, bóng đổ mềm và animation 60 FPS sub-pixel.

![CrossPlus Solid 1920x1080 Preview](previews/crossplus_1920x1080.gif)

---

## 3. HyphenCross Solid (`-`) — `HyphenCross-White` & `HyphenCross-Black`

Dáng cánh ngang **`━━ · ━━`** của HyphenCross phiên bản **Solid Trắng & Đen thuần khiết** với viền tương phản sắc nét.

![HyphenCross Solid 1920x1080 Preview](previews/hyphencross_1920x1080.gif)

---

## Điểm nổi bật kỹ thuật

- **Màu Solid thuần (không invert)** — Lõi trắng tinh (`#FFFFFF`) viền đen mảnh hoặc lõi đen tuyền (`#0C0D12`) viền trắng mảnh kèm bóng đổ mềm, giúp nổi rõ trên cả nền sáng, tối lẫn nền xám 50%.
- **Khử răng cưa SDF giải tích** — Đường cong, mũi tên 45° và 4 đỉnh nhọn của ngôi sao `✦` mịn tuyệt đối không răng cưa.
- **Super-HD đa độ phân giải DPI** — File `.cur` tĩnh nhúng đủ **6 kích thước (`32, 48, 64, 96, 128, 256 px`)**; file `.ani` 60 FPS nhúng **5 kích thước (`32, 48, 64, 96, 128 px`)** chuẩn 32-bit RGBA PNG-in-CUR/ANI.
- **Đủ 17 vai trò con trỏ Windows** cho từng bộ (13 `.cur` tĩnh + 4 `.ani` 60 FPS: `working.ani`, `busy.ani`, `link.ani`, `help.ani`).

---

## Cách cài đặt

### Cách 1 — Cài & áp dụng ngay bằng PowerShell (không cần quyền Admin)

Chọn bất kỳ thư mục nào trong 6 bộ (`StarCross-White`, `StarCross-Black`, `CrossPlus-White`, `CrossPlus-Black`, `HyphenCross-White`, `HyphenCross-Black`):

```powershell
powershell -ExecutionPolicy Bypass -File .\StarCross-White\Apply-Cursor.ps1
```

Khôi phục con trỏ mặc định Windows bất cứ lúc nào:
```powershell
powershell -ExecutionPolicy Bypass -File .\StarCross-White\Apply-Cursor.ps1 -RestoreDefault
```

### Cách 2 — Cài chuẩn Windows qua `Install.inf`

1. Chuột phải **`Install.inf`** trong thư mục phiên bản bạn thích → **Install** *(Windows 11: **Show more options** → **Install**)*.
2. Nhấn `Win + R`, gõ `main.cpl` → tab **Pointers** → chọn bộ con trỏ vừa cài → **OK**.

---

## Tự build từ mã nguồn

Yêu cầu Python 3.10+, `numpy` và `Pillow`:

```powershell
pip install numpy pillow
python generate_specials.py
```

---

## Hệ sinh thái con trỏ liên quan

- **[dotarma/crossplus](https://github.com/dotarma/crossplus)** — Bản gốc `+` tối giản 1bpp hardware XOR invert thật
- **[dotarma/hyphencross](https://github.com/dotarma/hyphencross)** — Bản Super-HD satin Obsidian & Frost `HyphenCross (-)` có chấm tâm xanh quang học
- **[dotarma/CHRD](https://github.com/dotarma/CHRD)** — Daemon VSync 144Hz/240Hz+ phá trần 60 FPS `.ani` cho Windows

## Giấy phép

Phát hành theo **Giấy phép MIT** — xem [LICENSE.vi.md](LICENSE.vi.md) (Bản tiếng Anh chính thức: [LICENSE.md](LICENSE.md)).
