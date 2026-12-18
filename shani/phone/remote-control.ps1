# Shani from the Claude app: Remote Control serves a session from this laptop to the Claude app on your phone.
# The guard hook comes along through --settings. Keep this window open; press space for the QR code.
$shani = Split-Path -Parent $PSScriptRoot
$data = Join-Path $shani "data"
python (Join-Path $shani "runtime.py") | Out-Null
$work = if ($env:SHANI_WORKDIR) { $env:SHANI_WORKDIR } else { "C:\Users\DELL\project" }
Set-Location $work
claude remote-control --chrome --permission-mode auto --settings (Join-Path $data "settings.json")
