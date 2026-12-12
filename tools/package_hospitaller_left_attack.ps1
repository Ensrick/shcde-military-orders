param([string]$Prefix = 'hospitaller-left-palm-attack-v7', [string]$Name = 'Hospitaller_Left_Diagonal_Attack', [int]$FrameCount = 96)

$ErrorActionPreference = 'Stop'
$out = Join-Path (Split-Path $PSScriptRoot -Parent) 'out/hospitaller-trial'
$magick = 'C:\Program Files\ImageMagick-7.1.2-Q16-HDRI\magick.exe'
$views = @('front', 'threequarter', 'side', 'left-threequarter', 'rear-threequarter')
$version = [regex]::Match($Prefix, '-(v\d+)$').Groups[1].Value
if (-not $version) { throw 'The packaged scene prefix must end with a version such as v5' }
foreach ($view in $views) {
    $frames = @(Get-ChildItem -LiteralPath $out -Filter "$Prefix-$view-???.png" | Sort-Object Name)
    if ($frames.Count -ne $FrameCount) { throw "Expected $FrameCount frames for $view, got $($frames.Count)" }
    & $magick -delay 4 -loop 0 @($frames.FullName) -crop '660x640+30+40' +repage -resize '825x800' -layers Optimize (Join-Path $out "$Prefix-$view-close.gif")
    if ($LASTEXITCODE -ne 0) { throw "GIF packaging failed for $view" }
}

for ($frame = 1; $frame -le $FrameCount; $frame++) {
    $number = '{0:d3}' -f $frame
    $images = @('front', 'threequarter', 'side', 'rear-threequarter') | ForEach-Object { Join-Path $out "$Prefix-$_-$number.png" }
    & $magick montage @images -tile 2x2 -thumbnail 440x440 -geometry +2+2 (Join-Path $out "$Prefix-multiview-$number.png")
    if ($LASTEXITCODE -ne 0) { throw "Multi-angle contact failed at $number" }
}
$contacts = @(Get-ChildItem -LiteralPath $out -Filter "$Prefix-multiview-???.png" | Sort-Object Name)
& $magick -delay 4 -loop 0 @($contacts.FullName) -layers Optimize (Join-Path $out "$Prefix-multiview.gif")
if ($LASTEXITCODE -ne 0) { throw 'Multi-angle GIF packaging failed' }
$downloads = Join-Path $HOME 'Downloads'
Copy-Item -LiteralPath (Join-Path $out "$Prefix-threequarter-close.gif") -Destination (Join-Path $downloads "${Name}_$version.gif")
Copy-Item -LiteralPath (Join-Path $out "$Prefix-multiview.gif") -Destination (Join-Path $downloads "${Name}_MultiAngle_$version.gif")
Get-Item -LiteralPath (Join-Path $downloads "${Name}_$version.gif"), (Join-Path $downloads "${Name}_MultiAngle_$version.gif") | Select-Object FullName, Length
