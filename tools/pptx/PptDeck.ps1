# PptDeck.ps1 - helper functions that build PowerPoint decks through PowerPoint's COM interface.
# Works with PowerPoint 2010 or later on Windows; needs no Python or Node.
# Dot-source it:  . .\tools\pptx\PptDeck.ps1
# Canvas: 960 x 540 points (16:9, 13.33" x 7.5"). Colors are hex strings without '#'.
# Text helpers understand **bold** markup and "\n" paragraph breaks.

$script:Deck = @{
    W = 960; H = 540; M = 48
    HeadFont = 'Cambria'; BodyFont = 'Calibri'
    P = @{}; App = $null; Pres = $null
}

function ConvertTo-PptColor([string]$Hex) {
    $h = $Hex.TrimStart('#')
    if ($script:Deck.P.ContainsKey($h)) { $h = $script:Deck.P[$h] }   # palette token name
    $r = [Convert]::ToInt32($h.Substring(0, 2), 16)
    $g = [Convert]::ToInt32($h.Substring(2, 2), 16)
    $b = [Convert]::ToInt32($h.Substring(4, 2), 16)
    return [int]($r + 256 * $g + 65536 * $b)                          # COM wants BGR order
}

function New-PptDeck {
    param([hashtable]$Palette, [string]$HeadFont = 'Cambria', [string]$BodyFont = 'Calibri')
    $script:Deck.P = $Palette
    $script:Deck.HeadFont = $HeadFont
    $script:Deck.BodyFont = $BodyFont
    $app = New-Object -ComObject PowerPoint.Application
    $pres = $app.Presentations.Add(0)                                  # 0 = no window
    $pres.PageSetup.SlideWidth = $script:Deck.W
    $pres.PageSetup.SlideHeight = $script:Deck.H
    $script:Deck.App = $app
    $script:Deck.Pres = $pres
    return $pres
}

function Add-PptSlide {
    param([string]$Background = 'paper', [string]$Notes)
    $pres = $script:Deck.Pres
    $s = $pres.Slides.Add($pres.Slides.Count + 1, 12)                  # 12 = blank layout
    $s.FollowMasterBackground = 0
    $s.Background.Fill.Solid()
    $s.Background.Fill.ForeColor.RGB = ConvertTo-PptColor $Background
    if ($Notes) { $s.NotesPage.Shapes.Placeholders.Item(2).TextFrame.TextRange.Text = $Notes }
    return $s
}

# Writes text with **bold** markup into a TextRange and formats it.
function Set-PptTextRange {
    param($TextRange, [string]$Text, [double]$Size = 14, [string]$Color = 'ink',
          [switch]$Bold, [switch]$Head, [string]$Align = 'left', [double]$SpaceAfter = 0)
    $parts = $Text -split '\*\*'
    $plain = ''
    $runs = @()
    for ($k = 0; $k -lt $parts.Count; $k++) {
        if ($k % 2 -eq 1 -and $parts[$k].Length -gt 0) { $runs += , @(($plain.Length + 1), $parts[$k].Length) }
        $plain += $parts[$k]
    }
    $TextRange.Text = $plain.Replace("`r`n", "`r").Replace("`n", "`r")
    $f = $TextRange.Font
    $f.Name = $(if ($Head) { $script:Deck.HeadFont } else { $script:Deck.BodyFont })
    $f.Size = $Size
    $f.Color.RGB = ConvertTo-PptColor $Color
    $f.Bold = $(if ($Bold) { -1 } else { 0 })
    $f.Italic = 0
    $pf = $TextRange.ParagraphFormat
    $pf.Alignment = @{ left = 1; center = 2; right = 3 }[$Align]
    $pf.SpaceAfter = $SpaceAfter
    $pf.SpaceBefore = 0
    foreach ($r in $runs) { $TextRange.Characters($r[0], $r[1]).Font.Bold = -1 }
}

# A text box with no inner margins. -Fit grows the box to its text (read .Height afterwards).
function Add-PptText {
    param($Slide, [string]$Text, [double]$X, [double]$Y, [double]$W, [double]$H = 20,
          [double]$Size = 14, [string]$Color = 'ink', [switch]$Bold, [switch]$Head,
          [string]$Align = 'left', [string]$Anchor = 'top', [double]$SpaceAfter = 0,
          [switch]$Fit, [string]$Name)
    $sh = $Slide.Shapes.AddTextbox(1, $X, $Y, $W, $H)
    $tf = $sh.TextFrame
    $tf.WordWrap = -1
    $tf.AutoSize = 0
    $tf.MarginLeft = 0; $tf.MarginRight = 0; $tf.MarginTop = 0; $tf.MarginBottom = 0
    $tf.VerticalAnchor = @{ top = 1; middle = 3; bottom = 4 }[$Anchor]
    Set-PptTextRange $tf.TextRange $Text -Size $Size -Color $Color -Bold:$Bold -Head:$Head -Align $Align -SpaceAfter $SpaceAfter
    if ($Fit) { $tf.AutoSize = 1 } else { $sh.Height = $H }
    if ($Name) { $sh.Name = $Name }
    return $sh
}

function Add-PptBox {
    param($Slide, [double]$X, [double]$Y, [double]$W, [double]$H, [string]$Fill = 'card',
          [string]$Line, [double]$Radius = 0.05, [string]$Name, [int]$Kind = 5)
    $sh = $Slide.Shapes.AddShape($Kind, $X, $Y, $W, $H)              # 5 rounded rect, 9 oval, 33 right arrow
    if ($Kind -eq 5) { $sh.Adjustments.Item(1) = $Radius }
    $sh.Fill.Visible = -1
    $sh.Fill.Solid()
    $sh.Fill.ForeColor.RGB = ConvertTo-PptColor $Fill
    if ($Line) { $sh.Line.Visible = -1; $sh.Line.ForeColor.RGB = ConvertTo-PptColor $Line; $sh.Line.Weight = 0.75 }
    else { $sh.Line.Visible = 0 }
    $sh.Shadow.Visible = 0
    if ($Name) { $sh.Name = $Name }
    return $sh
}

# Eyebrow + title at fixed positions; content starts at y = 124.
function Add-PptHeader {
    param($Slide, [string]$Eyebrow, [string]$Title, [switch]$Dark)
    $m = $script:Deck.M
    Add-PptText $Slide $Eyebrow.ToUpper() $m 38 ($script:Deck.W - 2 * $m) 16 -Size 12 -Bold `
        -Color $(if ($Dark) { 'eyebrowDark' } else { 'accent' }) -Name 'Eyebrow' | Out-Null
    Add-PptText $Slide $Title $m 56 ($script:Deck.W - 2 * $m) 48 -Size 32 -Bold -Head `
        -Color $(if ($Dark) { 'onDark' } else { 'ink' }) -Name 'Title' | Out-Null
    return 124
}

# One card = rounded box + one text box: optional big number, title paragraph, body paragraphs.
# Returns the text box; the caller sizes the boxes of a row together.
function New-PptCardText {
    param($Slide, [double]$X, [double]$Y, [double]$W, $Card, [string]$TitleColor = 'accent', [double]$Pad = 16)
    $paras = @()
    if ($Card.big) { $paras += $Card.big }
    if ($Card.title) { $paras += $Card.title }
    $paras += ($Card.text -split "`n")
    $sh = Add-PptText $Slide ($paras -join "`n") ($X + $Pad) ($Y + $Pad) ($W - 2 * $Pad) 40 -Size 15 -Color 'soft' -SpaceAfter 6 -Fit
    $tr = $sh.TextFrame.TextRange
    $i = 1
    if ($Card.big) {
        $p = $tr.Paragraphs($i); $p.Font.Name = $script:Deck.HeadFont; $p.Font.Size = 36; $p.Font.Bold = -1
        $p.Font.Color.RGB = ConvertTo-PptColor 'accent'; $i++
    }
    if ($Card.title) {
        $p = $tr.Paragraphs($i); $p.Font.Name = $script:Deck.HeadFont; $p.Font.Size = 20; $p.Font.Bold = -1
        $p.Font.Color.RGB = ConvertTo-PptColor $TitleColor
    }
    return $sh
}

# A row of equal-width cards that share the tallest card's height. Returns the bottom y.
function Add-PptCardRow {
    param($Slide, [double]$Y, $Cards, [double]$Gap = 18, [double]$X, [double]$W, [double]$MinH = 0)
    if (-not $X) { $X = $script:Deck.M }
    if (-not $W) { $W = $script:Deck.W - 2 * $script:Deck.M }
    $n = @($Cards).Count
    $cw = ($W - ($n - 1) * $Gap) / $n
    $texts = @(); $hMax = $MinH
    for ($i = 0; $i -lt $n; $i++) {
        $color = $(if ($i % 2 -eq 0) { 'accent' } else { 'teal' })
        $t = New-PptCardText $Slide ($X + $i * ($cw + $Gap)) $Y $cw $Cards[$i] -TitleColor $color
        $texts += $t
        if ($t.Height + 32 -gt $hMax) { $hMax = $t.Height + 32 }
    }
    for ($i = 0; $i -lt $n; $i++) {
        $b = Add-PptBox $Slide ($X + $i * ($cw + $Gap)) $Y $cw $hMax -Fill 'card' -Line 'line' -Name "Card $($i + 1)"
        $b.ZOrder(1)                                                    # send behind its text
    }
    return $Y + $hMax
}

# Table with a dark header row, hairline row rules and optional highlighted rows (1-based body rows).
function Add-PptTable {
    param($Slide, [double]$Y, [double[]]$ColPct, [string[]]$Header, $Rows,
          [int[]]$Highlight = @(), [double]$Size = 14, [double]$X, [double]$W)
    if (-not $X) { $X = $script:Deck.M }
    if (-not $W) { $W = $script:Deck.W - 2 * $script:Deck.M }
    $nr = @($Rows).Count + 1; $nc = $Header.Count
    $sh = $Slide.Shapes.AddTable($nr, $nc, $X, $Y, $W, $nr * 20)
    $t = $sh.Table
    try { $t.ApplyStyle('{2D5ABB26-0587-4C30-8999-92F81FD0307C}', $false) } catch { }   # No Style, No Grid
    for ($c = 1; $c -le $nc; $c++) { $t.Columns.Item($c).Width = $W * $ColPct[$c - 1] / 100 }
    for ($r = 1; $r -le $nr; $r++) {
        for ($c = 1; $c -le $nc; $c++) {
            $cell = $t.Cell($r, $c)
            $tf = $cell.Shape.TextFrame
            $tf.MarginLeft = 7; $tf.MarginRight = 7; $tf.MarginTop = 5; $tf.MarginBottom = 5
            if ($r -eq 1) {
                Set-PptTextRange $tf.TextRange $Header[$c - 1] -Size $Size -Color 'onDark' -Bold
                $cell.Shape.Fill.Visible = -1; $cell.Shape.Fill.Solid(); $cell.Shape.Fill.ForeColor.RGB = ConvertTo-PptColor 'ink'
            } else {
                Set-PptTextRange $tf.TextRange ([string]$Rows[$r - 2][$c - 1]) -Size $Size -Color 'ink'
                if ($Highlight -contains ($r - 1)) {
                    $cell.Shape.Fill.Visible = -1; $cell.Shape.Fill.Solid(); $cell.Shape.Fill.ForeColor.RGB = ConvertTo-PptColor 'hl'
                } else { $cell.Shape.Fill.Visible = 0 }
            }
            $bd = $cell.Borders.Item(3)                                 # bottom rule
            $bd.Visible = -1; $bd.ForeColor.RGB = ConvertTo-PptColor 'line'; $bd.Weight = 0.75
        }
        $t.Rows.Item($r).Height = 14
    }
    $sh.Name = 'Table'
    return $sh
}

# Label column + text column rows separated by hairlines. Returns the bottom y.
function Add-PptRows {
    param($Slide, [double]$Y, $Rows, [double]$LabelW = 190, [double]$Gap = 10)
    $m = $script:Deck.M; $w = $script:Deck.W - 2 * $m
    foreach ($row in $Rows) {
        $ln = $Slide.Shapes.AddLine($m, $Y, $m + $w, $Y)
        $ln.Line.ForeColor.RGB = ConvertTo-PptColor 'line'; $ln.Line.Weight = 1
        $Y += $Gap
        $k = Add-PptText $Slide $row.k $m $Y $LabelW 24 -Size 20 -Bold -Head -Color 'accent' -Fit
        $v = Add-PptText $Slide $row.v ($m + $LabelW + 20) ($Y + 2) ($w - $LabelW - 20) 24 -Size 15 -Color 'ink' -Fit
        $Y += [Math]::Max($k.Height, $v.Height + 2) + $Gap
    }
    return $Y
}

# Numbered steps with a filled circle per number. Returns the bottom y.
function Add-PptSteps {
    param($Slide, [double]$Y, [string[]]$Steps, [double]$Pitch = 44)
    $m = $script:Deck.M; $i = 1
    foreach ($s in $Steps) {
        $c = Add-PptBox $Slide $m $Y 30 30 -Fill 'accent' -Kind 9 -Name "Step $i"
        Set-PptTextRange $c.TextFrame.TextRange "$i" -Size 15 -Color 'onDark' -Bold -Head -Align center
        $c.TextFrame.MarginLeft = 0; $c.TextFrame.MarginRight = 0; $c.TextFrame.VerticalAnchor = 3
        Add-PptText $Slide $s ($m + 46) ($Y + 5) ($script:Deck.W - 2 * $m - 46) 22 -Size 16 -Color 'ink' | Out-Null
        $Y += $Pitch; $i++
    }
    return $Y
}

function Add-PptArrow {
    param($Slide, [double]$X, [double]$Y, [double]$W = 36, [double]$H = 22)
    return Add-PptBox $Slide $X $Y $W $H -Fill 'accent' -Kind 33 -Name 'Arrow'
}

function Save-PptDeck {
    param([string]$Path, [string]$PngDir)
    $pres = $script:Deck.Pres
    if (Test-Path $Path) { Remove-Item $Path -Force }
    $pres.SaveAs($Path, 24)                                             # 24 = .pptx
    if ($PngDir) {
        New-Item -ItemType Directory -Force $PngDir | Out-Null
        foreach ($s in $pres.Slides) { $s.Export((Join-Path $PngDir ('slide-{0:D2}.png' -f $s.SlideIndex)), 'PNG', 1280, 720) }
    }
}

function Close-PptDeck {
    if ($script:Deck.Pres) { $script:Deck.Pres.Close() }
    if ($script:Deck.App) { $script:Deck.App.Quit() }
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($script:Deck.App)
    $script:Deck.Pres = $null; $script:Deck.App = $null
}
