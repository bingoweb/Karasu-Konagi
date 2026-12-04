# Copy reusable trial assets into the repository's ignored source tree, never its exterior.
param(
    [string] $Trial = 'C:\Users\tayla\Kalem\projeler\orman-evi-chatgpt'
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$root = Split-Path -Parent $PSScriptRoot
$destinationRoot = Join-Path $root 'kaynak'
$trialRoot = (Resolve-Path -LiteralPath $Trial).Path

function Copy-Checked {
    param([string] $Source, [string] $Destination, [string[]] $Patterns, [switch] $Recursive)
    $null = New-Item -ItemType Directory -Force -Path $Destination
    $options = @('/R:2', '/W:1', '/NFL', '/NDL', '/NJH', '/NJS', '/NP', '/COPY:DAT', '/DCOPY:DAT', '/XJ')
    if ($Recursive) { $options += '/E' }
    & robocopy.exe $Source $Destination @Patterns @options
    if ($LASTEXITCODE -ge 8) { throw "Robocopy failed ($LASTEXITCODE): $Source" }
}

foreach ($group in @('materials', 'models', 'blood', 'kultur')) {
    $source = Join-Path $trialRoot "kaynak\$group"
    $destination = Join-Path $destinationRoot $group
    Copy-Checked $source $destination @('*') -Recursive
    $sourceFiles = @(Get-ChildItem -LiteralPath $source -Recurse -File)
    $targetFiles = @(Get-ChildItem -LiteralPath $destination -Recurse -File)
    $sourceBytes = ($sourceFiles | Measure-Object Length -Sum).Sum
    $targetBytes = ($targetFiles | Measure-Object Length -Sum).Sum
    if ($sourceFiles.Count -ne $targetFiles.Count -or $sourceBytes -ne $targetBytes) {
        throw "Count/size mismatch: $group"
    }
    Write-Output "VERIFY:$group files=$($targetFiles.Count) bytes=$targetBytes"
}

$indices = Join-Path $destinationRoot 'index'
Copy-Checked (Join-Path $trialRoot 'kaynak') $destinationRoot @('*-index.json')
Copy-Checked (Join-Path $trialRoot 'asset-tools') $indices @('materials.json', 'horror-assets.json', 'material-batches.json')
Copy-Checked (Join-Path $trialRoot 'plan-tools') $indices @('kultur-envanter.json')
Copy-Checked $trialRoot $indices @('KAYNAK.md')
Write-Output 'K2 source copy complete.'
