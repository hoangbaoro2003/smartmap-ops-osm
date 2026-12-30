# SmartMap Ops – Hướng dẫn từng bước

Tài liệu này giúp bạn: cài phần mềm, chạy dự án, biết mở file nào, và hiểu mỗi thư mục/file dùng để làm gì. Hai sơ đồ đi kèm: `docs/flow.png` (luồng chạy) và `docs/steps.png` (các bước bạn làm).

## 1. Dự án làm gì (đọc 1 phút)

1. **Nạp** dữ liệu OpenStreetMap khu Phú Mỹ Hưng (742 địa điểm, 4.980 đoạn đường).
2. **Kiểm tra** bằng 8 luật (M1–M8) → ra **686 ca nghi ngờ** (chưa phải lỗi thật).
3. **Mô phỏng** điểm đón khách: so pin đặt ở tâm tòa nhà với điểm trên đường gần nhất, đo bằng quãng đường xe máy.
4. **Vận hành**: bạn kiểm tay các ca mẫu, hệ thống tính độ chính xác, tạo vé xử lý, dựng dashboard và báo cáo.

Chạy tất cả chỉ bằng một lệnh: `python run_pipeline.py`.

## 2. Có phải tải phần mềm không?

| Phần mềm | Bắt buộc? | Dùng để làm gì | Tải ở đâu |
|---|---|---|---|
| Python 3.11–3.13 | **Bắt buộc** | Chạy toàn bộ code | python.org/downloads (tick "Add python.exe to PATH") |
| VS Code | Nên có | Đọc code, mở CSV/Notebook | code.visualstudio.com |
| Trình duyệt Chrome/Edge | **Bắt buộc** | Xem dashboard | Có sẵn |
| QGIS LTR | Nên có | Mở file bản đồ `.qgz` | qgis.org/download (Standalone Installer) |
| Power BI Desktop | Bước 9 | Dựng dashboard `.pbix` | Microsoft Store |
| Docker Desktop | Tùy chọn | Chạy PostGIS cho phần SQL | docker.com/products/docker-desktop |
| DBeaver | Tùy chọn | Chạy file SQL bằng giao diện | dbeaver.io |
| Git | Khi đưa lên GitHub | Quản lý phiên bản | git-scm.com |

Lưu ý: nếu máy bạn dùng Python 3.14 mà `pip install` báo lỗi, cài thêm Python 3.12 và tạo môi trường bằng `py -3.12 -m venv .venv`.

## 3. Chạy từ đầu (copy từng dòng vào PowerShell)

Mở PowerShell **trong thư mục `smartmap-ops`** (trong File Explorer: bấm vào thanh địa chỉ, gõ `powershell`, Enter).

| Bước | Lệnh | Kết quả đúng |
|---|---|---|
| 1. Tạo môi trường | `python -m venv .venv` | Có thư mục `.venv` |
| 2. Kích hoạt | `.\.venv\Scripts\Activate.ps1` | Đầu dòng có chữ `(.venv)` |
| 3. Cài thư viện | `pip install -r requirements.txt` | Không báo đỏ |
| 4. Chạy kiểm thử | `python -m pytest -q` | `12 passed` |
| 5. Chạy chương trình | `python run_pipeline.py` | 742 POIs, 61 venues, 686 candidates (mất 1–2 phút) |
| 6. Bật máy chủ cho dashboard | `python -m http.server 8000 --directory dashboard` | Để cửa sổ này mở |
| 7. Xem dashboard | Mở trình duyệt: `http://localhost:8000/ops_dashboard.html` | Có thẻ KPI + bản đồ |

Nếu bước 2 báo bị chặn: chạy `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` rồi làm lại.
Không bấm đúp file `ops_dashboard.html`: bản đồ nền sẽ bị chặn (lỗi "Access blocked" bạn từng thấy). Tắt máy chủ bằng Ctrl+C.

**Từ lần sau:** chỉ cần bước 2, 5, 6, 7.

## 4. Muốn làm việc gì thì mở file nào

| Bạn muốn | Mở file | Bằng gì |
|---|---|---|
| Xem tổng quan kết quả | `reports/findings.md` | VS Code |
| Xem dashboard | `dashboard/ops_dashboard.html` (qua localhost) | Trình duyệt |
| Xem bản đồ, bấm vào từng ca | `qgis/smartmap_ops.qgz` | QGIS (Project → Open) |
| Đọc danh sách 686 ca | `data/processed/issues.csv` | VS Code hoặc Excel |
| Đọc code để hiểu | Thứ tự: `config/area.yaml` → `scripts/common.py` → `quality_checks.py` → `pickup_validation.py` → `review_metrics.py` → `build_report.py` → `run_pipeline.py` | VS Code |
| Kiểm tay các ca | `operations/reviews.csv` (đọc `operations/sop.md` trước) | VS Code/Excel (lưu CSV UTF-8) |
| Ghi lối vào bạn tự khảo sát | `data/survey/entrances_field.csv` | VS Code/Excel |
| Đổi ngưỡng (ví dụ 50 m → 30 m) | `config/area.yaml` rồi chạy lại bước 5 | VS Code |
| Lấy dữ liệu mới (cần mạng) | `python -m scripts.data_collection` | PowerShell |

Trong QGIS: chấm đỏ = điểm đón A (pin ở tâm), xanh lá = điểm D (đường gần nhất), cam/đỏ/xám = ca nghi ngờ mức P2/P1/P3. Dùng công cụ **Identify** để đọc cột `evidence`.

## 5. Tình trạng kiểm tra code (đã làm thật)

| Kiểm tra | Kết quả |
|---|---|
| Biên dịch toàn bộ `.py` | Không lỗi cú pháp |
| Phân tích tĩnh (ruff: lỗi import, biến thừa, lỗi logic phổ biến) | Tìm 4 cảnh báo nhỏ, đã sửa; hiện sạch |
| 12 bài kiểm thử tự động | 12 passed |
| Chạy toàn bộ chương trình trên dữ liệu thật | Thành công: 742 POI, 686 ca, 122 dòng mô phỏng |
| Chạy lại 3 notebook | Không lỗi |
| Chạy 4 truy vấn SQL trên PostgreSQL 16 + PostGIS | Chạy được |
| Dựng file QGIS và vẽ ra ảnh | Thành công, đường dẫn tương đối |
| Dashboard trong trình duyệt | Chạy, nhưng chỉ thử với bản đồ nền giả lập |

**Chưa kiểm tra được:** máy Windows của bạn, Python 3.14, tải dữ liệu thật từ Overpass, file Power BI, Docker thật. Nếu gặp lỗi, copy nguyên văn thông báo lỗi gửi lại.

## 6. Các thư mục trong dự án

| Thư mục | Vai trò | Loại |
|---|---|---|
| (gốc) | Điểm vào: README, `run_pipeline.py`, danh sách thư viện | Code |
| `config/` | Cài đặt vùng nghiên cứu và các ngưỡng | Bạn có thể chỉnh |
| `data/` | Dữ liệu vào, dữ liệu khảo sát, kết quả trung gian | Hỗn hợp |
| `scripts/` | Toàn bộ code chính | Code |
| `operations/` | Quy trình, hàng đợi kiểm tay, vé xử lý | **Việc của bạn** |
| `dashboard/` | Dashboard HTML và bảng cho Power BI | Máy sinh |
| `qgis/` | Project bản đồ QGIS | Máy sinh |
| `database/` | Phần SQL (PostGIS), tùy chọn | Code |
| `notebooks/` | Sổ tay phân tích, tùy chọn | Code |
| `tests/` | Kiểm thử tự động | Code |
| `reports/` | Báo cáo, từ điển dữ liệu, ảnh | Hỗn hợp |
| `docs/` | Tài liệu hướng dẫn và sơ đồ | Tài liệu |

Ba loại file cần phân biệt: **Code** (đọc, sửa khi đã hiểu) · **Máy sinh** (chạy lại là bị ghi đè, đừng sửa tay) · **Việc của bạn** (bạn tự điền, chương trình không xóa).

## 7. Chi tiết từng file

### Thư mục gốc

| File | Công dụng |
|---|---|
| `README.md` | Trang giới thiệu cho nhà tuyển dụng (tiếng Anh) |
| `run_pipeline.py` | **Nút chạy chính**: nạp dữ liệu → kiểm tra → mô phỏng → đồng bộ kiểm tay → báo cáo |
| `requirements.txt` | Danh sách thư viện cần cài |
| `pytest.ini` | Cấu hình cho `pytest` |
| `docker-compose.yml` | Bật PostGIS bằng Docker (chỉ cho phần SQL) |
| `.gitignore` | File không đưa lên GitHub |

### `config/`

| File | Công dụng |
|---|---|
| `area.yaml` | Bộ điều khiển: vùng (bbox), thư mục dữ liệu `data_dir`, ngưỡng 30/15/50/20 m, số hướng xuất phát, cỡ mẫu kiểm tay. Đổi số → chạy lại → kết quả đổi |

### `data/`

| File / thư mục | Công dụng | Loại |
|---|---|---|
| `raw/pois.geojson` | 742 địa điểm (snapshot 08/12/2026) | Dữ liệu vào |
| `raw/roads.geojson` | 4.980 đoạn đường (snapshot 05/12/2026) | Dữ liệu vào |
| `raw/entrances.geojson`, `restrictions.json` | Lối vào, cấm rẽ – hiện **rỗng** | Dữ liệu vào |
| `raw/SOURCE.md` | Nguồn, ngày tải, bản quyền ODbL | Ghi chú |
| `survey/entrances_field.csv` | Lối vào **bạn** đi đo (cần cột ngày khảo sát) | Việc của bạn |
| `snapshots/` | Dữ liệu mới tải về; chỉ có sau khi chạy `data_collection` | Máy sinh |
| `processed/issues.csv`, `issues.geojson` | 686 ca nghi ngờ: luật, mức độ, bằng chứng | Máy sinh |
| `processed/pickup_analysis.csv` | Số liệu kịch bản A/B/C/D từng địa điểm | Máy sinh |
| `processed/pickup_scenarios.geojson` | Điểm đón + đường mô phỏng để vẽ bản đồ | Máy sinh |
| `processed/precision_by_rule.csv` | Độ chính xác từng luật (có số sau khi bạn kiểm tay) | Máy sinh |
| `processed/rule_coverage.csv` | Luật nào **chưa đánh giá được** vì thiếu dữ liệu | Máy sinh |

### `scripts/`

| File | Công dụng |
|---|---|
| `common.py` | Nền móng: nạp dữ liệu, đổi tọa độ sang mét, xác định đường xe máy đi được, dựng đồ thị đường (xét đường một chiều), tìm đường ngắn nhất |
| `quality_checks.py` | 8 luật: M1 thiếu tên/sai loại · M2 trùng lặp · M3 địa điểm xa đường · M4 thiếu lối vào · M5 đầu đường chưa nối · M6 quyền đi/cấm rẽ · M7 tâm địa điểm xa đường · M8 lâu không sửa |
| `pickup_validation.py` | Với 61 địa điểm lớn: tạo điểm đón A/B/C/D, mô phỏng đi từ 8 hướng, tính tỷ lệ đi vòng |
| `review_metrics.py` | Tạo hàng đợi 72 ca mẫu, tính độ chính xác (có khoảng tin cậy 95%), tạo vé MAP-xxx; **giữ nguyên** phần bạn đã điền |
| `build_report.py` | Sinh dashboard HTML, CSV cho Power BI, 2 biểu đồ, `findings.md` |
| `data_collection.py` | Tải snapshot OSM mới (cần mạng), tách thành các file đầu vào; không ghi đè `data/raw` |
| `load_postgis.py` | Nạp dữ liệu vào PostGIS (chỉ phần SQL) |
| `__init__.py` | File rỗng để Python coi `scripts` là một gói |

Chạy file trong `scripts/` phải dạng module: `python -m scripts.data_collection` (đúng) – `python scripts/data_collection.py` (sai, báo lỗi import).

### `operations/`

| File | Công dụng | Loại |
|---|---|---|
| `sop.md` | Quy trình kiểm tay → ưu tiên → vé → đóng | Tài liệu |
| `reviews.csv` | 72 ca chờ bạn điền: `verification_status` (`confirmed` / `false_positive` / `needs_investigation`), người kiểm, ngày, ghi chú | **Việc của bạn** |
| `issue_tracker.csv` | Vé xử lý, tự sinh từ các ca bạn xác nhận; bạn sửa `owner`, `workflow_status`, `closed_at` | **Việc của bạn** |
| `engineering_requirements.md` | 3 yêu cầu mẫu gửi kỹ sư | Tài liệu mẫu |
| `product_proposal.md` | Đề xuất sản phẩm "chọn lối vào" + cách đo bằng A/B (mới là giả thuyết) | Tài liệu mẫu |
| `issue_report.md` | Mẫu báo cáo một ca (chưa xác minh) | Tài liệu mẫu |

### `dashboard/`

| File | Công dụng |
|---|---|
| `ops_dashboard.html` | Dashboard: thẻ KPI, bản đồ, bảng địa điểm. Mở qua localhost |
| `data/kpi.csv`, `fact_issues.csv`, `fact_pickup.csv`, `fact_precision.csv` | Bảng nạp vào Power BI (thêm `fact_tickets.csv` khi đã có vé) |
| `README.md` | Cách dựng Power BI và công thức DAX. **Không có sẵn file `.pbix`** – bạn tự dựng |

### `qgis/`

| File | Công dụng |
|---|---|
| `smartmap_ops.qgz` | Project QGIS đã xếp sẵn các lớp (đường, địa điểm, điểm đón, ca nghi ngờ) |
| `build_project.py` | Dựng lại file `.qgz`. Chạy **trong QGIS** (Plugins → Python Console), không chạy bằng Python thường |

### `database/` (tùy chọn)

| File | Công dụng |
|---|---|
| `schema.sql` | Tạo 3 bảng + chỉ mục không gian. Tự chạy bởi `load_postgis.py`, bạn **không cần chạy tay** |
| `queries.sql` | 4 truy vấn: đường gần nhất mỗi POI · ca theo luật · ô lưới 500 m nhiều ca · tỷ lệ có tên |

### `notebooks/` (tùy chọn)

| File | Công dụng | Điều kiện |
|---|---|---|
| `01_data_exploration.ipynb` | Dữ liệu có gì, thiếu gì | Chạy được ngay |
| `02_spatial_analysis.ipynb` | Thống kê ca nghi ngờ | Phải chạy pipeline trước |
| `03_pickup_analysis.ipynb` | Phân tích mô phỏng điểm đón | Phải chạy pipeline trước |

### `tests/`, `reports/`, `docs/`

| File | Công dụng |
|---|---|
| `tests/test_pipeline.py` | 12 bài kiểm thử trên "thành phố mini" tự dựng: đường một chiều, luật, ID ổn định, không làm mất phần bạn điền |
| `reports/findings.md` | Báo cáo tổng hợp, **tự sinh mỗi lần chạy** |
| `reports/data_dictionary.md` | Giải thích từng cột và từng luật, kèm điểm mù |
| `reports/screenshots/` | Ảnh QGIS + 2 biểu đồ |
| `docs/HUONG_DAN.md` | File này |
| `docs/flow.png`, `docs/steps.png` | Hai sơ đồ |
| `docs/WALKTHROUGH_vi.md` | Bản hướng dẫn ngắn cũ: thứ tự đọc code, câu hỏi phỏng vấn |

## 8. SQL và Notebook: có cần chạy không?

**SQL – không bắt buộc.** Chương trình chính và dashboard không dùng SQL. Chỉ làm nếu muốn học/khoe truy vấn không gian:

1. Cài và mở Docker Desktop.
2. `docker compose up -d`
3. `python -m scripts.load_postgis`
4. Chạy `database/queries.sql`: mở DBeaver, kết nối (host `localhost`, cổng `5432`, CSDL `smartmap`, user `smartmap`, mật khẩu `smartmap`), mở file, chạy từng câu. Hoặc: `Get-Content database\queries.sql | docker compose exec -T db psql -U smartmap -d smartmap`
5. Xong: `docker compose down`

**Notebook – không bắt buộc.** Mở bằng VS Code (cài extension Python và Jupyter), chọn kernel `.venv`, bấm Run All. Chạy `run_pipeline.py` trước.
