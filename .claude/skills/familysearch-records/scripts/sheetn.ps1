param([string]$Dir,[int]$From,[int]$To,[string]$Out)
# Contact sheet of numbered pages $From..$To in $Dir (files named <n>.jpg), 8 per row.
Add-Type -AssemblyName System.Drawing
$files=@(); for($n=$From;$n -le $To;$n++){ $p="$Dir\$n.jpg"; if(Test-Path $p){ $files+=$p } }
$w=400;$h=320;$cols=8;$rows=[math]::Ceiling($files.Count/$cols)
$sheet=New-Object System.Drawing.Bitmap(($w*$cols),($h*$rows)); $g=[System.Drawing.Graphics]::FromImage($sheet); $g.Clear([System.Drawing.Color]::White)
$f=New-Object System.Drawing.Font('Arial',26,[System.Drawing.FontStyle]::Bold); $k=0
foreach($p in $files){ $im=[System.Drawing.Image]::FromFile($p); $x=($k%$cols)*$w; $y=[math]::Floor($k/$cols)*$h; $g.DrawImage($im,$x,$y,$w,$h); $g.DrawString([IO.Path]::GetFileNameWithoutExtension($p),$f,[System.Drawing.Brushes]::Red,$x+4,$y+4); $im.Dispose(); $k++ }
$sheet.Save($Out); $g.Dispose(); $sheet.Dispose(); "files: $($files.Count)"
