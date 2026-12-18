#!/usr/bin/env python3
"""Python runner and input validator for ops-postgres-backup-321-pitr."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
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
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def export_markdown_report(payload: Dict[str, Any], out_path: Path) -> None:
    """Write a complete Markdown audit and checklist report to disk."""
    validation = validate_payload(payload)
    sections = [
        render_runbook(payload),
        "",
        "## Readiness Assessment",
        f"- Ready: {validation['ready']}",
        f"- Readiness Score: {validation['readinessPercent']}%",
        f"- Missing Fields: {', '.join(validation['missingFields']) or 'None'}",
        "",
        "## Key Rules & Guardrails",
    ]
    for rule in SKILL_SPEC["rules"]:
        sections.append(f"- {rule}")
    sections.append("")
    sections.append("## Common Pitfalls")
    for pitfall in SKILL_SPEC["pitfalls"]:
        sections.append(f"- {pitfall}")
    out_path.write_text("\n".join(sections) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
