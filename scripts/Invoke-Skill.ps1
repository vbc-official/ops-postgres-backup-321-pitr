<#
.SYNOPSIS
PowerShell runner for standalone skill repository ops-postgres-backup-321-pitr.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/ops-postgres-backup-321-pitr'
)

$ErrorActionPreference = 'Stop'
$SkillId = '431'
$SkillSlug = 'ops-postgres-backup-321-pitr'
$RepoUrl = 'https://github.com/vbc-official/ops-postgres-backup-321-pitr.git'

$RequiredInputs = @(
    @{ Field = 'Phiên bản & Dung lượng PostgreSQL'; Detail = 'Phiên bản Postgres, dung lượng database hiện tại và tốc độ tăng trưởng hàng ngày.' },
    @{ Field = 'Mục tiêu RPO và RTO'; Detail = 'Mức mất dữ liệu tối đa chấp nhận được (RPO, ví dụ 5 phút với PITR hoặc 24h với daily dump) và thời gian khôi phục (RTO).' },
    @{ Field = 'Kho lưu trữ Offsite (S3/R2)'; Detail = 'Bucket S3 hoặc Cloudflare R2 (khuyến nghị bật Object Lock / Versioning) và khóa truy cập chỉ có quyền ghi/đọc.' },
    @{ Field = 'Khóa mã hóa bản sao lưu'; Detail = 'Passphrase/Age/GPG hoặc SSE-KMS key để mã hóa file backup trước khi đẩy lên đám mây.' }
)
$Checklist = @(
    'Script/công cụ sao lưu tự động (pg_dump/pgBackRest/WAL-G) chạy qua systemd timer hoặc cron.',
    'Cấu hình bucket S3/R2 offsite có mã hóa và chính sách retention/immutability.',
    'Cơ chế cảnh báo tự động khi job backup lỗi hoặc không chạy.',
    'Biên bản diễn tập Restore thành công ghi nhận rõ RTO thực tế và kết quả đối soát bảng dữ liệu.'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'Thiết lập sao lưu PostgreSQL theo quy tắc 3-2-1 và diễn tập khôi phục PITR'
            Category = 'Hạ tầng Cloud, VPS, DevOps & SecOps'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
