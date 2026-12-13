# Build-Deck.ps1 - turns a deck JSON (content only) into a .pptx using the helpers in PptDeck.ps1.
# Usage:  & .\tools\pptx\Build-Deck.ps1 -Json docs\plan\family-archive-plan.json -Out docs\plan\Family-Archive-Plan.pptx [-PngDir <dir>]
# Slide types: cover, statement, stats, cards, grid, table, tablecards, rows, flow, steps.
param(
    [Parameter(Mandatory)] [string]$Json,
    [Parameter(Mandatory)] [string]$Out,
    [string]$PngDir
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'PptDeck.ps1')

$spec = Get-Content -Raw -Encoding UTF8 $Json | ConvertFrom-Json
$palette = @{}
$spec.palette.PSObject.Properties | ForEach-Object { $palette[$_.Name] = $_.Value }
$Out = [IO.Path]::GetFullPath($Out)
if ($PngDir) { $PngDir = [IO.Path]::GetFullPath($PngDir) }

New-PptDeck -Palette $palette -HeadFont $spec.headFont -BodyFont $spec.bodyFont | Out-Null
$M = 48; $W = 960 - 2 * $M

function Add-Lead($s, $text, $y, $color = 'soft') {
    if ($text) { $t = Add-PptText $s $text $M $y $W 24 -Size 16 -Color $color -Fit; return $y + $t.Height }
    return $y
}

try {
    foreach ($d in $spec.slides) {
        $bg = $(if ($d.bg) { $d.bg } else { 'paper' })
        $s = Add-PptSlide -Background $bg -Notes $d.notes
        $dark = $bg -in @('ink', 'accent')
        switch ($d.type) {
            { $_ -in 'cover', 'statement' } {
                Add-PptText $s $d.eyebrow.ToUpper() $M 150 $W 18 -Size 13 -Bold -Color $(if ($bg -eq 'accent') { 'onDark' } else { 'eyebrowDark' }) | Out-Null
                $t = Add-PptText $s $d.title $M 176 $W 70 -Size 54 -Bold -Head -Color 'onDark' -Fit
                Add-PptText $s $d.lead $M ($t.Top + $t.Height + 20) 760 60 -Size 18 -Color $(if ($bg -eq 'accent') { 'onDark' } else { 'onDarkSoft' }) -Fit | Out-Null
            }
            'stats' {
                $y = Add-PptHeader $s $d.eyebrow $d.title
                $y = Add-PptCardRow $s $y $d.cards
                Add-Lead $s $d.lead ($y + 24) | Out-Null
            }
            'cards' {
                $y = Add-PptHeader $s $d.eyebrow $d.title
                $y = Add-PptCardRow $s ($y + 8) $d.cards
                Add-Lead $s $d.lead ($y + 24) | Out-Null
            }
            'grid' {
                $y = Add-PptHeader $s $d.eyebrow $d.title
                $c = @($d.cards)
                $y = Add-PptCardRow $s $y $c[0..2]
                Add-PptCardRow $s ($y + 18) $c[3..5] | Out-Null
            }
            'table' {
                $y = Add-PptHeader $s $d.eyebrow $d.title
                $t = Add-PptTable $s $y ([double[]]$d.cols) ([string[]]$d.header) $d.rows -Highlight ([int[]]@($d.highlight | Where-Object { $_ }))
                if ($d.note) { Add-PptText $s $d.note $M ($t.Top + $t.Height + 16) $W 20 -Size 14 -Color 'soft' -Fit | Out-Null }
            }
            'tablecards' {
                $y = Add-PptHeader $s $d.eyebrow $d.title
                $t = Add-PptTable $s $y ([double[]]$d.cols) ([string[]]$d.header) $d.rows
                Add-PptCardRow $s ($t.Top + $t.Height + 20) $d.cards | Out-Null
            }
            'rows' {
                $y = Add-PptHeader $s $d.eyebrow $d.title
                Add-PptRows $s ($y + 4) $d.rows | Out-Null
            }
            'flow' {
                $y = Add-PptHeader $s $d.eyebrow $d.title
                $top = $y + 16; $cw = 190
                $a = Add-PptCardRow $s $top @($d.steps[0]) -X $M -W $cw -MinH 120
                Add-PptArrow $s ($M + $cw + 12) ($top + 49) | Out-Null
                Add-PptCardRow $s $top @($d.steps[1]) -X ($M + $cw + 60) -W $cw -MinH 120 | Out-Null
                Add-PptArrow $s ($M + 2 * $cw + 72) ($top + 49) | Out-Null
                $ox = $M + 2 * $cw + 120; $ow = 960 - $M - $ox; $oy = $top
                foreach ($o in $d.outputs) {
                    $b = Add-PptBox $s $ox $oy $ow 26 -Fill 'card' -Line 'teal' -Name 'Output'
                    Set-PptTextRange $b.TextFrame.TextRange $o -Size 14 -Color 'ink' -Bold
                    $b.TextFrame.MarginLeft = 12; $b.TextFrame.VerticalAnchor = 3
                    $oy += 32
                }
                Add-Lead $s $d.lead ([Math]::Max($a, $oy) + 28) | Out-Null
            }
            'steps' {
                $y = Add-PptHeader $s $d.eyebrow $d.title
                $y = Add-PptSteps $s ($y + 8) ([string[]]$d.steps)
                if ($d.note) { Add-PptText $s $d.note $M ($y + 8) $W 20 -Size 14 -Color 'soft' -Fit | Out-Null }
            }
            default { throw "Unknown slide type '$($d.type)'" }
        }
    }
    Save-PptDeck -Path $Out -PngDir $PngDir
    "Saved $Out ($($spec.slides.Count) slides)"
}
finally { Close-PptDeck }
