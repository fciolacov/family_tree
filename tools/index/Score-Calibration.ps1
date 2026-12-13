<#
.SYNOPSIS
  Scores index JSONL files against tools\index\calibration\truth.json.
.EXAMPLE
  & .\tools\index\Score-Calibration.ps1 -Files D:\Claude\index\calib\*.jsonl
#>
param(
    [Parameter(Mandatory)] [string[]]$Files,
    [string]$Truth = (Join-Path $PSScriptRoot 'calibration\truth.json'),
    [string]$HitsOut                                    # optional CSV of surname hits on unknown pages, to check by eye
)
$ErrorActionPreference = 'Stop'
$utf8 = New-Object Text.UTF8Encoding($false)
$TruthData = [IO.File]::ReadAllText($Truth, $utf8) | ConvertFrom-Json

# all index lines, grouped by configuration
$rows = foreach ($f in (Get-ChildItem $Files)) {
    foreach ($l in [IO.File]::ReadAllLines($f.FullName, $utf8)) { if ($l.Trim()) { $l | ConvertFrom-Json } }
}
function Get-Persons($rec) { foreach ($e in @($rec.result.entries)) { foreach ($p in @($e.persons)) { $p } } }
function Test-Given($p, $prefixes) {
    $g = ("$($p.given_latin)").ToLower() -replace '[^a-z]', ''
    foreach ($x in $prefixes) { if ($g.StartsWith($x)) { return $true } }
    return $false
}

$hits = @()
$report = foreach ($grp in ($rows | Where-Object { $_.ok } | Group-Object config)) {
    $cfg = $grp.Name
    $byKey = @{}; foreach ($r in $grp.Group) { $byKey["$($r.source)|$($r.scan)"] = $r }
    $out = [ordered]@{ config = $cfg; model_version = ($grp.Group | Select-Object -First 1).model_version }

    # Golitsa: entry counts, named people, false surname hits
    $g = $TruthData.sets | Where-Object { $_.id -eq 'golitsa1887' }
    $exact = 0; $absErr = 0; $nPages = 0; $phantom = 0; $fp = 0
    foreach ($pg in $g.pages) {
        $r = $byKey["$($g.source)|$pg"]; if (-not $r) { continue }
        $nPages++
        $want = [int]$g.entry_counts.$pg; $got = @($r.result.entries).Count
        if ($want -eq $got) { $exact++ }
        $absErr += [Math]::Abs($want - $got)
        if ($want -eq 0) { $phantom += $got }
        foreach ($p in (Get-Persons $r)) { if ("$($p.surname_latin) $($p.as_written)" -match $g.absent_surname_regex) { $fp++ } }
    }
    $pf = 0; $pn = 0
    foreach ($tp in $g.persons) {
        $r = $byKey["$($g.source)|$($tp.page)"]; if (-not $r) { continue }
        $pn++
        if (Get-Persons $r | Where-Object { $_.role -eq $tp.role -and (Test-Given $_ $tp.given) }) { $pf++ }
    }
    $out.golitsa_pages = $nPages
    $out.entry_count_exact = "$exact/$nPages"
    $out.entry_count_abs_err = $absErr
    $out.phantom_entries_blank_page = $phantom
    $out.golitsa_named_found = "$pf/$pn"
    $out.false_surname_hits = $fp

    # Glavan 1912: known Cholak people found, plus hits on other pages
    $v = $TruthData.sets | Where-Object { $_.id -eq 'glavan1912' }
    $known = @($v.persons | ForEach-Object { $_.page } | Select-Object -Unique)
    $vf = 0; $vn = 0; $confOk = @()
    foreach ($tp in $v.persons) {
        $r = $byKey["$($v.source)|$($tp.page)"]; if (-not $r) { continue }
        $vn++
        $m = Get-Persons $r | Where-Object { "$($_.surname_latin) $($_.as_written)" -match $v.surname_regex -and (Test-Given $_ $tp.given) }
        if ($m) { $vf++; $confOk += ($m | Select-Object -First 1).confidence }
    }
    $other = 0
    foreach ($pg in $v.pages) {
        $r = $byKey["$($v.source)|$pg"]; if (-not $r) { continue }
        foreach ($p in (Get-Persons $r)) {
            if ("$($p.surname_latin) $($p.as_written)" -match $v.surname_regex) {
                if ($known -notcontains $pg) { $other++ }
                $hits += [pscustomobject]@{ config = $cfg; page = $pg; known_page = ($known -contains $pg); role = $p.role; as_written = $p.as_written; latin = "$($p.given_latin) $($p.patronymic_latin) $($p.surname_latin)"; confidence = $p.confidence }
            }
        }
    }
    $out.cholak_known_found = "$vf/$vn"
    $out.cholak_hits_other_pages = $other

    # Key images: each named Cholak person must be found (any role); other Cholak readings are listed for review
    $k = $TruthData.sets | Where-Object { $_.id -eq 'keys' }
    $kf = 0; $kn = 0; $extra = 0; $cFound = @(); $cExtra = @()
    foreach ($pg in $k.pages) {
        $r = $byKey["$($k.source)|$pg"]; if (-not $r) { continue }
        $want = @($k.persons | Where-Object { $_.page -eq $pg })
        $chol = @(Get-Persons $r | Where-Object { "$($_.surname_latin) $($_.as_written)" -match $k.surname_regex })
        $used = @{}
        foreach ($tp in $want) {
            $kn++
            $m = $chol | Where-Object { Test-Given $_ $tp.given } | Select-Object -First 1
            if ($m) { $kf++; $cFound += [double]$m.confidence; $used[[string]$m.as_written] = 1 }
        }
        foreach ($p in $chol) {
            if (-not $used.ContainsKey([string]$p.as_written)) {
                $extra++; $cExtra += [double]$p.confidence
                $hits += [pscustomobject]@{ config = $cfg; page = $pg; known_page = $true; role = $p.role; as_written = $p.as_written; latin = "$($p.given_latin) $($p.patronymic_latin) $($p.surname_latin)"; confidence = $p.confidence }
            }
        }
    }
    $out.keys_pages = @($k.pages | Where-Object { $byKey.ContainsKey("$($k.source)|$_") }).Count
    $out.keys_cholak_found = "$kf/$kn"
    $out.keys_extra_cholak_readings = $extra
    $out.conf_found = $(if ($cFound.Count) { [Math]::Round(($cFound | Measure-Object -Average).Average, 2) } else { $null })
    $out.conf_extra = $(if ($cExtra.Count) { [Math]::Round(($cExtra | Measure-Object -Average).Average, 2) } else { $null })

    # cost and time
    $ok = @($grp.Group)
    $out.pages = $ok.Count
    $out.avg_seconds = [Math]::Round(($ok | Measure-Object ms -Average).Average / 1000, 1)
    $out.avg_tokens_in = [int]($ok | ForEach-Object { $_.usage.input } | Measure-Object -Average).Average
    $out.avg_tokens_out = [int]($ok | ForEach-Object { [int]$_.usage.output + [int]$_.usage.thinking } | Measure-Object -Average).Average
    $out.failed_pages = @($rows | Where-Object { $_.config -eq $cfg -and -not $_.ok }).Count
    [pscustomobject]$out
}
$report
if ($HitsOut) { $hits | Export-Csv -NoTypeInformation -Encoding UTF8 $HitsOut; "Hits written to $HitsOut" }
