param([string]$Dir,[int[]]$Pages,[string]$Out,[double]$Y0=0.0,[double]$Y1=0.18,[double]$X0=0.0,[double]$X1=1.0)
# Stack a horizontal strip (fractions) of each page vertically, labelled — cheap way to read headers.
Add-Type -AssemblyName System.Drawing
$tw=1800; $strips=@()
foreach($p in $Pages){ $src=[System.Drawing.Image]::FromFile("$Dir\$p.jpg"); $W=$src.Width;$H=$src.Height
  $r=New-Object System.Drawing.Rectangle([int]($W*$X0),[int]($H*$Y0),[int]($W*($X1-$X0)),[int]($H*($Y1-$Y0)))
  $th=[int]($tw*$r.Height/$r.Width); $b=New-Object System.Drawing.Bitmap($tw,$th); $g=[System.Drawing.Graphics]::FromImage($b)
  $g.DrawImage($src,(New-Object System.Drawing.Rectangle(0,0,$tw,$th)),$r,[System.Drawing.GraphicsUnit]::Pixel)
  $g.DrawString("$p",(New-Object System.Drawing.Font('Arial',34,[System.Drawing.FontStyle]::Bold)),[System.Drawing.Brushes]::Red,4,4); $g.Dispose(); $src.Dispose(); $strips+=$b }
$H=($strips|%{$_.Height}|Measure -Sum).Sum; $s=New-Object System.Drawing.Bitmap($tw,$H); $g=[System.Drawing.Graphics]::FromImage($s); $y=0
foreach($b in $strips){ $g.DrawImage($b,0,$y,$b.Width,$b.Height); $y+=$b.Height; $b.Dispose() }
$s.Save($Out,[System.Drawing.Imaging.ImageFormat]::Jpeg); $g.Dispose(); $s.Dispose(); 'ok'
