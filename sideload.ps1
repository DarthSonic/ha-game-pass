# sideload.ps1 - copy the integration and its blueprints to a Home Assistant for a test before a release.
# From the template ha-integration-template: change it there, not in a project.
#
# The Marketplace installs from releases. To try a change first, this packs the integration and the
# blueprints, copies them over SSH (OpenSSH is part of Windows) and unpacks them under /config.
# Restart Home Assistant afterwards so the new code and translations load.
#
# Needs: the "Advanced SSH & Web Terminal" app (or any SSH access to the config folder).
# Usage: pwsh -File .\sideload.ps1 -HaHost homeassistant.local -HaUser root [-KeyFile <path>]
# -SkipBlueprint copies only the integration and leaves the blueprints there as they are.
# The default key ~\.ssh\ha_ed25519 is one key for the SSH app, shared by all integrations:
# ssh-keygen -t ed25519 -f "$env:USERPROFILE\.ssh\ha_ed25519", then add the .pub to the app.

param(
    [string]$HaHost = "homeassistant.local",
    [string]$HaUser = "root",
    [string]$ConfigRoot = "/config",
    [string]$KeyFile = (Join-Path $env:USERPROFILE ".ssh\ha_ed25519"),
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

$domain = "xbox_game_pass"
$component = "custom_components/$domain"
[string[]]$paths = @($component)
if (-not $SkipBlueprint) {
    # Every blueprint of the repository, in the folders Home Assistant reads them from.
    $paths += Get-ChildItem -Path (Join-Path $PSScriptRoot "blueprints") -Recurse -Filter *.yaml -ErrorAction SilentlyContinue |
        ForEach-Object { [IO.Path]::GetRelativePath($PSScriptRoot, $_.FullName).Replace("\", "/") }
}
foreach ($path in $paths) {
    if (-not (Test-Path (Join-Path $PSScriptRoot $path))) { throw "Not found: $path" }
}

$archive = Join-Path $env:TEMP "${domain}_sideload.tgz"
# The tar of Windows. Started from Git Bash, "tar" would be Git's GNU tar, which reads "D:\..." as a
# remote host and fails.
$tar = Join-Path $env:SystemRoot "System32\tar.exe"
if (-not (Test-Path $tar)) { $tar = "tar" }
& $tar --exclude="*__pycache__*" -czf $archive -C $PSScriptRoot @paths
if ($LASTEXITCODE -ne 0) { throw "tar failed" }

$target = "${HaUser}@${HaHost}"
scp @ssh $archive "${target}:/tmp/${domain}_sideload.tgz"
if ($LASTEXITCODE -ne 0) { throw "scp failed" }

$remote = "cd '$ConfigRoot' && rm -rf '$component' && tar -xzf /tmp/${domain}_sideload.tgz " +
          "&& rm -f /tmp/${domain}_sideload.tgz && grep version '$component/manifest.json'"
ssh @ssh $target $remote
if ($LASTEXITCODE -ne 0) { throw "unpacking on Home Assistant failed" }
Remove-Item $archive -Force -ErrorAction SilentlyContinue

Write-Host "Copied: $($paths -join ', '). Restart Home Assistant: Settings > System > Restart." -ForegroundColor Green
