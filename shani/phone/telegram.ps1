# Shani on Telegram: a Claude Code session your bot talks to, with the same guard, tools and rules as the HUD.
# One-time setup is in docs/PHONE.md (BotFather, the telegram plugin, pairing, allowlist). Keep this window open.
$shani = Split-Path -Parent $PSScriptRoot
$data = Join-Path $shani "data"
python (Join-Path $shani "runtime.py") | Out-Null
$work = if ($env:SHANI_WORKDIR) { $env:SHANI_WORKDIR } else { "C:\Users\DELL\project" }
Set-Location $work
claude --channels plugin:telegram@claude-plugins-official --chrome --permission-mode auto `
  --settings (Join-Path $data "settings.json") `
  --mcp-config (Join-Path $data "mcp-full.json") `
  --append-system-prompt-file (Join-Path $data "system-prompt.txt")
