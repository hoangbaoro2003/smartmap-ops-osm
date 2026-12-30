# Hướng dẫn chạy và đọc project


## 1. Cài đặt (một lần)
1. Python 3.11+ (python.org). Khi cài, tick "Add python.exe to PATH".
2. QGIS LTR (qgis.org/download, bản "QGIS Standalone Installer"). Dùng để mở `qgis/smartmap_ops.qgz`.
3. Tùy chọn: Docker Desktop (cho PostGIS), Power BI Desktop, VS Code.

## 2. Chạy từ đầu (PowerShell, đứng trong thư mục smartmap-ops)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest -q                  # kỳ vọng: 12 passed
python run_pipeline.py               # 1-2 phút
python -m http.server 8000 --directory dashboard
```
Rồi mở trình duyệt: **http://localhost:8000/ops_dashboard.html** (đừng double-click file html: bản đồ nền
của OSM chặn trang mở từ ổ đĩa, đó chính là lỗi "Access blocked/403" bạn thấy; bản mới đã tự chuyển sang
nền CARTO, nhưng mở qua localhost vẫn chắc ăn nhất). Dừng server bằng Ctrl+C.

Nếu `Activate.ps1` bị chặn: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## 3. Mở bản đồ trong QGIS
1. Chạy `python run_pipeline.py` trước (để có `data/processed/`).
2. Mở QGIS → Project → Open → `qgis/smartmap_ops.qgz` (đuôi **.qgz**, không phải .wgz).
3. Nếu layer có dấu "?" đỏ: bạn đã di chuyển file. Giữ nguyên cấu trúc thư mục, hoặc chạy lại
   `qgis/build_project.py` trong QGIS (Plugins → Python Console → Show Editor → mở file → Run).
4. Cách xem: Roads (xám), POI areas (xanh nhạt), Pickup points A đỏ / D xanh lá, Candidate issues
   P1 đỏ / P2 cam / P3 xám. Dùng Identify Tool bấm vào điểm để đọc `evidence`.
5. Nền bản đồ OSM cần internet.

## 4. Đọc theo thứ tự này 
| Bước | File | Trả lời câu hỏi |
|---|---|---|
| 1 | `README.md`, `config/area.yaml` | Project làm gì, ngưỡng nào đang dùng |
| 2 | `data/raw/SOURCE.md` | Dữ liệu từ đâu, ngày nào, giới hạn gì |
| 3 | `scripts/common.py` | Nạp dữ liệu, đổi sang mét, dựng đồ thị đường cho xe máy |
| 4 | `scripts/quality_checks.py` | 8 rule M1-M8; mỗi rule bắt gì và bỏ sót gì |
| 5 | `scripts/pickup_validation.py` | Kịch bản A/B/C/D và cách tính tỷ lệ đi vòng |
| 6 | `scripts/review_metrics.py` | Hàng đợi review, precision, vé xử lý |
| 7 | `scripts/build_report.py` | Sinh dashboard, CSV cho Power BI, findings.md |
| 8 | `run_pipeline.py` | Nối tất cả lại |
| 9 | `tests/test_pipeline.py` | Cách kiểm chứng; thành phố mini tự dựng |
| 10 | `operations/*.md`, `reports/data_dictionary.md` | Phần quy trình và vận hành |

Thư mục còn lại: `scripts/data_collection.py` (tải snapshot mới), `database/` + `docker-compose.yml` +
`scripts/load_postgis.py` (SQL không gian), `notebooks/` (khám phá dữ liệu), `qgis/` (project bản đồ),
`dashboard/` (HTML + bảng cho Power BI), `data/survey/` (nơi bạn ghi entrance tự khảo sát).

**File do máy sinh, đừng sửa tay:** `data/processed/*`, `dashboard/data/*`, `dashboard/ops_dashboard.html`,
`reports/findings.md`. **File của bạn:** `operations/reviews.csv`, `operations/issue_tracker.csv`,
`data/survey/entrances_field.csv`.

## 5. Tự kiểm tra mức hiểu 
1. Đổi `far_from_road_m` từ 50 sang 30 trong `config/area.yaml`, chạy lại. Rule nào đổi, vì sao?
2. Mở `tests/test_pipeline.py`, phá thử: trong `common.py` đổi `if oneway not in (...)` thành `if True:`. Test nào đỏ?
   Khôi phục lại.
3. Lấy 1 issue `M5 road_near_miss` trong `data/processed/issues.csv`, tìm ở QGIS, giải thích bằng lời.
4. Giải thích vì sao tỷ lệ A/D trung vị chỉ 1,012 mà vẫn **không** kết luận "pin ở tâm không sao".
5. Phân biệt: candidate / confirmed / false positive; severity / confidence; mô phỏng / tác động thật.
6. Vì sao issue_id dùng hash, không đánh số 1,2,3?

## 6. Câu hỏi phỏng vấn nên chuẩn bị
- "Bạn kiểm chứng rule thế nào?" → lấy mẫu 10 ca mỗi loại, kiểm tay, báo precision kèm khoảng tin cậy (chỉ nói khi đã làm).
- "Hạn chế lớn nhất?" → chưa có entrance, mô phỏng chỉ đo khoảng cách, chưa có dữ liệu chuyến thật.
- "Phần nào là của bạn?" → review thủ công, khảo sát thực địa, quyết định ngưỡng và phạm vi (sau khi đã làm).
- "Bạn dùng AI thế nào?" → trả lời thẳng: AI viết khung code, bạn kiểm thử, đọc hiểu, sửa và xác minh dữ liệu.

## 7. Việc tiếp theo
1. `python -m scripts.data_collection` (cần internet) → đổi `data_dir` trong `config/area.yaml` → chạy lại pipeline.
2. Đi khảo sát 5-10 địa điểm, ghi vào `data/survey/entrances_field.csv`.
3. Review 72 ca trong `operations/reviews.csv` theo `operations/sop.md`.
4. Dựng Power BI theo `dashboard/README.md`.
Chỉ điền số vào README sau khi các bước trên thật sự xong.
