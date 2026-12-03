param(
  [Parameter(Mandatory)][string]$ListFile,   # "<order> <apid>" lines, from fs_pages.ps1
  [Parameter(Mandatory)][string]$OutDir,
  [int[]]$Orders,                            # e.g. 52,73,93  or  (140..187)
  [ValidateSet('thumb','full')][string]$Kind = 'thumb',
  [string]$Token                             # required for 'full'; never stored
)
# Download pages of an image group as <OutDir>\<order>.jpg. Skips files that already exist.
# thumb = small preview (works without a session); full = full-resolution image via deepzoom (needs Bearer token).
New-Item -ItemType Directory -Force $OutDir | Out-Null
if ($Kind -eq 'full' -and -not $Token) { throw "Full images need -Token (the fssessionid value)." }
$map = @{}
Get-Content $ListFile | ForEach-Object { $p = $_ -split '\s+'; if ($p.Count -ge 2) { $map[[int]$p[0]] = $p[1] } }
if (-not $Orders) { $Orders = $map.Keys | Sort-Object }
$ok = 0; $skip = 0; $fail = @()
foreach ($o in $Orders) {
  $apid = $map[[int]$o]; if (-not $apid) { $fail += "$o(no apid)"; continue }
  $dest = Join-Path $OutDir "$o.jpg"
  if ((Test-Path $dest) -and (Get-Item $dest).Length -gt 1000) { $skip++; continue }
  if ($Kind -eq 'thumb') {
    $code = & curl.exe -s -o $dest -w '%{http_code}' "https://sg30p0.familysearch.org/service/records/storage/dascloud/das/v2/$apid/thumb_p200.jpg"
  } else {
    $code = & curl.exe -s -o $dest -w '%{http_code}' -H "Authorization: Bearer $Token" "https://sg30p0.familysearch.org/service/records/storage/deepzoomcloud/dz/v1/$apid/dist.jpg"
  }
  if ($code -eq '401') { Remove-Item $dest -ErrorAction SilentlyContinue; "401 Bad or Expired session: ask the user for a fresh fssessionid. Stopped at order $o."; break }
  if ($code -ne '200') { Remove-Item $dest -ErrorAction SilentlyContinue; $fail += "$o($code)"; continue }
  $ok++
}
"downloaded: $ok  skipped(existing): $skip  failed: $($fail.Count) $($fail -join ' ')"
# Full images under ~150 KB are usually blank pages or covers. (Thumbnail sizes, 3-8 KB, don't separate
# blank pages from title pages: use the thsheet contact sheet for that.)
if ($Kind -eq 'full') {
  Get-ChildItem $OutDir -Filter *.jpg | Where-Object { $Orders -contains [int]$_.BaseName -and $_.Length -lt 150000 } |
    ForEach-Object { "small (maybe blank): $($_.BaseName) $([int]($_.Length/1KB)) KB" }
}
