param([Parameter(Mandatory)][string[]]$Files)
# Compact view of FamilySearch record persona JSON files (from /platform/records/personas/<id>):
# title, people with facts and roles, relationships, image ark.
foreach ($File in $Files) {
  $raw = Get-Content -Raw -Encoding UTF8 $File
  $j = $raw | ConvertFrom-Json
  $title = ($j.sourceDescriptions | ForEach-Object { ($_.titles | Select-Object -First 1).value } | Where-Object { $_ } | Select-Object -First 1)
  "=== $File : $title"
  $names = @{}
  foreach ($p in $j.persons) {
    $n = $null
    if ($p.names) { $n = ($p.names | Select-Object -First 1).nameForms | Select-Object -First 1 | ForEach-Object { $_.fullText } }
    $names["#" + $p.id] = $n
    $facts = ($p.facts | ForEach-Object { "{0} {1} {2} {3}" -f (($_.type -split '/')[-1]), $_.date.original, $_.place.original, $_.value }) -join '; '
    $age = ($p.fields | ForEach-Object { $_.values } | Where-Object { $_.labelId -match 'AGE' } | Select-Object -First 1).text
    "  {0} [{1}] age={2} :: {3}" -f $n, (($p.gender.type -split '/')[-1]), $age, $facts
  }
  foreach ($r in $j.relationships) { "  rel {0}: {1} -> {2}" -f (($r.type -split '/')[-1]), $names[$r.person1.resource], $names[$r.person2.resource] }
  "  image: " + ([regex]::Match($raw, 'ark:/61903/3:1:[0-9A-Z-]+')).Value
}
