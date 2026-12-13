# Runs one model configuration over the calibration sets in calibration\truth.json.
# Example: & .\tools\index\Run-Calibration.ps1 -Model gemini-flash-latest -TileCols 2 -TileRows 2 -Sets keys
param(
    [Parameter(Mandatory)] [string]$Model,
    [int]$TileCols = 2,
    [int]$TileRows = 2,
    [string[]]$Sets,                                   # set ids to run (default: all)
    [string]$OutDir = 'D:\Claude\index\calib'
)
$ErrorActionPreference = 'Stop'
$T = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'calibration\truth.json'), [Text.Encoding]::UTF8) | ConvertFrom-Json
$out = Join-Path $OutDir ("{0}-t{1}x{2}.jsonl" -f $Model, $TileCols, $TileRows)
foreach ($s in $T.sets) {
    if ($Sets -and $Sets -notcontains $s.id) { continue }
    & (Join-Path $PSScriptRoot 'Index-Pages.ps1') -Dir $s.dir -Pages $s.pages -Source $s.source -Model $Model `
        -TileCols $TileCols -TileRows $TileRows -Out $out
}
