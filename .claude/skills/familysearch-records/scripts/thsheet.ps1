param([string]$Dir,[string]$Out,[int]$Cols=20)
# Contact sheet of numbered thumbnails <n>.jpg in $Dir, small cells, labelled.
Add-Type -AssemblyName System.Drawing
$files=Get-ChildItem "$Dir\*.jpg" | Where-Object {$_.Length -gt 1000} | Sort-Object {[int]$_.BaseName}
$w=150;$h=120;$rows=[math]::Ceiling($files.Count/$Cols)
$sheet=New-Object System.Drawing.Bitmap(($w*$Cols),($h*$rows)); $g=[System.Drawing.Graphics]::FromImage($sheet); $g.Clear([System.Drawing.Color]::White)
$f=New-Object System.Drawing.Font('Arial',14,[System.Drawing.FontStyle]::Bold); $k=0
foreach($fi in $files){ try{ $im=[System.Drawing.Image]::FromFile($fi.FullName); $x=($k%$Cols)*$w; $y=[math]::Floor($k/$Cols)*$h; $g.DrawImage($im,$x,$y,$w-2,$h-2); $im.Dispose() }catch{}; $g.DrawString($fi.BaseName,$f,[System.Drawing.Brushes]::Red,$x+2,$y+2); $k++ }
$sheet.Save($Out,[System.Drawing.Imaging.ImageFormat]::Jpeg); $g.Dispose(); $sheet.Dispose(); "files: $($files.Count)"
