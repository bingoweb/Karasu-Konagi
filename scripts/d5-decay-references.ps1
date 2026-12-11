$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
Set-Location (Split-Path $PSScriptRoot -Parent)
$dir='uretim/referans/D5'
$null=New-Item -ItemType Directory -Force $dir
$headers=@{'User-Agent'='KarasuKonagiReference/1.0 (architectural reference research)'}
$files=[ordered]@{
    'malatya-2123.jpg'='Malatya old house 2123.jpg'
    'malatya-2124.jpg'='Malatya old house 2124.jpg'
    'malatya-2007.jpg'='Malatya old houses 2007.jpg'
    'malatya-2009.jpg'='Malatya old houses 2009.jpg'
    'konya-01.jpg'='Konya - Yıkık Ev 01.jpg'
    'konya-02.jpg'='Konya - Yıkık Ev 02.jpg'
    'yayci.jpg'='Yaycı köyü yıkık ev - panoramio.jpg'
    'abandoned-wood-interior.jpg'='Abandoned house Leppävaara interior.JPG'
    'water-flaking-render.jpg'='A water damaged public house wall in Broadstairs Kent England.jpg'
    'water-efflorescence.jpg'='Venecia, paredes (1984) 01.jpg'
    'gaziantep-derelict.jpg'='Derelict Mansion in Old City - Gaziantep (Antep) - Turkey (5768417655).jpg'
    'abandoned-interior.jpg'='Abandoned House Interior - panoramio.jpg'
}
$query='https://commons.wikimedia.org/w/api.php?action=query&format=json&prop=imageinfo&iiprop=url%7Cextmetadata%7Csize&iiextmetadatafilter=Artist%7CLicenseShortName%7CLicenseUrl%7CImageDescription&iiurlwidth=1600&titles='+[uri]::EscapeDataString((($files.Values|ForEach-Object{'File:'+$_})-join '|'))
$answer=Invoke-RestMethod $query -Headers $headers -TimeoutSec 40
$rows=@()
foreach($key in $files.Keys){
    $page=@($answer.query.pages.PSObject.Properties.Value|Where-Object title -eq ('File:'+$files[$key]))
    if($page.Count -ne 1){throw "Missing reference metadata: $key"}
    $info=$page[0].imageinfo[0]
    $meta=$info.extmetadata
    $license=[string]$meta.LicenseShortName.value
    if($license -notmatch '^(CC BY(-SA)? [234]\.0|CC0|Public domain)$'){throw "Unexpected photo license: $key $license"}
    $src=if($info.thumburl){$info.thumburl}else{$info.url}
    $uri=[uri]$src
    if($uri.Scheme -ne 'https' -or $uri.Host -notin @('upload.wikimedia.org','thumb.wikimedia.org')){throw "Unexpected reference host: $uri"}
    $path="$dir/$key"
    if(-not(Test-Path -LiteralPath $path)){
        Invoke-WebRequest -Uri $uri -Headers $headers -OutFile "$path.partial" -TimeoutSec 60
        Move-Item -LiteralPath "$path.partial" -Destination $path
    }
    $artist=[Net.WebUtility]::HtmlDecode([regex]::Replace([string]$meta.Artist.value,'<[^>]+>','')).Trim()
    $row=[ordered]@{file=$key;source=$info.descriptionurl;author=$artist;license=$license;license_url=$meta.LicenseUrl.value;url=$src;bytes=(Get-Item -LiteralPath $path).Length;sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant();usage='Reference only; never included in website or export'}
    $rows+=$row
    "REF:$key | $license | $artist | $($row.bytes) bytes"
}
# Reuse licensed local files without downloading them again.
foreach($key in 'harput-82084.jpg','sefik-1146.jpg','sefik-1165-stone.jpg'){
    $source="uretim/referans/K4/$key"
    if(-not(Test-Path -LiteralPath $source)){throw "Previously licensed reference missing: $source"}
    $path="$dir/$key"
    if(-not(Test-Path -LiteralPath $path)){Copy-Item -LiteralPath $source -Destination $path}
    $hash=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
    if($hash -ne (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash){throw "Local reference mismatch: $key"}
    $rows+=[ordered]@{file=$key;source=$source;license='CC BY-SA 4.0';sha256=$hash.ToLowerInvariant();bytes=(Get-Item -LiteralPath $path).Length;usage='Previously catalogued in KAYNAKLAR; reference only'}
    "REUSED:$key"
}
ConvertTo-Json -InputObject @($rows) -Depth 10|Set-Content -LiteralPath "$dir/index.json" -Encoding utf8
"TOTAL:$($rows.Count) photographs"
