# ☕ Quản lý Nhân sự Part-time — Chuỗi Quán Cà phê / Trà sữa

[![Odoo](https://img.shields.io/badge/Odoo-17.0_Community-714B67?logo=odoo&logoColor=white)](https://www.odoo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-336791?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![License](https://img.shields.io/badge/License-LGPL--3-blue.svg)](https://www.gnu.org/licenses/lgpl-3.0)

Ứng dụng web quản lý nhân sự bán thời gian (**part-time**) xây dựng trên nền tảng **Odoo 17 Community**, giải quyết bài toán đăng ký lịch rảnh theo tuần, xếp ca tránh trùng lặp và tính lương theo giờ/hệ số ca cho chuỗi quán Cà phê / Trà sữa *(Bài tập lớn môn Mã nguồn mở — Nhóm 4 thành viên)*.

**Mục lục:** [Tổng quan](#1-tổng-quan-và-công-nghệ) · [Kiến trúc](#2-kiến-trúc-hệ-thống) · [Phân công](#3-phân-công-và-đặc-tả-module) · [Cài đặt nhanh](#4-cài-đặt-và-khởi-chạy) · [Git Workflow](#5-quy-trình-làm-việc-git) · [Quy tắc Odoo](#6-quy-tắc-kỹ-thuật-odoo) · [Lộ trình](#7-lộ-trình-14-ngày)

---

## 1. Tổng quan và Công nghệ

### Bài toán giải quyết
- **Lịch học biến động:** Nhân viên chủ yếu là sinh viên, lịch rảnh thay đổi liên tục theo từng tuần.
- **Rủi ro xếp ca thủ công:** Quản lý qua bảng tính hoặc tin nhắn dễ dẫn đến xếp trùng ca trong ngày, sai hệ số ca tối/cuối tuần và nhầm lẫn bảng lương.
- **Giải pháp Odoo:** Kế thừa trực tiếp `hr.employee` (`_inherit`, `<xpath>`), xây dựng model nghiệp vụ Python (`@api.constrains`, `@api.depends`), giao diện XML (Tree, Form, Calendar View) và phân quyền `ir.model.access.csv`.

### Bộ công cụ chuẩn (Toolstack)

| Hạng mục | Công cụ | Ghi chú |
| :--- | :--- | :--- |
| **Runtime** | Docker & Docker Compose | `odoo:17.0` + `postgres:15`, đồng nhất trên Windows / macOS / Linux |
| **Dev Mode** | Cờ `--dev=reload,xml` | Tự động nạp lại code Python & XML khi lưu file |
| **Quản lý mã nguồn** | Git & GitHub | Mỗi thành viên 1 nhánh riêng + 1 thư mục module riêng |
| **IDE & Extension** | Visual Studio Code | **Python** (Microsoft), **XML** (Red Hat), **Odoo Snippets** |
| **Tiến độ & Báo cáo** | GitHub + Google Docs | Theo dõi ghép module, lưu ảnh giao diện & tài liệu báo cáo |

---

## 2. Kiến trúc Hệ thống

Hệ thống áp dụng kiến trúc **`1 Module Gốc + 4 Module Con Độc Lập`**:
- **Không xung đột Git (Zero Merge Conflict):** Mỗi thành viên chỉ thao tác trong thư mục module của mình.
- **Cách ly lỗi tuyệt đối:** Lỗi cú pháp ở một module đang code không làm hỏng việc cài đặt/demo 3 module còn lại.
- **Giao diện thống nhất:** Cả 4 chức năng hiển thị chung dưới menu **"Nhân sự Cà phê"** (`cafe_hr_base.menu_cafe_hr_root`).

```mermaid
flowchart TB
    core["Odoo Core (base, hr)"] --> base["cafe_hr_base - Menu gốc: Nhân sự Cà phê"]
    base --> tv1["cafe_hr_branch (TV1) - Chi nhánh & Hồ sơ NV"]
    base --> tv2["cafe_hr_availability (TV2) - Đăng ký & Duyệt Lịch rảnh"]
    base --> tv3["cafe_hr_shift (TV3) - Xếp Ca & Chặn trùng ca"]
    base --> tv4["cafe_hr_payslip (TV4) - Chấm công & Phiếu lương"]
    tv1 -.-> bridge["cafe_hr_bridge (Mở rộng) - Cầu nối dữ liệu tự động"]
    tv3 -.-> bridge
    tv4 -.-> bridge
```

### Cấu trúc thư mục

```text
du_an_Cafe/
├── docker-compose.yml               # Cấu hình Odoo 17 + PostgreSQL 15
├── .gitignore                       # Bỏ qua __pycache__, .vscode, .env & file rác OS
├── README.md                        # Tài liệu hướng dẫn dự án
└── custom_addons/                   # Thư mục addons mount vào /mnt/extra-addons
    ├── cafe_hr_base/                # Module gốc (Menu điều hướng dùng chung)
    │   ├── __init__.py
    │   ├── __manifest__.py
    │   └── views/root_menu.xml
    ├── cafe_hr_branch/              # Thành viên 1
    ├── cafe_hr_availability/        # Thành viên 2
    ├── cafe_hr_shift/               # Thành viên 3
    ├── cafe_hr_payslip/             # Thành viên 4
    └── cafe_hr_bridge/              # (Tùy chọn) Module cầu nối cuối kỳ
```

---

## 3. Phân công và Đặc tả Module

Cả 4 module con đều khai báo `'depends': ['cafe_hr_base']`, liên kết tới `hr.employee` và gắn menu con với `parent="cafe_hr_base.menu_cafe_hr_root"`.

| Thành viên | Module | Model chính | Trọng tâm nghiệp vụ & Kỹ thuật Odoo |
| :--- | :--- | :--- | :--- |
| **TV 1** | `cafe_hr_branch` | `hr.cafe.branch`<br>`_inherit = 'hr.employee'` | Quản lý chi nhánh (Tên quán, Địa chỉ, Quản lý); mở rộng hồ sơ NV (Chi nhánh `Many2one`, Vị trí `Selection`: Pha chế/Thu ngân/Phục vụ, Lương giờ `Float`) bằng `<xpath>`. |
| **TV 2** | `cafe_hr_availability` | `hr.parttime.availability` | Đăng ký lịch rảnh theo tuần (Nhân viên, Ngày, Khung giờ Sáng/Chiều/Tối, Ghi chú); quy trình duyệt (`Nháp → Chờ duyệt → Đã duyệt`) qua nút `<button>` trên Form header. |
| **TV 3** | `cafe_hr_shift` | `hr.parttime.shift` | Phân ca làm việc (Nhân sự, Ngày làm, Ca, Giờ vào/ra, Trạng thái); chặn trùng ca cùng ngày bằng `@api.constrains` + `ValidationError`; hiển thị lịch bằng **Calendar View**. |
| **TV 4** | `cafe_hr_payslip` | `hr.parttime.payslip` | Tính phiếu lương ca bằng `@api.depends`: `Tổng thực lĩnh = (Số giờ × Đơn giá × Hệ số ca) + Thưởng - Phạt`; Tree View có dòng tổng hợp `sum` và Form View chi tiết. |

<details>
<summary>📂 Cấu trúc file chuẩn của mỗi module con & Hướng mở rộng <code>cafe_hr_bridge</code></summary>

Cấu trúc chuẩn của mỗi module con:
```text
cafe_hr_<tên_module>/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── __init__.py
│   └── <model>.py
├── views/
│   └── <model>_views.xml
└── security/
    └── ir.model.access.csv
```

**Hướng mở rộng nâng cao (`cafe_hr_bridge`):**  
Nếu hoàn thành sớm tiến độ, nhóm có thể tạo module cầu nối `cafe_hr_bridge` (`'depends': ['cafe_hr_branch', 'cafe_hr_shift', 'cafe_hr_payslip']`) để kế thừa (`_inherit`) model phiếu lương: tự động lấy **mức lương theo giờ** từ hồ sơ nhân viên (TV1) và tổng hợp **tổng giờ các ca đã hoàn thành** (TV3) vào phiếu lương (TV4).

</details>

---

## 4. Cài đặt và Khởi chạy

### Yêu cầu
- [Git](https://git-scm.com/)
- [Docker](https://www.docker.com/) & Docker Compose (Docker Desktop trên Windows/macOS hoặc Docker Engine + Compose trên Linux)

### Các bước thực hiện

```bash
# 1. Clone repo và vào thư mục dự án
git clone https://github.com/anh2101slvp/du_an_Cafe.git
cd du_an_Cafe

# 2. Khởi chạy Odoo 17 & PostgreSQL 15
docker compose up -d
```

3. Truy cập **`http://localhost:8069`** trên trình duyệt và tạo database mới (ví dụ: `odoo_btl`).
4. Đăng nhập, bật **Developer Mode** (Settings → Activate the developer mode).
5. Vào **Apps** → chọn **Update Apps List**.
6. Cài đặt **`cafe_hr_base`** trước, sau đó cài các module con (`cafe_hr_branch`, `cafe_hr_availability`, `cafe_hr_shift`, `cafe_hr_payslip`).

> [!NOTE]
> Thông số mặc định trong `docker-compose.yml`: cổng Web `8069`, PostgreSQL host `db`, tài khoản DB `odoo` / mật khẩu `odoo`. Dữ liệu database và filestore được lưu trong các Docker named volumes (`odoo-db-data`, `odoo-web-data`).

### Lệnh Docker hữu ích

| Tác vụ | Lệnh |
| :--- | :--- |
| Kiểm tra trạng thái container | `docker compose ps` |
| Xem log trực tiếp của Odoo | `docker compose logs -f web` |
| Khởi động lại Odoo server | `docker compose restart web` |
| Tắt hệ thống (giữ nguyên dữ liệu) | `docker compose down` |

---

## 5. Quy trình làm việc Git

Mỗi thành viên phát triển trên **nhánh riêng** và chỉ chỉnh sửa bên trong **module được phân công**:

| Thành viên | Nhánh gợi ý | Thư mục sở hữu |
| :--- | :--- | :--- |
| Thành viên 1 | `feat/tv1-branch` | `custom_addons/cafe_hr_branch/` |
| Thành viên 2 | `feat/tv2-availability` | `custom_addons/cafe_hr_availability/` |
| Thành viên 3 | `feat/tv3-shift` | `custom_addons/cafe_hr_shift/` |
| Thành viên 4 | `feat/tv4-payslip` | `custom_addons/cafe_hr_payslip/` |

```bash
# Tạo nhánh làm việc từ main
git checkout main
git pull origin main
git checkout -b feat/tv1-branch

# Chỉ stage thư mục module của mình trước khi commit
git add custom_addons/cafe_hr_branch/
git commit -m "feat(cafe_hr_branch): ..."
git push -u origin feat/tv1-branch
```

---

## 6. Quy tắc Kỹ thuật Odoo

> [!IMPORTANT]
> **1. Khai báo phân quyền ngay khi tạo Model:** Mọi model mới bắt buộc phải có dòng quyền trong `security/ir.model.access.csv` và được khai báo trong `'data'` của `__manifest__.py`, nếu không Odoo sẽ tự ẩn toàn bộ menu & view của model đó.

- **2. Phân biệt `F5` và `Upgrade`:**
  - Sửa **logic hàm Python** hoặc **giao diện XML**: chỉ cần tải lại trình duyệt (`F5`) nhờ cờ `--dev=reload,xml`.
  - **Thêm/sửa `Field`**, sửa **`ir.model.access.csv`** hoặc **`__manifest__.py`**: vào **Apps** → tìm module → bấm **Upgrade**.
- **3. Hiển thị menu gốc:** Odoo mặc định ẩn menu gốc chưa có menu con gắn `action`. Menu **"Nhân sự Cà phê"** của `cafe_hr_base` sẽ tự hiện ngay khi cài thêm ít nhất một module con.

---

## 7. Lộ trình 14 Ngày

| Giai đoạn | Thời gian | Mục tiêu & Đầu ra chính |
| :--- | :--- | :--- |
| **1. Dựng khung & GitHub** | Ngày 1 | Khởi tạo repo (`docker-compose.yml`, `.gitignore`, `cafe_hr_base`); cả 4 máy chạy được Odoo 17 trên Docker và cài thành công module nền. |
| **2. Code độc lập** | Ngày 2 – 6 | Phát triển song song 4 module trên nhánh riêng; mỗi module chạy ổn định, không lỗi cú pháp trên máy từng thành viên. |
| **3. Ghép code & Kiểm thử** | Ngày 7 – 9 | Merge 4 nhánh vào `main`; **Update Apps List**, cài đồng thời cả 4 module và kiểm thử chéo luồng nghiệp vụ, phân quyền, chặn trùng ca. |
| **4. Báo cáo & Tập demo** | Ngày 10 – 14 | Nhập dữ liệu mẫu chuỗi quán cà phê; chụp ảnh giao diện, hoàn thiện báo cáo, slide và tập kịch bản demo 10 phút. |
