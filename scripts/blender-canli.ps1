# Start only the isolated Karasu Konagi Blender session.
param(
    [string] $AddonSource = 'C:\Users\tayla\Kalem\projeler\orman-evi-chatgpt\mcp\addons\blender_mcp.py',
    [switch] $K2Model
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$expected = '9616DAC86CE375A72289BA61C58A5A44288CA9B86B2BE82728DE97FF55ED3F6A'
$addon = Join-Path $root 'blender/mcp/blender_mcp.py'
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
$launcher = Join-Path $root 'blender/canli.py'

if (Get-NetTCPConnection -LocalPort 9877 -State Listen -ErrorAction SilentlyContinue) {
    throw 'Port 9877 is already in use; inspect the existing session first.'
}
$existing = @(Get-CimInstance Win32_Process -Filter "Name = 'blender.exe'" | Where-Object {
    $_.CommandLine -like "*$launcher*"
})
if ($existing.Count -gt 0) {
    throw 'This project already has an interactive Blender process.'
}
if (-not (Test-Path -LiteralPath $addon)) {
    if ((Get-FileHash -LiteralPath $AddonSource -Algorithm SHA256).Hash -ne $expected) {
        throw 'Unexpected source addon SHA256.'
    }
    $null = New-Item -ItemType Directory -Force -Path (Split-Path -Parent $addon)
    Copy-Item -LiteralPath $AddonSource -Destination $addon
}
if ((Get-FileHash -LiteralPath $addon -Algorithm SHA256).Hash -ne $expected) {
    throw 'Unexpected local addon SHA256.'
}
$launchArgs = @('--factory-startup', '-M')
if ($K2Model) {
    $model = Join-Path $root 'uretim/k2/model-probe.blend'
    if (-not (Test-Path -LiteralPath $model -PathType Leaf)) {
        throw 'Run the K2 model probe before opening its saved model.'
    }
    $launchArgs += ('"' + $model + '"')
}
$launchArgs += @('--python', ('"' + $launcher + '"'))
$process = Start-Process -FilePath $blender -ArgumentList $launchArgs -WorkingDirectory $root -PassThru
Write-Output "Blender PID: $($process.Id)"
