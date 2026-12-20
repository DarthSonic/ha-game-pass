# sideload.ps1 - copy the integration and the blueprints to a Home Assistant for a test before a release.
#
# The Marketplace installs from releases. To try a change first, this packs the integration and the
# blueprint, copies them over SSH (OpenSSH is part of Windows) and unpacks them under /config.
# Restart Home Assistant afterwards so the new code and translations load.
#
# Needs: the "Advanced SSH & Web Terminal" app (or any SSH access to the config folder).
# Usage: pwsh -File .\sideload.ps1 -HaHost homeassistant.local -HaUser root [-KeyFile <path>]
# -SkipBlueprint copies only the integration and leaves the blueprints there as they are, for
# example to try the repair that updates an old notification blueprint.

param(
    [string]$HaHost = "homeassistant.local",
    [string]$HaUser = "root",
    [string]$ConfigRoot = "/config",
    [string]$KeyFile = (Join-Path $env:USERPROFILE ".ssh\id_ed25519"),
    [switch]$SkipBlueprint
)

$ErrorActionPreference = "Stop"
# A cipher and MAC that the SSH app offers and that survive larger transfers.
$ssh = @(
    "-o", "StrictHostKeyChecking=accept-new",
    "-c", "aes256-ctr",
    "-o", "MACs=hmac-sha2-256-etm@openssh.com,hmac-sha2-512-etm@openssh.com,umac-128-etm@openssh.com"
)
if (Test-Path $KeyFile) {
    $ssh += @("-i", $KeyFile, "-o", "IdentitiesOnly=yes")
}

$component = "custom_components/xbox_game_pass"
$blueprints = @(
    "blueprints/automation/xbox_game_pass/game_pass_news.yaml",
    "blueprints/automation/xbox_game_pass/game_pass_assist.yaml"
)
[string[]]$paths = if ($SkipBlueprint) { $component } else { @($component) + $blueprints }
foreach ($path in $paths) {
    if (-not (Test-Path (Join-Path $PSScriptRoot $path))) { throw "Not found: $path" }
}

$archive = Join-Path $env:TEMP "xbox_game_pass_sideload.tgz"
tar --exclude="*__pycache__*" -czf $archive -C $PSScriptRoot @paths
if ($LASTEXITCODE -ne 0) { throw "tar failed" }

$target = "${HaUser}@${HaHost}"
scp @ssh $archive "${target}:/tmp/xbox_game_pass_sideload.tgz"
if ($LASTEXITCODE -ne 0) { throw "scp failed" }

$remote = "cd '$ConfigRoot' && rm -rf '$component' && tar -xzf /tmp/xbox_game_pass_sideload.tgz " +
          "&& rm -f /tmp/xbox_game_pass_sideload.tgz && grep version '$component/manifest.json'"
ssh @ssh $target $remote
if ($LASTEXITCODE -ne 0) { throw "unpacking on Home Assistant failed" }
Remove-Item $archive -Force -ErrorAction SilentlyContinue

Write-Host "Copied. Restart Home Assistant: Settings > System > Restart." -ForegroundColor Green
