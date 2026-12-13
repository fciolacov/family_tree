<#
.SYNOPSIS
  Builds a name index of register pages with Gemini: one JSON line per page, appended to -Out.

.DESCRIPTION
  Each line records the source, the image file and its SHA-256, the model and the exact model
  version, the prompt version, the time taken, the token usage and the extracted result.
  Pages already indexed with the same model and prompt version are skipped, so a run can be
  stopped and resumed. The output is a finding aid: names must be checked on the image
  before they count as facts.

.EXAMPLE
  & .\tools\index\Index-Pages.ps1 -Dir D:\Claude\cholak\b13\full -Pages (8..28) -Source golitsa-1887-d58 `
      -Model gemini-flash-lite-latest -Out D:\Claude\index\calib\golitsa1887.flash-lite.jsonl
#>
param(
    [Parameter(Mandatory)] [string]$Dir,
    [Parameter(Mandatory)] [string[]]$Pages,          # file base names, e.g. 8,9,10 or 149
    [Parameter(Mandatory)] [string]$Source,
    [Parameter(Mandatory)] [string]$Out,
    [string]$Model = 'gemini-flash-lite-latest',
    [string]$PromptVersion = 'v1',
    [string]$Ext = '.jpg',
    [ValidateSet('', 'low', 'medium', 'high')] [string]$MediaResolution = 'high',
    [string]$Tag = '',                                 # label for this configuration in the output
    [int]$TileCols = 1,                                # split each image into TileCols x TileRows pieces:
    [int]$TileRows = 1,                                #   each piece gets its own image-token budget
    [string]$TileDir = 'D:\Claude\index\tiles'
)
$config = "$Model|$PromptVersion|$MediaResolution|t${TileCols}x$TileRows$Tag"
. (Join-Path $PSScriptRoot 'New-Tiles.ps1')                # New-Tiles function
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$gemini = Join-Path $here '..\..\.claude\skills\gemini\scripts\gemini.ps1'
$schema = Join-Path $here 'page-index.schema.json'
$prompt = [IO.File]::ReadAllText((Join-Path $here "page-index.prompt.$PromptVersion.md"), [Text.Encoding]::UTF8)
$utf8 = New-Object Text.UTF8Encoding($false)

New-Item -ItemType Directory -Force (Split-Path $Out) | Out-Null
$done = @{}
if (Test-Path $Out) {
    foreach ($l in [IO.File]::ReadAllLines($Out, $utf8)) {
        if ($l.Trim()) { $o = $l | ConvertFrom-Json; if ($o.ok) { $done["$($o.file)|$($o.config)"] = 1 } }
    }
}

$n = 0
foreach ($p in $Pages) {
    $file = Join-Path $Dir "$p$Ext"
    $name = Split-Path $file -Leaf
    if ($done.ContainsKey("$name|$config")) { continue }
    if (-not (Test-Path $file)) { Write-Warning "missing $file"; continue }
    $sha = (Get-FileHash $file -Algorithm SHA256).Hash.ToLower()
    $rec = [ordered]@{
        source = $Source; file = $name; scan = "$p"; sha256 = $sha
        model = $Model; model_version = $null; prompt_version = $PromptVersion
        media_resolution = $MediaResolution; config = $config
        at = (Get-Date).ToString('s'); ms = 0; usage = $null; ok = $false; error = $null; result = $null
    }
    $sw = [Diagnostics.Stopwatch]::StartNew()
    try {
        $files = New-Tiles $file $TileCols $TileRows (Join-Path $TileDir ($Source + '_' + $sha.Substring(0, 8) + '_' + $Model + "_${TileCols}x$TileRows"))
        $p2 = $prompt
        if ($files.Count -gt 1) {
            $p2 = "The image is given as $($files.Count) overlapping tiles of ONE scan, in order: column by column from left to right, and top to bottom within each column. An entry's columns may continue across tiles; list each entry only once.`n`n" + $prompt
        }
        $raw = & $gemini -Prompt $p2 -File $files -Model $Model -Schema $schema -MediaResolution $MediaResolution -RawJson 3>$null
        $r = ($raw -join "`n") | ConvertFrom-Json
        $cand = $r.candidates | Select-Object -First 1
        $text = ($cand.content.parts | Where-Object { $_.text -and -not $_.thought } | ForEach-Object { $_.text }) -join ''
        $rec.model_version = $r.modelVersion
        $rec.usage = [ordered]@{
            input = $r.usageMetadata.promptTokenCount; output = $r.usageMetadata.candidatesTokenCount
            thinking = $r.usageMetadata.thoughtsTokenCount; finish = $cand.finishReason
        }
        $rec.result = $text | ConvertFrom-Json
        $rec.ok = $true
    } catch {
        $rec.error = "$($_.Exception.Message)".Substring(0, [Math]::Min(400, "$($_.Exception.Message)".Length))
    }
    $rec.ms = $sw.ElapsedMilliseconds
    [IO.File]::AppendAllText($Out, (($rec | ConvertTo-Json -Depth 30 -Compress) + "`n"), $utf8)
    $n++
    Write-Host ("{0} {1} {2} ok={3} {4}s entries={5}" -f $Model, $Source, $name, $rec.ok, [int]($rec.ms / 1000), @($rec.result.entries).Count)
}
"Done: $n page(s) indexed into $Out"
