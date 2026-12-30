# Register the Windows Scheduled Task that starts the cloud daily refresh on time.
# Run once in PowerShell:  .\register_daily_task.ps1
#
# Every weekday (Mon-Fri) at 15:45 IST (after the 15:30 market close) and again
# at 16:30 IST the task runs dispatch_daily.py. That script calls the GitHub
# API to start the cloud workflow at once, because GitHub's own cron can be
# late or missing. The workflow does the refresh and deploys to GitHub Pages.
# The laptop must be on and you must be logged in.

$ErrorActionPreference = "Stop"
$root   = Split-Path -Parent $MyInvocation.MyCommand.Path
$py     = Join-Path $root ".venv\Scripts\python.exe"
$script = Join-Path $root "dispatch_daily.py"
if (-not (Test-Path $py)) {
    throw "Virtual environment not found: $py"
}

$action = New-ScheduledTaskAction -Execute $py `
    -Argument ('"' + $script + '"') -WorkingDirectory $root
$t1 = New-ScheduledTaskTrigger -Weekly `
    -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At (Get-Date "15:45")
$t2 = New-ScheduledTaskTrigger -Weekly `
    -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At (Get-Date "16:30")
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopOnIdleEnd

Register-ScheduledTask -TaskName "WallStreetJarvisDaily" `
    -Action $action -Trigger @($t1, $t2) -Settings $settings -Force | Out-Null

Write-Host "Registered task 'WallStreetJarvisDaily' every weekday at 15:45 and 16:30 IST."
Write-Host "Test now:  Start-ScheduledTask -TaskName 'WallStreetJarvisDaily'"
Write-Host "Remove:    Unregister-ScheduledTask -TaskName 'WallStreetJarvisDaily' -Confirm:`$false"
