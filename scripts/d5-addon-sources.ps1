# Archive exact reviewed Blender Extensions packages; do not install them.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
Set-Location (Split-Path $PSScriptRoot -Parent)
$directory = 'kaynak/archives/blender-extensions'
$null = New-Item -ItemType Directory -Force $directory
$pins = @(
    @{slug='ucupaint';version='3.0.2';sha256='0f3d42b857c364a9d5559b9a3a9dc7b371cb11db9ef141ba3fabf957d9c68eb2';min='4.2.0'}
    @{slug='simple-deform-helper';version='2.7.58';sha256='a261cf78d7b59c2e82bc4460bdaf43a79f4c2bbdd5d55356d0410d752dd6b422';min='5.0.0'}
    @{slug='placehelper';version='2.0.0';sha256='b716a8028e846db794aff472e96b475f2593082b898355a46502d3cc03013544';min='4.2.0'}
    @{slug='sapling-tree-gen';version='1.2.1';sha256='9509d64393efdf3355c44e071afe67d8dbeb4f5053c87290e5ee0002c9b0c682';min='5.2.0'}
    @{slug='ivygen';version='0.1.5';sha256='7e60967a11cabacb9bca0128e65dcfb96cec8794a934bc7dc2e353ae720cff98';min='4.2.0'}
    @{slug='texel-density-checker';version='2026.1.1';sha256='ca5554ec5c08a830c344ddc08a4c4f8f2e619178ac05ef582ea0293ab540308d';min='4.2.0'}
    @{slug='h-style-rbd-nodes';version='1.0.2';sha256='c3531dddde2f114a460d7326db49f1ed2b21a366711d75e4995f0ee5f2df0e88';min='5.2.0'}
)
$records = @()
foreach ($p in $pins) {
    $file = "add-on-$($p.slug)-v$($p.version).zip"
    $url = "https://extensions.blender.org/download/sha256:$($p.sha256)/$($file)?repository=%2Fapi%2Fv1%2Fextensions%2F&blender_version_min=$($p.min)"
    $path = "$directory/$file"
    if (-not (Test-Path -LiteralPath $path)) {
        $tmp = "$path.partial"
        Invoke-WebRequest -Uri $url -OutFile $tmp -TimeoutSec 90
        if ((Get-FileHash -LiteralPath $tmp -Algorithm SHA256).Hash -ne $p.sha256) {
            Remove-Item -LiteralPath $tmp
            throw "Official extension checksum mismatch: $($p.slug)"
        }
        Move-Item -LiteralPath $tmp -Destination $path
    }
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $p.sha256) { throw "Existing extension checksum mismatch: $path" }
    # Python zipfile handles the official LZMA-compressed IvyGen package as
    # well as Deflate. Read only the manifest; never execute extension code.
    $lines = & uv run python -c 'import sys, zipfile; z = zipfile.ZipFile(sys.argv[1]); names = [n for n in z.namelist() if n.rsplit("/", 1)[-1] == "blender_manifest.toml"]; assert len(names) == 1, names; print(z.read(names[0]).decode("utf-8"))' $path
    if ($LASTEXITCODE -ne 0) { throw "Cannot read official manifest: $path" }
    $toml = $lines -join [Environment]::NewLine
    if ($toml -notmatch ('(?m)^\s*version\s*=\s*"' + [regex]::Escape($p.version) + '"') -or $toml -notmatch 'SPDX:GPL-[23]\.0-or-later' -or $toml -notmatch ('(?m)^\s*blender_version_min\s*=\s*"' + [regex]::Escape($p.min) + '"')) {
        throw "Unexpected manifest version, license or compatibility: $path"
    }
    $license = [regex]::Match($toml, 'SPDX:GPL-[23]\.0-or-later').Value
    $records += [ordered]@{slug=$p.slug;version=$p.version;source="https://extensions.blender.org/add-ons/$($p.slug)/";source_url=$url;path=$path;sha256=$p.sha256;bytes=(Get-Item -LiteralPath $path).Length;license=$license;blender_version_min=$p.min;installed=$false;manifest=$toml}
    Write-Output "VERIFIED:$($p.slug) $($p.version) $license min=$($p.min) bytes=$((Get-Item -LiteralPath $path).Length)"
}
ConvertTo-Json -InputObject @($records) -Depth 6 | Set-Content -LiteralPath "$directory/d5-addons-index.json" -Encoding utf8
Write-Output "ARCHIVED:$($records.Count); no installation or execution"
