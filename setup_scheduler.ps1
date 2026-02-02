# PowerShell script to create scheduled task for Podcast Trend Collection
# Run this script as Administrator: powershell -ExecutionPolicy Bypass -File setup_scheduler.ps1

$taskName = "PodcastTrendCollection"
$scriptPath = "C:\Users\matto\projects\Podcast_Analyzer\run_daily.bat"
$triggerTime = "06:00"

# Remove existing task if it exists
Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue

# Create the action
$action = New-ScheduledTaskAction -Execute $scriptPath -WorkingDirectory "C:\Users\matto\projects\Podcast_Analyzer"

# Create daily trigger at 6 AM
$trigger = New-ScheduledTaskTrigger -Daily -At $triggerTime

# Create settings
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

# Register the task
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -Description "Daily podcast trend data collection"

Write-Host ""
Write-Host "Scheduled task '$taskName' created successfully!" -ForegroundColor Green
Write-Host "The task will run daily at $triggerTime" -ForegroundColor Cyan
Write-Host ""
Write-Host "To view the task: Task Scheduler -> Task Scheduler Library -> $taskName"
Write-Host "To run manually: schtasks /run /tn `"$taskName`""
Write-Host "To delete: schtasks /delete /tn `"$taskName`" /f"
