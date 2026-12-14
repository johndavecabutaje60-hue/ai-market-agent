# Creates (or updates) the Windows scheduled task that runs the Weekly Competitor Watch
# every Monday at 6:00 AM. Run once from the project folder:
#   powershell -NoProfile -ExecutionPolicy Bypass -File tools\install_schedule.ps1
# Remove it later with:  Unregister-ScheduledTask -TaskName 'PRIME Weekly Watch' -Confirm:$false

$root = Split-Path $PSScriptRoot -Parent
$script = Join-Path $PSScriptRoot 'run_weekly.ps1'

$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
    -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$script`"" `
    -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday -At 6:00AM
# StartWhenAvailable: if the PC was off/asleep at 6:00, run as soon as it's back.
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -WakeToRun `
    -ExecutionTimeLimit (New-TimeSpan -Hours 2) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries

try {
    Register-ScheduledTask -TaskName 'PRIME Weekly Watch' `
        -Description 'Weekly competitor research for PRIME Auto Detailing (workflows/weekly_watch.md)' `
        -Action $action -Trigger $trigger -Settings $settings -Force -ErrorAction Stop | Out-Null
} catch {
    Write-Host "Could not create the scheduled task: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

$info = Get-ScheduledTask 'PRIME Weekly Watch' | Get-ScheduledTaskInfo
Write-Host "Scheduled task 'PRIME Weekly Watch' is set. Next run: $($info.NextRunTime)" -ForegroundColor Green
