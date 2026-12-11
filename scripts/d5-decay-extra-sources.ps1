param(
    [Parameter(Mandatory)][ValidateSet('AmbientCG','PolyHavenModel')][string]$Provider,
    [Parameter(Mandatory)][string[]]$Id
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
Set-Location (Split-Path $PSScriptRoot -Parent)

function Get-FileRecord([string]$Path,[string]$Url) {
    [ordered]@{path=$Path.Replace('\','/');bytes=(Get-Item -LiteralPath $Path).Length;sha256=(Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant();source_url=$Url}
}
function Save-Index([string]$Path,[object[]]$Rows) {
    $tmp="$Path.partial"
    ConvertTo-Json -InputObject @($Rows) -Depth 30 | Set-Content -LiteralPath $tmp -Encoding utf8
    Move-Item -LiteralPath $tmp -Destination $Path -Force
}
function Get-Verified([object]$Entry,[string]$Path) {
    $url=[uri]$Entry.url
    if ($url.Scheme -ne 'https' -or $url.Host -ne 'dl.polyhaven.org' -or -not $Entry.md5 -or -not $Entry.size) {throw "Invalid provider metadata: $Path"}
    if (-not (Test-Path -LiteralPath $Path)) {
        $null=New-Item -ItemType Directory -Force -Path (Split-Path $Path -Parent)
        $tmp="$Path.partial"
        Invoke-WebRequest -Uri $url -OutFile $tmp -TimeoutSec 90
        if ((Get-Item -LiteralPath $tmp).Length -ne $Entry.size -or (Get-FileHash -LiteralPath $tmp -Algorithm MD5).Hash -ne $Entry.md5) {
            Remove-Item -LiteralPath $tmp
            throw "Source checksum mismatch: $Path"
        }
        Move-Item -LiteralPath $tmp -Destination $Path
    }
    if ((Get-Item -LiteralPath $Path).Length -ne $Entry.size -or (Get-FileHash -LiteralPath $Path -Algorithm MD5).Hash -ne $Entry.md5) {throw "Existing source mismatch: $Path"}
    $record=Get-FileRecord $Path $Entry.url
    $record.source_md5=$Entry.md5
    return $record
}
if ($Provider -eq 'PolyHavenModel') {
    $indexPath='kaynak/model-index.json'
    $index=@(Get-Content -Raw -LiteralPath $indexPath | ConvertFrom-Json -AsHashtable)
    foreach ($asset in $Id) {
        if ($asset -notmatch '^[a-z0-9_]+$') {throw "Invalid ID: $asset"}
        if ($index.id -contains $asset) {"EXISTS:$asset";continue}
        $meta=Invoke-RestMethod "https://api.polyhaven.com/info/$asset" -TimeoutSec 30
        $files=Invoke-RestMethod "https://api.polyhaven.com/files/$asset" -TimeoutSec 30
        $entry=$files.blend.'2k'.blend
        if ($meta.type -ne 2 -or -not $entry) {throw "No official 2K Blender model: $asset"}
        $dir="kaynak/models/$asset"
        $records=@(Get-Verified $entry "$dir/$($asset)_2k.blend")
        foreach ($dependency in $entry.include.PSObject.Properties) {
            if ($dependency.Name -notmatch '^textures/[A-Za-z0-9_.-]+$') {throw "Unexpected dependency path: $($dependency.Name)"}
            $records+=Get-Verified $dependency.Value "$dir/$($dependency.Name)"
        }
        [ordered]@{info=$meta;files=$files;source="https://polyhaven.com/a/$asset";license='CC0'} | ConvertTo-Json -Depth 30 | Set-Content -LiteralPath "$dir/source.json" -Encoding utf8
        $index += [ordered]@{id=$asset;name=$meta.name;authors=($meta.authors.PSObject.Properties.Name -join ', ');provider='polyhaven';license='CC0';source="https://polyhaven.com/a/$asset";usage='D5: reference/candidate, regional and visual review required';files=$records;metadata="$dir/source.json"}
        Save-Index $indexPath $index
        "ADDED:$asset | $($meta.authors.PSObject.Properties.Name -join ', ') | $($records.Count) files | $(($records|ForEach-Object {$_.bytes}|Measure-Object -Sum).Sum) bytes"
    }
    return
}
$indexPath='kaynak/material-index.json'
$index=@(Get-Content -Raw -LiteralPath $indexPath|ConvertFrom-Json -AsHashtable)
$mapNames=[ordered]@{base='Color';normal='NormalGL';roughness='Roughness';height='Displacement';ao='AmbientOcclusion';opacity='Opacity';metalness='Metalness'}
foreach ($asset in $Id) {
    if ($asset -notmatch '^[A-Za-z0-9]+$') {throw "Invalid ID: $asset"}
    if ($index.asset -contains $asset) {"EXISTS:$asset";continue}
    $answer=Invoke-RestMethod "https://ambientcg.com/api/v2/full_json?id=$asset&include=downloadData" -TimeoutSec 30
    $meta=$answer.foundAssets|Where-Object assetId -eq $asset|Select-Object -First 1
    $entry=$meta.downloadFolders.default.downloadFiletypeCategories.zip.downloads|Where-Object attribute -eq '2K-JPG'|Select-Object -First 1
    if (-not $entry -or $entry.fileName -ne "$($asset)_2K-JPG.zip") {throw "No official archive: $asset"}
    $url=[uri]$entry.fullDownloadPath
    if ($url.Scheme -ne 'https' -or $url.Host -ne 'ambientcg.com') {throw "Unexpected provider: $url"}
    $idName=([regex]::Replace($asset,'(?<=[A-Za-z])(?=\d)','_')).ToLowerInvariant()
    $dir="kaynak/materials/$idName"
    $null=New-Item -ItemType Directory -Force -Path $dir
    $archive="$dir/$($entry.fileName)"
    if (-not (Test-Path -LiteralPath $archive)) {
        $tmp="$archive.partial"
        Invoke-WebRequest -Uri $url -OutFile $tmp -TimeoutSec 90
        if ((Get-Item -LiteralPath $tmp).Length -ne $entry.size) {Remove-Item -LiteralPath $tmp;throw "Source archive size mismatch: $asset"}
        Move-Item -LiteralPath $tmp -Destination $archive
    }
    if ((Get-Item -LiteralPath $archive).Length -ne $entry.size) {throw "Existing archive size mismatch: $asset"}
    $result=[ordered]@{}
    $zip=[IO.Compression.ZipFile]::OpenRead((Join-Path (Get-Location) $archive))
    try {
        foreach($key in $mapNames.Keys) {
            $name="$($asset)_2K-JPG_$($mapNames[$key])"
            $members=@($zip.Entries|Where-Object {$_.FullName -match ('^'+[regex]::Escape($name)+'\.(jpg|png)$')})
            if ($members.Count -gt 1) {throw "Duplicate map: $name"}
            if (-not $members.Count) {continue}
            $member=$members[0]
            $path="$dir/$($member.Name)"
            [IO.Compression.ZipFileExtensions]::ExtractToFile($member,(Join-Path (Get-Location) $path),$true)
            if ((Get-Item -LiteralPath $path).Length -ne $member.Length) {throw "Extracted size mismatch: $path"}
            $result[$key]=Get-FileRecord $path $entry.fullDownloadPath
        }
    } finally {$zip.Dispose()}
    if (-not $result.base -or -not $result.normal -or -not $result.roughness) {throw "Missing base, normal or roughness: $asset"}
    $known=$meta.dimensionX -gt 0 -and $meta.dimensionY -gt 0
    $meters=if($known){@(($meta.dimensionX/100),($meta.dimensionY/100))}else{@(1.0,1.0)}
    [ordered]@{info=$meta;source="https://ambientcg.com/a/$asset";license='CC0'} | ConvertTo-Json -Depth 30 | Set-Content -LiteralPath "$dir/source.json" -Encoding utf8
    $row=[ordered]@{id=$idName;provider='ambientcg';asset=$asset;source="https://ambientcg.com/a/$asset";license='CC0';usage='D5: physical decay candidate';type='surface';resolution='2k';name=$meta.displayName;authors='ambientCG';meters=@($meters);height=0.006;normal_convention='OpenGL';maps=$result;archive=$entry.fileName;archive_sha256=(Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant();metadata="$dir/source.json";meters_verified=[bool]$known;source_type=$meta.dataType}
    $index += $row
    Save-Index $indexPath $index
    "ADDED:$asset | $($meta.dataType) | $($result.Count) maps | $($entry.size) archive bytes | meters_verified=$known"
}
