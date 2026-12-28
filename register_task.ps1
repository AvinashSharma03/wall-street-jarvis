# Register a Windows Scheduled Task to run the analysis every week.
# Run once in PowerShell:  .\register_task.ps1
# Default: every Friday at 4:00 PM. Adjust $Day / $Time below.

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$runner = Join-Path $root "run_weekly.ps1"
$day  = "Friday"
$time = "16:00"

$action  = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$runner`"" -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek $day -At (Get-Date $time)
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopOnIdleEnd

Register-ScheduledTask -TaskName "BuffettSmallCapWeekly" `
    -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null

Write-Host "Registered task 'BuffettSmallCapWeekly' every $day at $time."
Write-Host "Test now:  Start-ScheduledTask -TaskName 'BuffettSmallCapWeekly'"
Write-Host "Remove:    Unregister-ScheduledTask -TaskName 'BuffettSmallCapWeekly' -Confirm:`$false"
