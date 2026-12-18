#!/usr/bin/env bash
set -euo pipefail

SKILL_ID="431"
SKILL_SLUG="ops-postgres-backup-321-pitr"
REPO_URL="https://github.com/vbc-official/ops-postgres-backup-321-pitr.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_help() {
  cat <<EOF
Usage: bash scripts/quickstart.sh [--info | --inputs | --checklist | --template FILE | --validate FILE | --install DIR]
Skill: [${SKILL_ID}] ${SKILL_SLUG}
EOF
}

show_info() {
  printf 'Skill ID: %s\n' "${SKILL_ID}"
  printf 'Slug:     %s\n' "${SKILL_SLUG}"
  printf 'Repo:     %s\n' "${REPO_URL}"
}

show_inputs() {
  printf 'Required inputs for %s:\n' "${SKILL_SLUG}"
  printf '  - %s: %s\n' "Phiên bản & Dung lượng PostgreSQL" "Phiên bản Postgres, dung lượng database hiện tại và tốc độ tăng trưởng hàng ngày."
  printf '  - %s: %s\n' "Mục tiêu RPO và RTO" "Mức mất dữ liệu tối đa chấp nhận được (RPO, ví dụ 5 phút với PITR hoặc 24h với daily dump) và thời gian khôi phục (RTO)."
  printf '  - %s: %s\n' "Kho lưu trữ Offsite (S3/R2)" "Bucket S3 hoặc Cloudflare R2 (khuyến nghị bật Object Lock / Versioning) và khóa truy cập chỉ có quyền ghi/đọc."
  printf '  - %s: %s\n' "Khóa mã hóa bản sao lưu" "Passphrase/Age/GPG hoặc SSE-KMS key để mã hóa file backup trước khi đẩy lên đám mây."
}

show_checklist() {
  printf 'Verification checklist for %s:\n' "${SKILL_SLUG}"
  printf '%s\n' "1. [ ] Script/công cụ sao lưu tự động (pg_dump/pgBackRest/WAL-G) chạy qua systemd timer hoặc cron."
  printf '%s\n' "2. [ ] Cấu hình bucket S3/R2 offsite có mã hóa và chính sách retention/immutability."
  printf '%s\n' "3. [ ] Cơ chế cảnh báo tự động khi job backup lỗi hoặc không chạy."
  printf '%s\n' "4. [ ] Biên bản diễn tập Restore thành công ghi nhận rõ RTO thực tế và kết quả đối soát bảng dữ liệu."
}

MODE="${1:---info}"
case "${MODE}" in
  --help|-h) show_help ;;
  --info) show_info ;;
  --inputs) show_inputs ;;
  --checklist) show_checklist ;;
  --template)
    OUT_FILE="${2:-input-template.json}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --template "${OUT_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --template "${OUT_FILE}"; fi
    ;;
  --validate)
    IN_FILE="${2:?Missing input JSON file path}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --validate "${IN_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --validate "${IN_FILE}"; fi
    ;;
  --install)
    TARGET_DIR="${2:-.agents/skills/${SKILL_SLUG}}"
    git clone "${REPO_URL}" "${TARGET_DIR}"
    ;;
  *)
    show_help
    exit 1
    ;;
esac
