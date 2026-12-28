# Register a Windows Scheduled Task for the daily update.
# Run once in PowerShell:  .\register_daily_task.ps1
# Runs refresh_daily.bat every weekday (Mon-Fri) at 3:45 PM IST, after market close.

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$bat  = Join-Path $root "refresh_daily.bat"
$time = "15:45"

$action  = New-ScheduledTaskAction -Execute "cmd.exe" `
    -Argument ('/c "' + $bat + '"') -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Weekly `
    -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At (Get-Date $time)
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopOnIdleEnd

Register-ScheduledTask -TaskName "BuffettSmallCapDaily" `
    -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null

Write-Host "Registered task 'BuffettSmallCapDaily' every weekday at $time."
Write-Host "Test now:  Start-ScheduledTask -TaskName 'BuffettSmallCapDaily'"
Write-Host "Remove:    Unregister-ScheduledTask -TaskName 'BuffettSmallCapDaily' -Confirm:`$false"
