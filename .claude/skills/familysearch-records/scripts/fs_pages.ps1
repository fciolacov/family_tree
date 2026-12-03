param([Parameter(Mandatory)][string]$GroupId,[Parameter(Mandatory)][string]$OutDir,[string]$Token)
# Fetch the page list of a FamilySearch image group (TH-... id) and save "<order> <apid>" lines to <OutDir>\<GroupId>.txt.
# The token is only used for this request and is never written anywhere.
New-Item -ItemType Directory -Force $OutDir | Out-Null
$url = "https://sg30p0.familysearch.org/service/records/storage/dascloud/das/v2/$GroupId/children"
$hdr = @(); if ($Token) { $hdr = @('-H', "Authorization: Bearer $Token") }
$xml = & curl.exe -s @hdr $url
if (-not $xml) { throw "Empty response for $GroupId" }
$rows = foreach ($m in [regex]::Matches($xml, '<[^>]*\bapid="[^"]*"[^>]*>')) {
  $tag = $m.Value
  $a = [regex]::Match($tag, 'apid="([^"]*)"').Groups[1].Value
  $o = [regex]::Match($tag, 'order="([0-9]+)"').Groups[1].Value
  if ($a -and $o) { [pscustomobject]@{Order=[int]$o; Apid=$a} }
}
if (-not $rows) { "No pages parsed. Response starts with:"; $xml.Substring(0,[math]::Min(300,$xml.Length)); exit 1 }
$out = Join-Path $OutDir "$GroupId.txt"
$rows | Sort-Object Order | ForEach-Object { "$($_.Order) $($_.Apid)" } | Set-Content -Encoding ascii $out
"pages: $($rows.Count) -> $out"
