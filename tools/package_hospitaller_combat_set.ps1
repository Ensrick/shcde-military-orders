param([int]$FrameCount = 128)

$ErrorActionPreference = 'Stop'
$out = Join-Path (Split-Path $PSScriptRoot -Parent) 'out/hospitaller-trial'
$magick = 'C:\Program Files\ImageMagick-7.1.2-Q16-HDRI\magick.exe'
$clips = @(Get-Content -LiteralPath (Join-Path $out 'combat-recovery-manifest.json') -Raw | ConvertFrom-Json)
foreach ($view in @('threequarter', 'side')) {
    for ($frame = 1; $frame -le $FrameCount; $frame++) {
        $number = '{0:d3}' -f $frame
        $arguments = @('montage', '-font', 'Arial', '-pointsize', '18', '-fill', 'white', '-background', '#222222')
        foreach ($clip in $clips) {
            $path = Join-Path $out "$($clip.output)-$view-$number.png"
            if (-not (Test-Path -LiteralPath $path)) { throw "Missing $path" }
            $arguments += @('-label', $clip.label.Replace('-', ' '), $path)
        }
        $arguments += @('-tile', '3x2', '-thumbnail', '384x384', '-geometry', '+3+3', (Join-Path $out "combat-set-$view-$number.png"))
        & $magick @arguments
        if ($LASTEXITCODE -ne 0) { throw "Montage failed at $view $frame" }
    }
    $frames = @(1..$FrameCount | ForEach-Object { Join-Path $out ('combat-set-' + $view + '-{0:d3}.png' -f $_) })
    $target = Join-Path $HOME "Downloads/Hospitaller_Combat_Ready_Returns_${view}_v1.gif"
    & $magick -delay 4 -loop 0 @frames -layers Optimize $target
    if ($LASTEXITCODE -ne 0) { throw "GIF failed for $view" }
    $count = @(& $magick identify -format '%s\n' $target).Count
    if ($count -ne $FrameCount) { throw "Expected $FrameCount GIF frames, got $count" }
    Get-Item -LiteralPath $target | Select-Object FullName, Length
}
