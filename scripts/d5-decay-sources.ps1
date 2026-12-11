param(
    [Parameter(Mandatory)][string[]]$Id
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
Set-Location (Split-Path $PSScriptRoot -Parent)
$indexPath = 'kaynak/material-index.json'
$index = @(Get-Content -Raw -LiteralPath $indexPath | ConvertFrom-Json -AsHashtable)
$maps = [ordered]@{base=@('Diffuse','jpg');normal=@('nor_gl','jpg');roughness=@('Rough','jpg');height=@('Displacement','png')}
foreach ($asset in $Id) {
    if ($asset -notmatch '^[a-z0-9_]+$') { throw "Invalid Poly Haven asset ID: $asset" }
    if ($index.id -contains $asset) { Write-Output "EXISTS:$asset"; continue }
    $meta = Invoke-RestMethod "https://api.polyhaven.com/info/$asset" -TimeoutSec 30
    $files = Invoke-RestMethod "https://api.polyhaven.com/files/$asset" -TimeoutSec 30
    if ($meta.type -ne 1 -or $meta.dimensions.Count -ne 2) { throw "Not a measured surface: $asset" }
    $directory = "kaynak/materials/$asset"
    $null = New-Item -ItemType Directory -Force -Path $directory
    $result = [ordered]@{}
    foreach ($key in $maps.Keys) {
        $selector = $maps[$key]
        $candidate = $files.($selector[0]).'2k'.($selector[1])
        if (-not $candidate -or -not $candidate.md5 -or -not $candidate.size) { throw "Missing official 2K map: $asset/$key" }
        $uri = [uri]$candidate.url
        if ($uri.Scheme -ne 'https' -or $uri.Host -ne 'dl.polyhaven.org') { throw "Unexpected provider host: $uri" }
        $leaf = [IO.Path]::GetFileName($uri.AbsolutePath)
        $path = "$directory/$leaf"
        if (-not (Test-Path -LiteralPath $path)) {
            $temp = "$path.partial"
            Invoke-WebRequest -Uri $uri -OutFile $temp -TimeoutSec 60
            if ((Get-Item -LiteralPath $temp).Length -ne $candidate.size -or (Get-FileHash -LiteralPath $temp -Algorithm MD5).Hash -ne $candidate.md5) {
                Remove-Item -LiteralPath $temp
                throw "Source size or MD5 mismatch: $asset/$key"
            }
            Move-Item -LiteralPath $temp -Destination $path
        }
        if ((Get-Item -LiteralPath $path).Length -ne $candidate.size -or (Get-FileHash -LiteralPath $path -Algorithm MD5).Hash -ne $candidate.md5) { throw "Existing file mismatch: $path" }
        $result[$key] = [ordered]@{
            path=$path; bytes=(Get-Item -LiteralPath $path).Length
            sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
            source_url=$candidate.url; source_md5=$candidate.md5
        }
        Write-Output "MAP:$asset/$key $($result[$key].bytes) bytes verified"
    }
    $metadata = "$directory/source.json"
    [ordered]@{info=$meta;files=$files;source="https://polyhaven.com/a/$asset";license='CC0'} | ConvertTo-Json -Depth 30 | Set-Content -LiteralPath $metadata -Encoding utf8
    $row = [ordered]@{
        id=$asset;provider='polyhaven';asset=$asset;source="https://polyhaven.com/a/$asset";license='CC0'
        usage='D5: physical decay study; candidate only until visual review';type='surface';resolution='2k'
        name=$meta.name;authors=($meta.authors.PSObject.Properties.Name -join ', ')
        meters=@($meta.dimensions | ForEach-Object { [Math]::Round($_ / 1000, 3) })
        height=0.006;normal_convention='OpenGL';maps=$result;metadata=$metadata
    }
    $index += $row
    $tempIndex = "$indexPath.partial"
    ConvertTo-Json -InputObject @($index) -Depth 30 | Set-Content -LiteralPath $tempIndex -Encoding utf8
    Move-Item -LiteralPath $tempIndex -Destination $indexPath -Force
    Write-Output "ADDED:$asset | $($row.authors) | $($row.meters -join ' x ') m | $((($result.Values | ForEach-Object {$_.bytes}) | Measure-Object -Sum).Sum) bytes"
}
