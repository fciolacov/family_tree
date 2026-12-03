param([string]$Path)
# Lists child folders (title + waypoint id) and image count of a FamilySearch waypoint JSON response.
$j = Get-Content -Raw -Encoding UTF8 $Path | ConvertFrom-Json
$self = $j.sourceDescriptions[0].about
$imgs = 0
foreach ($sd in $j.sourceDescriptions) {
  $a = [string]$sd.about
  if ($a -match 'ark:/61903/') { $imgs++; continue }
  if ($a -notmatch '/waypoints/([^?]+)') { continue }
  $id = $Matches[1]
  if ($a -eq $self) { continue }
  $t = ($sd.titles | Where-Object { $_.lang -eq 'en' } | Select-Object -First 1).value
  if (-not $t) { $t = ($sd.titles | Select-Object -First 1).value }
  "{0}`t{1}" -f $id, $t
}
"images: $imgs"
