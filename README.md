# HƯỚNG DẪN CÀI ĐẶT & SỬ DỤNG PLUGIN THAI MAPPER

**Thai Mapper** là plugin QGIS chuyên dụng (tương thích QGIS 3.30+ / Python 3 / PyQt5) dùng để tự động hóa 100% quy trình biên tập bản đồ hiện trạng rừng theo đúng quy chuẩn:
- **Thông tư 16/2025/TT-BNNMT** (mô hình địa giới hành chính 2 cấp: Tỉnh - Xã, bỏ cấp Huyện).
- **Tiêu chuẩn Quốc gia TCVN 11565:2016**.
- Hệ tọa độ chuẩn: **VN-2000 Đắk Lắk múi 3°, kinh tuyến trục 108°30' (`EPSG:9218`)**.

---

## 1. CÁCH KÍCH HOẠT NHANH TRÊN QGIS (ĐÃ TỰ ĐỘNG CÀI ĐẶT SẴN)

Plugin đã được cài đặt và đồng bộ sẵn vào thư mục Plugins của QGIS trên máy tính của bạn tại:
`%APPDATA%\QGIS\QGIS3\profiles\default\python\plugins\thai_mapper`

### Các bước kích hoạt trên giao diện QGIS:
1. Mở phần mềm **QGIS (3.30 trở lên)**.
2. Trên thanh menu chính, chọn **Plugins (Tiện ích mở rộng)** ➔ **Manage and Install Plugins... (Quản lý và cài đặt tiện ích...)**.
3. Chọn tab **Installed (Đã cài đặt)** ở khung bên trái.
4. Tìm plugin tên **Thai Mapper** và **tích chọn ô vuông `[x]`** bên cạnh để kích hoạt.
5. Biểu tượng của plugin sẽ xuất hiện ngay trên **Plugin Toolbar** và trong Menu **Plugins ➔ Thai Mapper**.

> **Mẹo sao chép thủ công sang máy khác:**
> Chỉ cần copy toàn bộ thư mục `thai_mapper` và dán vào:
> ```powershell
> %APPDATA%\QGIS\QGIS3\profiles\default\python\plugins
> ```

---

## 2. TÍNH NĂNG CHÍNH CỦA THAI MAPPER

### Giao diện hộp thoại (Dialog) trực quan:
- **Tên xã:** Nhập tên xã (ví dụ: `DANG KANG`), tự động đoán tên xã từ tên lớp dữ liệu đang mở.
- **Năm hiện trạng:** Mặc định là `2025`.
- **Tỷ lệ bản đồ:** Tùy chọn nhanh `10000`, `15000`, `25000` (hoặc gõ tỷ lệ tùy biến).
- **Tùy chọn tích chọn:**
  - `[x] Tự động chuẩn hóa màu & nhãn các lớp`
  - `[x] Tự động tạo Print Layout chuẩn`
- **Nút "Chạy biên tập (1-Click)":** Tự động chuẩn hóa toàn bộ bản đồ và trang in chỉ với 1 cú click chuột.
- **Nút "Xuất file QML":** Lưu style `.qml` của lớp `_runght` ra thư mục tùy chọn để sử dụng lại.
- **Nút "Nạp Style vào QGIS (Style Manager)":** Nạp trọn bộ 405+ biểu tượng chuẩn TCVN 11565:2016 & TT 16/2025 vào QGIS Style Manager (Tag: `Thai Mapper TCVN11565-2016`) chỉ với 1 cú click.

---

## 3. BỘ STYLE BIỂU TƯỢNG TÔ MÀU CHUẨN TCVN 11565:2016 (THAI MAPPER)
Plugin đi kèm bộ Style chuyên nghiệp tích hợp trực tiếp, khắc phục triệt để các hạn chế của bộ Style cũ:
1. **File `thai_mapper_tcvn11565.xml` (trong thư mục `styles/`):**
   - Đầy đủ 405+ biểu tượng:
     + 255+ kiểu tô vùng (Fill): Toàn bộ 93 mã TCVN 11565:2016 (cả mã số 1..93 và mã chữ `TXG1`, `TXB1`, `RTG`, `RTM`, `RTP`, `DT1`, `DT2`,...) VÀ toàn bộ mã hiện đại TT 16/2025 (`HG`, `TN`, `TG`, `DTR`, `DTTS`, `DTK`, `NS`, `NSD`, `NSN`, `TTN`, `TGD`,...).
     + 97+ kiểu đường ranh giới (Line): Quốc gia, Tỉnh, Huyện, Xã, Khoảnh, Tiểu khu, 3 loại rừng CNL, Bo xã, Giao thông, Thủy văn, Bình độ,...
     + 108+ kiểu điểm (Marker): UBND xã, Lâm trường, Trạm y tế, Trường học, Bệnh viện, Điểm độ cao, Chòi canh lửa,...
   - Đã xử lý 100% lỗi ký tự điều khiển XML cũ, chuẩn định dạng XML UTF-8.
   - Gắn tag riêng: `Thai Mapper TCVN11565-2016` để dễ dàng tìm kiếm, lọc nhanh trong Symbol Selector.
2. **File `Style_RungHT_TCVN11565.qml`:** Style phân loại hoàn chỉnh cho lớp hiện trạng rừng với viền nét chấm 0.15mm và nhãn phân số.
3. **Tệp `ldlr_catalog.json`:** Từ điển 133 mã đất loại rừng đồng bộ màu sắc và hoa văn.

---

## 3. QUY CHUẨN KỸ THUẬT ĐƯỢC ÁP DỤNG 100%

### A. Nhận diện và xử lý lớp dữ liệu đầu vào:
- `_runght`: Lớp hiện trạng rừng (Polygon) — chứa các cột chuẩn `tk`, `khoanh`, `lo`, `ldlr`, `dtich`.
- `_bo`: Đường bo hành chính xã (viền hồng bán trong suốt `255,130,200,130`, rộng `2.5 mm`, nền trong suốt).
- `_rghcl`: Ranh giới hành chính xã (nét gạch-chấm `dash dot`, màu đen `0,0,0,255`, rộng `0.45 mm`).
- `_tkkl`: Ranh giới tiểu khu và khoảnh:
  - Tiểu khu: Nét đứt xanh dương `0,0,255,255`, rộng `0.35 mm`.
  - Khoảnh: Nét đứt đen `0,0,0,255`, rộng `0.25 mm`.
- `_cnl`: Ranh giới rừng sản xuất / 3 loại rừng (Xanh lá tươi `0,220,0,255`, rộng `0.35 mm`).
- `_gth`: Giao thông (Đỏ `255,0,0,255`, rộng `0.55 mm`).
- `_dh1`, `_dh2`: Đường bình độ (Cam đỏ `230,90,30,255`, rộng `0.15 mm`).
- `_tv1` (sông suối): Xanh lơ `0,200,255,255`, rộng `0.30 mm`; `_tv2` (ao hồ): Nền `100,235,255,255`, viền `0,180,230,255`.
- `_tenlo`, `_lntext`: Tự động ẩn trong Layer Tree để chống lỗi trùng chữ MapInfo.

### B. Bảng màu LDLR chuẩn và viền nét chấm (Lớp `_runght`):
Toàn bộ các lô sử dụng viền nét chấm (`outline_style = "dot"`), màu `60,60,60,255`, độ dày `0.15 mm`.
- `TXK`: RGB `(152, 251, 152)` — Rừng gỗ tự nhiên núi đất LRTX và nửa rụng lá nghèo kiệt
- `TXP`: RGB `(154, 255, 50)` — Rừng gỗ tự nhiên núi đất LRTX và nửa rụng lá chưa có trữ lượng
- `HG`: RGB `(255, 192, 255)` — Rừng hỗn giao gỗ và tre nứa núi đất
- `TN`: RGB `(204, 224, 255)` — Rừng tre, nứa núi đất
- `TG`: RGB `(255, 204, 153)` — Rừng gỗ trồng núi đất
- `DTR`: RGB `(255, 229, 204)` — Diện tích đã trồng nhưng chưa thành rừng
- `DTTS`: RGB `(255, 255, 255)` — Diện tích có cây tái sinh (kèm pattern cây bụi xanh)
- `DTK`: RGB `(255, 255, 204)` — Diện tích khác

### C. Gắn nhãn phân số chuẩn:
- Biểu thức tự động loại bỏ số 0 và giá trị rỗng:
  ```sql
  CASE
    WHEN "lo" IS NULL OR to_string("lo") IN ('0', '')
    THEN concat("ldlr", '\n────\n', format_number("dtich", 2))
    ELSE concat("lo", '-', "ldlr", '\n────\n', format_number("dtich", 2))
  END
  ```
- Font `Arial`, cỡ `5.5 pt`, `LineHeight = 0.75`, viền buffer trắng `0.35 mm`.

### D. Tự động tạo lớp nhãn Tiểu khu & Khoảnh:
Tự động gom hình học (`QgsGeometry.unaryUnion`) theo cột `tk` và `(tk, khoanh)` từ lớp `_runght`, tính tâm `pointOnSurface()` tạo 2 lớp điểm memory:
- `Nhan_TieuKhu`: Vòng tròn viền xanh dương (`7.5 mm`, nét `0.35 mm`), nhãn số tiểu khu xanh dương đậm `9 pt` ở giữa.
- `Nhan_Khoanh`: Vòng tròn viền đen (`4.5 mm`, nét `0.25 mm`), nhãn số khoảnh màu đen đậm `7 pt` ở giữa.

### E. Bố cục trang in (Print Layout):
- **Khổ giấy:** Tự động co theo nội dung (`resizeToContents`) với lề `20 mm` ở cả 4 phía, vừa khít bản đồ ở bất kỳ tỷ lệ nào.
- **Lưới tọa độ:** Xanh lơ `0,220,220,255`, nét `0.15 mm`, kích thước ô `1000m x 1000m`, kiểu khung `LineBorder` (không dùng Zebra), số tọa độ đặt ngoài khung, không số lẻ (`precision = 0`), cạnh đứng hiển thị dọc (`Vertical`).
- **Khung 5 dòng kẻ:** 5 hình chữ nhật đồng tâm bao quanh khung bản đồ với độ dày tăng dần từ trong ra ngoài (`0.35`, `0.50`, `0.85`, `1.30`, `2.00 mm`), mặc định **ĐÃ KHÓA (`setLocked(True)`)** để tránh bị lệch khi người dùng thao tác.
- **Tiêu đề:** Nằm phía trên khung bản đồ (cách mép trên >= 6-8 mm):
  - Dòng 1: `BẢN ĐỒ HIỆN TRẠNG RỪNG NĂM [NAM]` (Arial Bold)
  - Dòng 2: `XÃ [TEN XA] - TỈNH ĐẮK LẮK` (Times New Roman Bold)
- **Cụm tỷ lệ:** Đặt chính giữa bên dưới khung 5 dòng kẻ:
  - `TỶ LỆ 1 : [TY LE]` (Times New Roman Bold)
  - `1 cm trên bản đồ bằng [TY LE / 100] m ngoài thực địa`
  - Thước tỷ lệ dạng `Line Ticks Up`
- **Bảng CHÚ DẪN:** Thiết kế bằng **1 đối tượng `QgsLayoutItemLabel` duy nhất ở chế độ HTML (`ModeHtml`)**, bảng các mục hiển thị chuẩn chỉn, chuyên nghiệp, người dùng có thể chỉnh sửa trực tiếp nội dung hoặc màu sắc ngay trên QGIS mà không phụ thuộc file SVG bên ngoài.

---

## 4. TUÂN THỦ NGHIÊM NGẶT 5 LỖI PYQGIS 3.30+ BẮT BUỘC TRÁNH

1. **Tránh lỗi `QgsEmbeddedSymbolRenderer` (từ MapInfo):** Luôn gán mới renderer bằng `layer.setRenderer(QgsSingleSymbolRenderer(sym))` hoặc `QgsCategorizedSymbolRenderer(...)`, không bao giờ gọi trực tiếp `layer.renderer().setSymbol(...)`.
2. **Tránh lỗi Enum QGIS 3.30+:** Sử dụng `Qgis.LabelPlacement.OverPoint` thay vì `QgsPalLayerSettings.OverPoint`.
3. **Tránh lỗi `setFrameStrokeWidth`:** Tham số luôn là `QgsLayoutMeasurement(width, QgsUnitTypes.LayoutMillimeters)`, không truyền `QgsLayoutSize`.
4. **Tránh lỗi duyệt `layout.items()`:** Luôn kiểm tra `hasattr(it, "id")` trước khi truy cập `it.id()` để không bị văng lỗi khi gặp `QGraphicsRectItem` (nền trang).
5. **Hỗ trợ cả 2 loại Renderer cho `_tkkl`:** Xử lý đầy đủ cho cả `QgsCategorizedSymbolRenderer` lẫn `QgsRuleBasedRenderer` và hỗ trợ fallback rule-based tự động.
