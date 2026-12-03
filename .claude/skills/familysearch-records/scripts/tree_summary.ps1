param([string[]]$Files)
# Summarise FamilySearch tree-search results: one line per person.
foreach ($f in $Files) {
  $j = Get-Content -Raw -Encoding UTF8 $f | ConvertFrom-Json
  "=== $f  (results: $($j.results))"
  foreach ($e in $j.entries) {
    $p = $e.content.gedcomx.persons | Where-Object { $_.id -eq $e.id } | Select-Object -First 1
    if (-not $p) { $p = $e.content.gedcomx.persons[0] }
    $d = $p.display
    "{0} | {1} | b. {2} {3} | d. {4} {5}" -f $e.id, $d.name, $d.birthDate, $d.birthPlace, $d.deathDate, $d.deathPlace
  }
}
