param([string]$Prefix = 'hospitaller-overhead-body-led-v2', [int]$FrameCount = 128)

$ErrorActionPreference = 'Stop'
$out = Join-Path (Split-Path $PSScriptRoot -Parent) 'out/hospitaller-trial'
$magick = 'C:\Program Files\ImageMagick-7.1.2-Q16-HDRI\magick.exe'
$views = @('front','threequarter','side','rear-threequarter')
$version = [regex]::Match($Prefix, '-(v\d+)$').Groups[1].Value
if (-not $version) { throw 'Expected a versioned prefix' }
foreach ($view in $views) {
    $frames = @(Get-ChildItem -LiteralPath $out -Filter "$Prefix-$view-???.png")
    if ($frames.Count -ne $FrameCount) { throw "Missing $view frames: $($frames.Count)/$FrameCount" }
}
$closeFrames = @(1..$FrameCount | ForEach-Object { Join-Path $out ("$Prefix-threequarter-" + ('{0:d3}' -f $_) + '.png') })
$closeTarget = Join-Path $HOME "Downloads/Hospitaller_Overhead_BodyLed_REVIEW_$version.gif"
& $magick -delay 4 -loop 0 @closeFrames -crop '660x640+30+40' +repage -layers Optimize $closeTarget
if ($LASTEXITCODE -ne 0) { throw 'Close preview packaging failed' }
for ($frame = 1; $frame -le $FrameCount; $frame++) {
    $number = '{0:d3}' -f $frame
    $arguments = @('montage','-font','Arial','-pointsize','17','-fill','white','-background','#222222')
    foreach ($view in $views) {
        $arguments += @('-label', $view.Replace('-',' '), (Join-Path $out "$Prefix-$view-$number.png"))
    }
    $arguments += @('-tile','2x2','-thumbnail','440x440','-geometry','+2+2', (Join-Path $out "$Prefix-multiview-$number.png"))
    & $magick @arguments
    if ($LASTEXITCODE -ne 0) { throw "Multi-angle frame failed at $number" }
}
$gridFrames = @(1..$FrameCount | ForEach-Object { Join-Path $out ("$Prefix-multiview-" + ('{0:d3}' -f $_) + '.png') })
$gridTarget = Join-Path $HOME "Downloads/Hospitaller_Overhead_BodyLed_REVIEW_MultiAngle_$version.gif"
& $magick -delay 4 -loop 0 @gridFrames -layers Optimize $gridTarget
if ($LASTEXITCODE -ne 0) { throw 'Multi-angle GIF packaging failed' }
foreach ($path in @($closeTarget,$gridTarget)) {
    $count = @(& $magick identify -format '%s\n' $path).Count
    if ($count -ne $FrameCount) { throw "Unexpected GIF frame count: $count" }
    Get-Item -LiteralPath $path | Select-Object FullName,Length
}
