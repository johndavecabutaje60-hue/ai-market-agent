# Weekly Competitor Watch runner, started by Windows Task Scheduler (task "PRIME Weekly Watch").
# Manual run: powershell -NoProfile -ExecutionPolicy Bypass -File tools\run_weekly.ps1
#
# Split of work (see workflows/weekly_watch.md):
#   this script (deterministic): load last week's Sheet -> run agent -> publish Doc + Sheet -> email
#   the agent (claude -p):       research only; writes report.md + table.csv. It gets NO shell access,
#                                because it reads untrusted web pages unattended.

$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$date = Get-Date -Format 'yyyy-MM-dd'
$slug = "weekly-watch-$date"
$work = Join-Path $root ".tmp\research\$slug"
$logDir = Join-Path $root '.tmp\logs'
New-Item -ItemType Directory -Force $work, $logDir | Out-Null
$log = Join-Path $logDir "weekly-$date.log"
$python = Join-Path $root '.venv\Scripts\python.exe'
$claude = Join-Path $env:APPDATA 'npm\claude.cmd'
$subject = "PRIME Weekly Watch: $date"

function Write-Log($text) { $text | Out-File $log -Append -Encoding utf8 }

function Send-Failure($reason) {
    Write-Log "FAILED: $reason"
    $body = "The PRIME Weekly Watch run on $date did not finish.`n`nReason: $reason`n`nLog file: $log`n`n" +
            "If it mentions Google auth / token errors, open the project and run:`n.venv\Scripts\python.exe tools\google_auth.py"
    & $python tools\send_alert.py --subject "PRIME Weekly Watch FAILED: $date" --body $body 2>&1 | ForEach-Object { Write-Log $_ }
    if ($LASTEXITCODE -ne 0) {
        # Email itself failed (likely Google auth). Fall back to a Windows pop-up.
        msg.exe $env:USERNAME "PRIME Weekly Watch failed on $date. See $log"
    }
    exit 1
}

"=== Weekly Watch run started $(Get-Date -Format 's') ===" | Out-File $log -Encoding utf8

# 1. Last week's table (or the starting competitor list on the first run).
$lastWeek = Join-Path $work 'last_week.csv'
& $python tools\get_latest_sheet.py --prefix "Weekly Watch" | Out-File $lastWeek -Encoding utf8
if ($LASTEXITCODE -ne 0) { Send-Failure "Could not read last week's Sheet from Google Drive (auth problem?)." }
if ((Get-Content $lastWeek -TotalCount 1) -eq 'NONE') {
    Write-Log "No previous Weekly Watch: baseline run from the Top Detailers table."
    & $python tools\get_latest_sheet.py --prefix "Top Detailers in Quezon City - Table" | Out-File $lastWeek -Encoding utf8
    if ($LASTEXITCODE -ne 0) { Send-Failure "Could not read the Top Detailers table from Google Drive." }
}

# 2. Research agent: web + read + write only inside today's work folder.
$rel = ".tmp/research/$slug"
$prompt = "Today is $date. Do the research part of workflows/weekly_watch.md (read it, and workflows/research.md, first). " +
          "Last week's table is in $rel/last_week.csv. Write your notes to $rel/notes.md, the report to $rel/report.md " +
          "and the table to $rel/table.csv. Do not publish or email; the runner does that. " +
          "This is an unattended scheduled run: do not ask questions; if something blocks you, finish what you can and explain it in the report."
# Edit(path) rules cover all file-writing tools (Write(path) rules are ignored for file checks).
$allowed = @('Read', 'Glob', 'Grep', 'WebSearch', 'WebFetch', "Edit($rel/**)")
Write-Log "--- agent output ---"
& $claude -p $prompt --allowedTools $allowed --max-turns 100 2>&1 | ForEach-Object { Write-Log $_ }
Write-Log "--- agent exit code $LASTEXITCODE ---"

$report = Join-Path $work 'report.md'
$table = Join-Path $work 'table.csv'
if (-not (Test-Path $report)) { Send-Failure "The agent did not write report.md." }

# 3. Publish (titles start with 'Weekly Watch' so next week's run finds them).
$docOut = & $python tools\publish_report.py $report --title "Weekly Watch $date" 2>&1
$docOut | ForEach-Object { Write-Log $_ }
$docUrl = ($docOut | Select-String -Pattern 'https://\S+').Matches.Value | Select-Object -First 1
if (-not $docUrl) { Send-Failure "Publishing the Google Doc failed." }

$emailArgs = @($report, '--subject', $subject, '--doc', $docUrl)
if (Test-Path $table) {
    $sheetOut = & $python tools\publish_table.py $table --title "Weekly Watch $date - table" 2>&1
    $sheetOut | ForEach-Object { Write-Log $_ }
    $sheetUrl = ($sheetOut | Select-String -Pattern 'https://\S+').Matches.Value | Select-Object -First 1
    if ($sheetUrl) { $emailArgs += @('--sheet', $sheetUrl) } else { Write-Log "WARNING: Sheet publish failed; emailing without it." }
} else {
    Write-Log "WARNING: no table.csv; next week will compare against an older table."
}

# 4. Email summary + conclusion.
& $python tools\email_report.py @emailArgs 2>&1 | ForEach-Object { Write-Log $_ }
if ($LASTEXITCODE -ne 0) { Send-Failure "Sending the report email failed (report is in Drive: $docUrl)." }

Write-Log "=== Finished OK $(Get-Date -Format 's') ==="
exit 0
