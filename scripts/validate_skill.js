#!/usr/bin/env node
"use strict";

const fs = require("fs");
const path = require("path");

const SKILL_SPEC = {
  "id": "431",
  "slug": "ops-postgres-backup-321-pitr",
  "title": "Thiết lập sao lưu PostgreSQL theo quy tắc 3-2-1 và diễn tập khôi phục PITR",
  "description": "Xây dựng chiến lược sao lưu PostgreSQL chuẩn 3-2-1 (3 bản sao, 2 loại phương tiện lưu trữ, 1 bản ngoài site trên S3/R2) kết hợp mã hóa bản sao lưu, lưu trữ WAL cho Point-in-Time Recovery (PITR) và diễn tập khôi phục định kỳ.",
  "category": "Hạ tầng Cloud, VPS, DevOps & SecOps",
  "language": "vi",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Phiên bản & Dung lượng PostgreSQL",
      "detail": "Phiên bản Postgres, dung lượng database hiện tại và tốc độ tăng trưởng hàng ngày."
    },
    {
      "field": "Mục tiêu RPO và RTO",
      "detail": "Mức mất dữ liệu tối đa chấp nhận được (RPO, ví dụ 5 phút với PITR hoặc 24h với daily dump) và thời gian khôi phục (RTO)."
    },
    {
      "field": "Kho lưu trữ Offsite (S3/R2)",
      "detail": "Bucket S3 hoặc Cloudflare R2 (khuyến nghị bật Object Lock / Versioning) và khóa truy cập chỉ có quyền ghi/đọc."
    },
    {
      "field": "Khóa mã hóa bản sao lưu",
      "detail": "Passphrase/Age/GPG hoặc SSE-KMS key để mã hóa file backup trước khi đẩy lên đám mây."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Thiết lập sao lưu logic hàng ngày (pg_dump) hoặc vật lý (pgBackRest/WAL-G)",
      "actions": [
        "Với DB nhỏ/vừa: dùng pg_dump -Fc (custom format đã nén) hoặc pgBackRest/WAL-G để tạo Full Backup hàng ngày và Differential/Incremental định kỳ.",
        "Với yêu cầu PITR (RPO tính bằng phút): cấu hình archive_mode = on và archive_command trong postgresql.conf để đẩy liên tục file WAL lên kho S3/R2."
      ]
    },
    {
      "stepTitle": "Mã hóa và đẩy bản sao lưu theo mô hình 3-2-1",
      "actions": [
        "Lưu 1 bản cục bộ ngắn hạn trên phân vùng/đĩa riêng (local staging) để phục hồi nhanh khi cần, và đồng bộ bản đã mã hóa lên Cloudflare R2 hoặc AWS S3 (khác vùng/nhà cung cấp với VPS chính).",
        "Bật Object Versioning hoặc Retention Lock trên bucket để ngăn ransomware hoặc kẻ tấn công có quyền xóa bản backup cũ."
      ]
    },
    {
      "stepTitle": "Thiết lập chính sách lưu giữ (Retention) và cảnh báo thất bại",
      "actions": [
        "Áp dụng lịch lưu giữ GFS (ví dụ giữ 7 bản ngày gần nhất, 4 bản tuần, 6 bản tháng) để kiểm soát chi phí lưu trữ.",
        "Gửi thông báo tự động qua Zalo/Telegram/Email kèm kích thước file và thời gian chạy mỗi khi backup thành công hoặc thất bại."
      ]
    },
    {
      "stepTitle": "Diễn tập khôi phục (Restore Drill) trên môi trường tách biệt",
      "actions": [
        "Định kỳ hàng tháng/quý tải bản backup từ S3/R2 về một máy chủ hoặc container staging hoàn toàn riêng biệt.",
        "Thực hiện pg_restore hoặc khôi phục PITR đến một mốc thời gian cụ thể (recovery_target_time), kiểm tra tính toàn vẹn dữ liệu và ghi nhận thời gian thực tế (RTO)."
      ]
    },
    {
      "stepTitle": "Lưu vết kiểm toán và cập nhật tài liệu Runbook khôi phục",
      "actions": [
        "Lưu biên bản kết quả diễn tập Restore (ngày thực hiện, thời gian tải + restore, số lượng bản ghi đối soát) để phục vụ kiểm toán định kỳ.",
        "Cập nhật các thay đổi về đường dẫn bucket, phiên bản PostgreSQL hoặc khóa giải mã vào Runbook khẩn cấp lưu trữ độc lập."
      ]
    }
  ],
  "rules": [
    "Nguyên tắc Vàng Backup: Một bản sao lưu chưa từng được diễn tập khôi phục thành công được xem như KHÔNG tồn tại.",
    "Quy tắc 3-2-1-1-0: 3 bản sao, 2 loại lưu trữ, 1 bản offsite, 1 bản bất biến/offline (immutable), 0 lỗi khi kiểm tra restore.",
    "Không bao giờ lưu khóa giải mã backup chung một máy chủ hoặc chung một tệp cấu hình với dữ liệu nguồn."
  ],
  "pitfalls": [
    "Lưu file backup ngay trên cùng ổ đĩa với PostgreSQL: khi ổ đĩa hỏng hoặc VPS bị khóa/xóa, mất cả dữ liệu lẫn bản sao lưu.",
    "Quên cấp quyền read/write phù hợp hoặc quên kiểm tra dung lượng đĩa trống dẫn đến file pg_dump bị cắt cụt (0 byte hoặc lỗi EOF) suốt nhiều tuần.",
    "Cấu hình archive_command sai nhưng không giám sát khiến thư mục pg_wal phình to làm sập toàn bộ database."
  ],
  "checklist": [
    "Script/công cụ sao lưu tự động (pg_dump/pgBackRest/WAL-G) chạy qua systemd timer hoặc cron.",
    "Cấu hình bucket S3/R2 offsite có mã hóa và chính sách retention/immutability.",
    "Cơ chế cảnh báo tự động khi job backup lỗi hoặc không chạy.",
    "Biên bản diễn tập Restore thành công ghi nhận rõ RTO thực tế và kết quả đối soát bảng dữ liệu."
  ]
};

function buildTemplate() {
  const tpl = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    tpl[item.field] = "";
  }
  return tpl;
}

function validateInput(payload) {
  const present = [];
  const missing = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const val = payload[item.field];
    if (val === undefined || val === null || String(val).trim() === "") missing.push(item.field);
    else present.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const score = total > 0 ? Math.round((present.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missing.length === 0, readinessPercent: score, presentFields: present, missingFields: missing };
}

function main() {
  const args = process.argv.slice(2);
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const target = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(target, JSON.stringify(buildTemplate(), null, 2) + "\n", "utf8");
    console.log("Created template:", target);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const result = validateInput(JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")));
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  if (args.includes("--checklist")) {
    SKILL_SPEC.checklist.forEach((item, i) => console.log(`${i + 1}. [ ] ${item}`));
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    requiredFields: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (require.main === module) {
  main();
}

module.exports = { SKILL_SPEC, buildTemplate, validateInput };
