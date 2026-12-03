param([Parameter(Mandatory)][string]$FamiliesJson,[string]$SourcesJson)
# Print a Family Tree person's family (from /platform/tree/persons/<id>/families) and, optionally, attached sources
# (from /platform/tree/persons/<id>/sources).
$f = Get-Content -Raw -Encoding UTF8 $FamiliesJson | ConvertFrom-Json
"=== PERSONS"
foreach ($p in $f.persons) {
  $d = $p.display
  "{0} | {1} | {2} | b. {3} {4} | d. {5} {6}" -f $p.id, $d.name, $d.gender, $d.birthDate, $d.birthPlace, $d.deathDate, $d.deathPlace
  foreach ($fact in $p.facts) { "     fact: {0} {1} {2}" -f (($fact.type -split '/')[-1]), $fact.date.original, $fact.place.original }
}
"=== RELATIONSHIPS"
foreach ($r in $f.relationships) { "{0}: {1} - {2}" -f (($r.type -split '/')[-1]), $r.person1.resourceId, $r.person2.resourceId }
foreach ($r in $f.childAndParentsRelationships) { "child {0} of father {1} / mother {2}" -f $r.child.resourceId, $r.parent1.resourceId, $r.parent2.resourceId }
if ($SourcesJson) {
  $s = Get-Content -Raw -Encoding UTF8 $SourcesJson | ConvertFrom-Json
  "=== SOURCES"
  foreach ($sd in $s.sourceDescriptions) { "- {0} | {1}" -f ($sd.titles | Select-Object -First 1).value, $sd.about }
}
