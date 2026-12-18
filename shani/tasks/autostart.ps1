# Start Shani's server by itself when you log in to Windows, hidden, and restart it if it crashes.
# The chores and the morning brief run inside the server, so this is what makes them happen every day.
#
#   powershell -ExecutionPolicy Bypass -File shani\tasks\autostart.ps1          turn it on
#   powershell -ExecutionPolicy Bypass -File shani\tasks\autostart.ps1 -Remove  turn it off
#   add -Voice to also start "Hey Jarvis" listening (shani\voice.py) at login; it needs requirements-voice.txt
#
# Runs as you (not admin), only while you're logged in. Uses Windows Task Scheduler, which is built in: nothing to install.
# Your token is read from Credential Manager, so it is never written into the task.
param([switch]$Remove, [switch]$Voice)
$ErrorActionPreference = "Stop"
$name = "Shani"

if ($Remove) {
    Unregister-ScheduledTask -TaskName $name -Confirm:$false -ErrorAction SilentlyContinue
    Unregister-ScheduledTask -TaskName "$name Voice" -Confirm:$false -ErrorAction SilentlyContinue
    Write-Host "Shani ab login pe apne aap start nahi hogi."
    exit 0
}

$shani = Split-Path -Parent $PSScriptRoot           # ...\ben10\shani
$python = (Get-Command python -ErrorAction Stop).Source
$pythonw = Join-Path (Split-Path $python) "pythonw.exe"   # no console window
if (-not (Test-Path $pythonw)) { $pythonw = $python }

Push-Location $shani
& $python -c "import config,sys; sys.exit(0 if config.secret('SHANI_TOKEN') else 1)"
$missing = $LASTEXITCODE -ne 0
Pop-Location
if ($missing) {
    Write-Host "Pehle token Credential Manager me rakho (ek baar):"
    Write-Host "  python -c `"import keyring; keyring.set_password('shani', 'SHANI_TOKEN', input('token: '))`""
    exit 1
}

$action = New-ScheduledTaskAction -Execute $pythonw -Argument "`"$shani\server.py`"" -WorkingDirectory $shani
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
    -RestartCount 5 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited

Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Force | Out-Null
Start-ScheduledTask -TaskName $name
if ($Voice) {
    $va = New-ScheduledTaskAction -Execute $pythonw -Argument "`"$shani\voice.py`"" -WorkingDirectory $shani
    Register-ScheduledTask -TaskName "$name Voice" -Action $va -Trigger $trigger -Settings $settings -Principal $principal -Force | Out-Null
    Start-ScheduledTask -TaskName "$name Voice"
    Write-Host "Voice bhi chalu: 'Hey Jarvis' bolo, beep ke baad command."
}
Write-Host "Ho gaya. Shani ab har login pe chupchaap start hogi. Band karne ke liye: autostart.ps1 -Remove"
Write-Host "Laptop sleep me ho to chores ruk jaate hain; jaagne pe ek baar catch-up hota hai (12 ghante tak)."
