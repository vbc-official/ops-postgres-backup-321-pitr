# Thiết lập sao lưu PostgreSQL theo quy tắc 3-2-1 và diễn tập khôi phục PITR

> **Nhóm chuyên môn:** Hạ tầng Cloud, VPS, DevOps & SecOps | **Kho độc lập:** `vbc-official/ops-postgres-backup-321-pitr` | **Giấy phép:** MIT

Xây dựng chiến lược sao lưu PostgreSQL chuẩn 3-2-1 (3 bản sao, 2 loại phương tiện lưu trữ, 1 bản ngoài site trên S3/R2) kết hợp mã hóa bản sao lưu, lưu trữ WAL cho Point-in-Time Recovery (PITR) và diễn tập khôi phục định kỳ.

---

## 1. Chức năng cốt lõi của Skill

Skill này giúp AI Agent và người dùng thực hiện trọn vẹn nghiệp vụ **Thiết lập sao lưu PostgreSQL theo quy tắc 3-2-1 và diễn tập khôi phục PITR** theo quy trình chuẩn hóa:
1. **Kiểm tra & thu thập đủ đầu vào bắt buộc:** Tự động rà soát 4 trường dữ liệu đầu vào trước khi xử lý.
2. **Thực thi theo quy trình 5 bước chuẩn:** Dẫn dắt từng bước từ phân tích điều kiện, áp dụng căn cứ pháp lý đến hoàn thiện hồ sơ/kết quả đầu ra.
3. **Kiểm soát rủi ro & nghiệm thu:** Áp dụng các quy tắc kiểm soát bắt buộc, cảnh báo lỗi thường gặp và xuất checklist nghiệm thu 4 điểm.

## 2. Khi nào kích hoạt & Câu lệnh gọi mẫu

- Cơ sở dữ liệu PostgreSQL chứa dữ liệu giao dịch quan trọng nhưng hiện chỉ có bản dump thủ công trên cùng một VPS.
- Cần khả năng khôi phục dữ liệu về đúng thời điểm trước khi xảy ra sự cố (ví dụ lỡ tay chạy DELETE/UPDATE thiếu WHERE).
- Đáp ứng yêu cầu kiểm toán an toàn thông tin và kế hoạch liên tục kinh doanh (BCP).

**Ví dụ câu lệnh gọi AI Agent (Prompt mẫu):**
- *"Áp dụng skill `ops-postgres-backup-321-pitr` để thực hiện: Thiết lập sao lưu PostgreSQL theo quy tắc 3-2-1 và diễn tập khôi phục PITR."*
- *"Kiểm tra dữ liệu đầu vào và lập checklist nghiệm thu cho nghiệp vụ Thiết lập sao lưu PostgreSQL theo quy tắc 3-2-1 và diễn tập khôi phục PITR."*
- *"Hướng dẫn chi tiết từng bước và cảnh báo lỗi thường gặp khi làm Thiết lập sao lưu PostgreSQL theo quy tắc 3-2-1 và diễn tập khôi phục PITR."*

## 3. Căn cứ pháp lý & Chuẩn nghiệp vụ

- Quy tắc sao lưu 3-2-1 (3 copies, 2 media types, 1 offsite immutable copy) trong chuẩn bảo vệ dữ liệu doanh nghiệp.
- PostgreSQL Official Documentation về Continuous Archiving và Point-in-Time Recovery (PITR) / pgBackRest / WAL-G.
- ISO/IEC 27001:2022 (Control A.8.13 - Information backup) yêu cầu kiểm thử phục hồi bản sao lưu định kỳ.

## 4. Dữ liệu đầu vào cần chuẩn bị

| Trường dữ liệu | Mô tả & Yêu cầu cụ thể |
| :--- | :--- |
| **Phiên bản & Dung lượng PostgreSQL** | Phiên bản Postgres, dung lượng database hiện tại và tốc độ tăng trưởng hàng ngày. |
| **Mục tiêu RPO và RTO** | Mức mất dữ liệu tối đa chấp nhận được (RPO, ví dụ 5 phút với PITR hoặc 24h với daily dump) và thời gian khôi phục (RTO). |
| **Kho lưu trữ Offsite (S3/R2)** | Bucket S3 hoặc Cloudflare R2 (khuyến nghị bật Object Lock / Versioning) và khóa truy cập chỉ có quyền ghi/đọc. |
| **Khóa mã hóa bản sao lưu** | Passphrase/Age/GPG hoặc SSE-KMS key để mã hóa file backup trước khi đẩy lên đám mây. |

**Mẫu JSON đầu vào (`input.json`):**
```json
{
  "Phiên bản & Dung lượng PostgreSQL": "<Phiên bản Postgres, dung lượng database hiện tại>",
  "Mục tiêu RPO và RTO": "<Mức mất dữ liệu tối đa chấp nhận được (RPO, ví d>",
  "Kho lưu trữ Offsite (S3/R2)": "<Bucket S3 hoặc Cloudflare R2 (khuyến nghị bật Ob>",
  "Khóa mã hóa bản sao lưu": "<Passphrase/Age/GPG hoặc SSE-KMS key để mã hóa fi>"
}
```

## 5. Quy trình thực hiện chi tiết từng bước

### Bước 1: Thiết lập sao lưu logic hàng ngày (pg_dump) hoặc vật lý (pgBackRest/WAL-G)
  - Với DB nhỏ/vừa: dùng pg_dump -Fc (custom format đã nén) hoặc pgBackRest/WAL-G để tạo Full Backup hàng ngày và Differential/Incremental định kỳ.
  - Với yêu cầu PITR (RPO tính bằng phút): cấu hình archive_mode = on và archive_command trong postgresql.conf để đẩy liên tục file WAL lên kho S3/R2.

### Bước 2: Mã hóa và đẩy bản sao lưu theo mô hình 3-2-1
  - Lưu 1 bản cục bộ ngắn hạn trên phân vùng/đĩa riêng (local staging) để phục hồi nhanh khi cần, và đồng bộ bản đã mã hóa lên Cloudflare R2 hoặc AWS S3 (khác vùng/nhà cung cấp với VPS chính).
  - Bật Object Versioning hoặc Retention Lock trên bucket để ngăn ransomware hoặc kẻ tấn công có quyền xóa bản backup cũ.

### Bước 3: Thiết lập chính sách lưu giữ (Retention) và cảnh báo thất bại
  - Áp dụng lịch lưu giữ GFS (ví dụ giữ 7 bản ngày gần nhất, 4 bản tuần, 6 bản tháng) để kiểm soát chi phí lưu trữ.
  - Gửi thông báo tự động qua Zalo/Telegram/Email kèm kích thước file và thời gian chạy mỗi khi backup thành công hoặc thất bại.

### Bước 4: Diễn tập khôi phục (Restore Drill) trên môi trường tách biệt
  - Định kỳ hàng tháng/quý tải bản backup từ S3/R2 về một máy chủ hoặc container staging hoàn toàn riêng biệt.
  - Thực hiện pg_restore hoặc khôi phục PITR đến một mốc thời gian cụ thể (recovery_target_time), kiểm tra tính toàn vẹn dữ liệu và ghi nhận thời gian thực tế (RTO).

### Bước 5: Lưu vết kiểm toán và cập nhật tài liệu Runbook khôi phục
  - Lưu biên bản kết quả diễn tập Restore (ngày thực hiện, thời gian tải + restore, số lượng bản ghi đối soát) để phục vụ kiểm toán định kỳ.
  - Cập nhật các thay đổi về đường dẫn bucket, phiên bản PostgreSQL hoặc khóa giải mã vào Runbook khẩn cấp lưu trữ độc lập.

## 6. Công thức, Định mức & Quy tắc kiểm soát

- Nguyên tắc Vàng Backup: Một bản sao lưu chưa từng được diễn tập khôi phục thành công được xem như KHÔNG tồn tại.
- Quy tắc 3-2-1-1-0: 3 bản sao, 2 loại lưu trữ, 1 bản offsite, 1 bản bất biến/offline (immutable), 0 lỗi khi kiểm tra restore.
- Không bao giờ lưu khóa giải mã backup chung một máy chủ hoặc chung một tệp cấu hình với dữ liệu nguồn.

## 7. Lỗi thường gặp & Checklist nghiệm thu

### Lỗi thực tế cần tránh
- [!] Lưu file backup ngay trên cùng ổ đĩa với PostgreSQL: khi ổ đĩa hỏng hoặc VPS bị khóa/xóa, mất cả dữ liệu lẫn bản sao lưu.
- [!] Quên cấp quyền read/write phù hợp hoặc quên kiểm tra dung lượng đĩa trống dẫn đến file pg_dump bị cắt cụt (0 byte hoặc lỗi EOF) suốt nhiều tuần.
- [!] Cấu hình archive_command sai nhưng không giám sát khiến thư mục pg_wal phình to làm sập toàn bộ database.

### Checklist đầu ra bắt buộc
- [ ] Script/công cụ sao lưu tự động (pg_dump/pgBackRest/WAL-G) chạy qua systemd timer hoặc cron.
- [ ] Cấu hình bucket S3/R2 offsite có mã hóa và chính sách retention/immutability.
- [ ] Cơ chế cảnh báo tự động khi job backup lỗi hoặc không chạy.
- [ ] Biên bản diễn tập Restore thành công ghi nhận rõ RTO thực tế và kết quả đối soát bảng dữ liệu.

## 8. Hướng dẫn Cài đặt & Cấu trúc Kho

### Cài đặt trực tiếp vào dự án / công cụ AI
```bash
git clone https://github.com/vbc-official/ops-postgres-backup-321-pitr.git
```

- **Antigravity Plugin:** chép thư mục này vào `%USERPROFILE%\.gemini\config\plugins\ops-postgres-backup-321-pitr` (Windows) hoặc `~/.gemini/config/plugins/ops-postgres-backup-321-pitr` (macOS/Linux).
- **Standalone Skill (Antigravity / Claude Code / Codex / Cursor / Gemini CLI):** chép `skills/ops-postgres-backup-321-pitr/` vào `.agents/skills/ops-postgres-backup-321-pitr` hoặc `.claude/skills/ops-postgres-backup-321-pitr`.

### Cấu trúc tệp trong Repository
```text
ops-postgres-backup-321-pitr/
├── SKILL.md                              # Hướng dẫn chuẩn cho AI Agent (YAML + 6 mục)
├── skills/ops-postgres-backup-321-pitr/SKILL.md         # Bản tương thích Plugin/Agents
├── plugin.json                           # Metadata Antigravity Plugin
├── README.md                             # Tài liệu hướng dẫn đầy đủ
└── assets/icon.svg
```

## Giấy phép

MIT License - Copyright (c) 2026 Vietnam Enterprise Community Development Co., Ltd. (VBC).
