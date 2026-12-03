param([string]$Dir,[int[]]$Pages,[string]$OutPrefix,[double]$X0=0.22,[double]$X1=0.50,[double]$Y0=0.14)
# Crop a column (fractions X0..X1, Y0..1) of each spread and place 3 per image side by side.
Add-Type -AssemblyName System.Drawing
$f=New-Object System.Drawing.Font('Arial',36,[System.Drawing.FontStyle]::Bold)
for($i=0;$i -lt $Pages.Count;$i+=3){
  $set=$Pages[$i..([math]::Min($i+2,$Pages.Count-1))]
  $tw=730;$th=1900
  $sheet=New-Object System.Drawing.Bitmap(($tw*$set.Count),$th); $g=[System.Drawing.Graphics]::FromImage($sheet); $g.Clear([System.Drawing.Color]::White)
  $k=0
  foreach($p in $set){ $src=[System.Drawing.Image]::FromFile("$Dir\$p.jpg"); $W=$src.Width;$H=$src.Height
    $r=New-Object System.Drawing.Rectangle([int]($W*$X0),[int]($H*$Y0),[int]($W*($X1-$X0)),[int]($H*(1-$Y0)))
    $g.DrawImage($src,(New-Object System.Drawing.Rectangle(($k*$tw),0,$tw,$th)),$r,[System.Drawing.GraphicsUnit]::Pixel)
    $g.DrawString("$p",$f,[System.Drawing.Brushes]::Red,($k*$tw+5),5); $src.Dispose(); $k++ }
  $sheet.Save("${OutPrefix}_$($set[0]).png"); $g.Dispose(); $sheet.Dispose() }
'ok'
