# Start Claude Code as one of your accounts, each with its own config folder, so logins and limits never mix.
#   powershell -File shani\tasks\claude-as.ps1 pro1            (any extra words are passed on to claude)
# First time for an account: run it, then type /login inside and sign in with that account.
param([Parameter(Mandatory = $true)][string]$Account, [Parameter(ValueFromRemainingArguments = $true)]$Rest)
$ErrorActionPreference = "Stop"
$shani = Split-Path -Parent $PSScriptRoot
$list = Join-Path $shani "data\usage\accounts.json"
if (-not (Test-Path $list)) { Write-Host "Pehle: python shani\usage.py add $Account C:\Users\$env:USERNAME\.claude-$Account"; exit 1 }
$acc = (Get-Content $list -Raw | ConvertFrom-Json).$Account
if (-not $acc) { Write-Host "Account '$Account' nahi mila. python shani\usage.py add $Account <folder>"; exit 1 }
$env:CLAUDE_CONFIG_DIR = $acc.config_dir
$env:SHANI_ACCOUNT = $Account
Write-Host "Claude Code as $Account ($($acc.config_dir))"
& claude @Rest
