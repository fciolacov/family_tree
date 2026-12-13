# New-Tiles.ps1 - cuts an image into Cols x Rows overlapping JPEG tiles (6% overlap), column by column.
# Dot-source it and call:  New-Tiles <file> <cols> <rows> <outDir>   -> returns the tile paths in reading order.
# Run directly to tile several files:  & .\tools\index\New-Tiles.ps1 -Files a.jpg,b.jpg -OutDir D:\x -Cols 2 -Rows 2
param([string[]]$Files, [string]$OutDir, [int]$Cols = 2, [int]$Rows = 2)
Add-Type -AssemblyName System.Drawing

function New-Tiles([string]$File, [int]$Cols, [int]$Rows, [string]$OutDir) {
    if ($Cols * $Rows -le 1) { return , @($File) }
    New-Item -ItemType Directory -Force $OutDir | Out-Null
    $img = [Drawing.Image]::FromFile($File)
    try {
        $codec = [Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' }
        $ep = New-Object Drawing.Imaging.EncoderParameters(1)
        $ep.Param[0] = New-Object Drawing.Imaging.EncoderParameter([Drawing.Imaging.Encoder]::Quality, [long]90)
        $tw = $img.Width / $Cols; $th = $img.Height / $Rows; $ox = $tw * 0.06; $oy = $th * 0.06
        $paths = @()
        for ($c = 0; $c -lt $Cols; $c++) {
            for ($r = 0; $r -lt $Rows; $r++) {
                $x0 = [int][Math]::Max(0, $c * $tw - $ox); $x1 = [int][Math]::Min($img.Width, ($c + 1) * $tw + $ox)
                $y0 = [int][Math]::Max(0, $r * $th - $oy); $y1 = [int][Math]::Min($img.Height, ($r + 1) * $th + $oy)
                $p = Join-Path $OutDir ("{0}_c{1}r{2}.jpg" -f [IO.Path]::GetFileNameWithoutExtension($File), $c, $r)
                if (-not (Test-Path $p)) {
                    $bmp = New-Object Drawing.Bitmap(($x1 - $x0), ($y1 - $y0))
                    $g = [Drawing.Graphics]::FromImage($bmp)
                    $g.DrawImage($img, (New-Object Drawing.Rectangle(0, 0, ($x1 - $x0), ($y1 - $y0))), (New-Object Drawing.Rectangle($x0, $y0, ($x1 - $x0), ($y1 - $y0))), [Drawing.GraphicsUnit]::Pixel)
                    $g.Dispose()
                    $bmp.Save($p, $codec, $ep); $bmp.Dispose()
                }
                $paths += $p
            }
        }
        return , $paths
    } finally { $img.Dispose() }
}

if ($Files) { foreach ($f in $Files) { New-Tiles $f $Cols $Rows $OutDir | Out-Null; "tiled $f" } }
