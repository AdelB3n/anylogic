#Requires -Version 5.1
<#
.SYNOPSIS
    Parses the TelaioTech build specification (Markdown) into a machine readable graph.

.DESCRIPTION
    The specification is the single source of truth (.clinerules 1). This script reads it, never
    writes it, and produces:

        specifications\spec_graph.json

    with these parts:

        settings      model time unit, horizon, seed, calendar           (sec1)
        agentTypes    agent type + parameter table                        (sec2)
        pools         ResourcePool name, capacity, shift, notes            (sec3)
        blocks        flowchart rows in order: type, name, pools, delay    (sec4)
        connections   edges from the arrow diagram, with conditions        (sec4.1)
        experiments   E1..E4                                               (sec8)
        sections      every section's raw text, for citation and auditing

    Nothing is inferred beyond the tables and diagrams: a number that is not in the document is
    absent from the graph, and the generator reports it as a manual step instead of guessing.

.PARAMETER SpecPath
    The Markdown specification. Defaults to ..\..\TelaioTech_Assignment\04_AnyLogic\AnyLogic_model_specification.md

.PARAMETER OutJson
    Destination graph. Defaults to ..\specifications\spec_graph.json
#>
[CmdletBinding()]
param(
    [string]$SpecPath,
    [string]$OutJson
)

$ErrorActionPreference = 'Stop'

# The specification uses non-ASCII characters (arrow, em dash, section sign). This script stays
# ASCII (.clinerules 7) and builds those code points at runtime.
$Arrow = [string][char]0x2192
$EmDash = [string][char]0x2014

$scriptDir = $PSCommandPath
if ([string]::IsNullOrEmpty($scriptDir)) { $scriptDir = $PSScriptRoot }
if ([string]::IsNullOrEmpty($scriptDir)) { $scriptDir = (Get-Location).Path }
$scriptDir = Split-Path -Parent $scriptDir
$repoRoot = Split-Path -Parent $scriptDir

if ([string]::IsNullOrEmpty($SpecPath)) {
    $SpecPath = Join-Path $repoRoot '..\TelaioTech_Assignment\04_AnyLogic\AnyLogic_model_specification.md'
}
if ([string]::IsNullOrEmpty($OutJson)) { $OutJson = Join-Path $repoRoot 'specifications\spec_graph.json' }

$SpecPath = [System.IO.Path]::GetFullPath($SpecPath)
if (-not (Test-Path -LiteralPath $SpecPath)) { throw "specification not found: $SpecPath" }

# The document is UTF-8 (arrows, em dashes). Reading it as anything else mangles the diagram.
$lines = @(Get-Content -LiteralPath $SpecPath -Encoding UTF8)

# ---------------------------------------------------------------- sectioning
$sections = New-Object System.Collections.Generic.List[object]
$current = $null
for ($i = 0; $i -lt $lines.Count; $i++) {
    $line = $lines[$i]
    if ($line -match '^(?<hashes>#{1,2})\s+(?<title>.+)$') {
        if ($null -ne $current) { $current['lineTo'] = $i; $sections.Add($current) }
        $title = $Matches['title'].Trim()
        $number = $null
        $clean = $title
        if ($title -match '^(?<num>\d+(?:\.\d+)*)\.?\s+(?<rest>.+)$') {
            $number = $Matches['num']
            $clean = $Matches['rest'].Trim()
        }
        $current = [ordered]@{
            number   = $number
            title    = $clean
            lineFrom = $i + 2
            lineTo   = $null
            text     = New-Object System.Collections.Generic.List[string]
        }
    }
    if ($null -ne $current) { $current['text'].Add($line) }
}
if ($null -ne $current) { $current['lineTo'] = $lines.Count; $sections.Add($current) }

function Find-Section {
    param([string]$Keyword)
    foreach ($s in $sections) { if ($s.title -like "*$Keyword*") { return $s } }
    return $null
}

# ---------------------------------------------------------------- markdown helpers
function Get-Backticked {
    param([string]$Text)
    if ([string]::IsNullOrWhiteSpace($Text)) { return @() }
    # Call sites wrap this in @(): a single match would otherwise be unrolled to a scalar
    # and "$result[0]" would return its first character.
    return @([regex]::Matches($Text, '`([^`]+)`') | ForEach-Object { $_.Groups[1].Value })
}

function ConvertFrom-MarkdownTable {
    param($TextLines)

    $rows = New-Object System.Collections.Generic.List[object]
    $header = $null
    $buffer = New-Object System.Collections.Generic.List[string]
    $blocks = New-Object System.Collections.Generic.List[object]

    foreach ($l in $TextLines) {
        if ($l.TrimStart().StartsWith('|')) { $buffer.Add($l) }
        elseif ($buffer.Count -gt 0) { $blocks.Add(@($buffer.ToArray())); $buffer.Clear() }
    }
    if ($buffer.Count -gt 0) { $blocks.Add(@($buffer.ToArray())) }

    if ($blocks.Count -eq 0) { return @() }
    $table = $blocks[0]
    if ($table.Count -lt 2) { return @() }

    $header = @($table[0].Trim().Trim('|').Split('|') | ForEach-Object { $_.Trim() })
    for ($r = 2; $r -lt $table.Count; $r++) {
        $cells = @($table[$r].Trim().Trim('|').Split('|') | ForEach-Object { $_.Trim() })
        if ($cells.Count -lt 1) { continue }
        $row = [ordered]@{}
        for ($c = 0; $c -lt $header.Count; $c++) {
            $row[$header[$c]] = if ($c -lt $cells.Count) { $cells[$c] } else { '' }
        }
        $rows.Add($row)
    }
    return $rows
}

function Get-CellNumber {
    param([string]$Text)
    if ([string]::IsNullOrWhiteSpace($Text)) { return $null }
    $m = [regex]::Match($Text, '-?\d+(?:[.,]\d+)?')
    if (-not $m.Success) { return $null }
    return [double]($m.Value -replace ',', '.')
}

function Get-Cell {
    param($Row, [int]$Index)
    if ($Index -lt $Row.Count) { return $Row[$Index] }
    return $null
}

function Clear-Markup {
    param([string]$Text)
    if ([string]::IsNullOrWhiteSpace($Text)) { return $null }
    $t = $Text -replace '\*\*', ''
    $t = $t.Trim()
    if ($t -eq '' -or $t -eq '-' -or $t -eq $EmDash) { return $null }
    return $t
}

# ---------------------------------------------------------------- sec1 settings
$settingsSection = Find-Section 'General settings'
$settingsRows = @()
if ($null -ne $settingsSection) { $settingsRows = ConvertFrom-MarkdownTable $settingsSection.text }

$settings = [ordered]@{
    timeUnit       = $null
    modelTimeHours = $null
    seed           = $null
    horizon        = $null
    rows           = @()
}
foreach ($r in $settingsRows) {
    $key = Clear-Markup (Get-Cell $r 0)
    $val = Clear-Markup (Get-Cell $r 1)
    $where = Clear-Markup (Get-Cell $r 2)
    $settings.rows += [ordered]@{ setting = $key; value = $val; where = $where }
    if ($null -eq $key) { continue }
    if ($key -like '*time unit*') { $settings.timeUnit = $val }
    elseif ($key -like '*Model time*') {
        # "8 760 hours" uses a thin space as thousands separator
        $n = Get-CellNumber ($val -replace '(?<=\d)\s+(?=\d)', '')
        $settings.modelTimeHours = $n
    }
    elseif ($key -like '*seed*') {
        $n = Get-CellNumber $val
        if ($null -ne $n) { $settings.seed = [string][int]$n }
    }
    elseif ($key -like '*horizon*') { $settings.horizon = $val }
}

# ---------------------------------------------------------------- sec2 agent types
$agentSection = Find-Section 'Agent type'
$agentTypes = New-Object System.Collections.Generic.List[object]
if ($null -ne $agentSection) {
    $agentName = $null
    foreach ($l in $agentSection.text) {
        if ($l -match 'agent type\s+`(?<n>[A-Za-z_][A-Za-z0-9_]*)`') { $agentName = $Matches['n'] }
    }
    $params = New-Object System.Collections.Generic.List[object]
    foreach ($r in (ConvertFrom-MarkdownTable $agentSection.text)) {
        $pname = @(Get-Backticked (Get-Cell $r 0))
        if ($pname.Count -eq 0) { continue }
        $params.Add([ordered]@{
                name    = $pname[0]
                type    = Clear-Markup (Get-Cell $r 1)
                purpose = Clear-Markup (Get-Cell $r 2)
            })
    }
    if ($null -ne $agentName -or $params.Count -gt 0) {
        $agentTypes.Add([ordered]@{ name = $agentName; parameters = $params })
    }
}

# ---------------------------------------------------------------- sec3 resource pools
$poolSection = Find-Section 'ResourcePool'
$pools = New-Object System.Collections.Generic.List[object]
if ($null -ne $poolSection) {
    foreach ($r in (ConvertFrom-MarkdownTable $poolSection.text)) {
        $bt = @(Get-Backticked (Get-Cell $r 0))
        if ($bt.Count -eq 0) { continue }
        $capRaw = Clear-Markup (Get-Cell $r 1)
        $shiftRaw = Get-Cell $r 2
        $shiftBt = @(Get-Backticked $shiftRaw)
        $pools.Add([ordered]@{
                name     = $bt[0]
                capacity = if ($null -ne $capRaw) { Get-CellNumber $capRaw } else { $null }
                capacityText = $capRaw
                shift    = if ($shiftBt.Count -gt 0) { $shiftBt[0] } else { $null }
                shiftText = Clear-Markup $shiftRaw
                notes    = Clear-Markup (Get-Cell $r 3)
            })
    }
}

# ---------------------------------------------------------------- sec4 flowchart
$flowSection = Find-Section 'Flowchart'
$blocks = New-Object System.Collections.Generic.List[object]
if ($null -ne $flowSection) {
    foreach ($r in (ConvertFrom-MarkdownTable $flowSection.text)) {
        $type = Clear-Markup (Get-Cell $r 1)
        $names = @(Get-Backticked (Get-Cell $r 2))
        if ($null -eq $type -or $names.Count -eq 0) { continue }
        $poolCell = Get-Cell $r 3
        $delayCell = Get-Cell $r 4
        $delayCodes = @(Get-Backticked $delayCell)
        $blocks.Add([ordered]@{
                index      = Get-CellNumber (Get-Cell $r 0)
                type       = $type
                name       = $names[0]
                pools      = @(Get-Backticked $poolCell)
                poolsText  = Clear-Markup $poolCell
                delay      = if ($delayCodes.Count -gt 0) { $delayCodes[0] } else { $null }
                delayText  = Clear-Markup $delayCell
            })
    }
}

# ---------------------------------------------------------------- sec4.1 connections
$linkSection = Find-Section 'Connections'
$connections = New-Object System.Collections.Generic.List[object]
# The diagram lives in subsection 4.1, which belongs to section 4: search the flowchart
# section first, then the whole document, instead of a section that may not exist.
$diagramLines = @()
# a diagram line carries either a plain arrow or a labelled one (--condition-->), and the
# labelled-only lines have no plain arrow at all
$isLink = { param($t) ($t -match $Arrow) -or ($t -match '--[^>]+-->') }
if ($null -ne $flowSection) { $diagramLines = @($flowSection.text | Where-Object { & $isLink $_ }) }
if ($diagramLines.Count -eq 0) { $diagramLines = @($lines | Where-Object { (& $isLink $_) -and $_ -notmatch '^\s*\|' }) }
if ($null -ne $linkSection) { $diagramLines = @($diagramLines + @($linkSection.text | Where-Object { & $isLink $_ })) }
$diagramLines = @($diagramLines | Select-Object -Unique)
if ($diagramLines.Count -gt 0) {
    foreach ($raw in $diagramLines) {
        if (-not (& $isLink $raw)) { continue }
        $line = $raw
        $comment = $null
        $cidx = $line.IndexOf('//')
        if ($cidx -ge 0) { $comment = $line.Substring($cidx + 2).Trim(); $line = $line.Substring(0, $cidx) }

        $label = $null
        $lm = [regex]::Match($line, '--(?<l>[^->]+)-->')
        if ($lm.Success) {
            $label = $lm.Groups['l'].Value.Trim()
            $line = $line.Substring(0, $lm.Index) + $Arrow + $line.Substring($lm.Index + $lm.Length)
        }

        $parts = @($line -split $Arrow | ForEach-Object { $_.Trim() } | Where-Object { $_ -ne '' })
        if ($parts.Count -lt 2) { continue }

        for ($p = 0; $p -lt $parts.Count - 1; $p++) {
            $from = $parts[$p]
            $to = $parts[$p + 1]
            $copy = $null
            foreach ($side in @('from', 'to')) {
                $v = if ($side -eq 'from') { $from } else { $to }
                if ($v -match '\(copy\s*(?<n>\d+)\)') {
                    $copy = $Matches['n']
                    $v = ($v -replace '\(copy[^)]*\)', '').Trim()
                }
                if ($side -eq 'from') { $from = $v } else { $to = $v }
            }

            $condition = $null
            $probability = $null
            if ($p -eq 0 -and $null -ne $label) {
                $condition = Clear-Markup ($label -replace '\([^)]*\)', '')
                $pm = [regex]::Match($label, '\((?<p>[\d.]+)\)')
                if ($pm.Success) { $probability = [double]$pm.Groups['p'].Value }
                elseif ($label -match '^(?<p>[\d.]+)%$') {
                    $probability = [double]$Matches['p'] / 100.0
                    $condition = $null
                }
            }

            $connections.Add([ordered]@{
                    from        = $from
                    to          = $to
                    condition   = $condition
                    probability = $probability
                    copy        = $copy
                    comment     = $comment
                    sourceLine  = $raw.Trim()
                })
        }
    }
}

# ---------------------------------------------------------------- sec8 experiments
$expSection = Find-Section 'Experiments'
$experiments = New-Object System.Collections.Generic.List[object]
if ($null -ne $expSection) {
    foreach ($r in (ConvertFrom-MarkdownTable $expSection.text)) {
        $id = Clear-Markup (Get-Cell $r 0)
        if ($null -eq $id) { continue }
        $experiments.Add([ordered]@{
                id       = $id
                type     = Clear-Markup (Get-Cell $r 1)
                settings = Clear-Markup (Get-Cell $r 2)
                purpose  = Clear-Markup (Get-Cell $r 3)
            })
    }
}

# ---------------------------------------------------------------- self-check
$blockNames = @($blocks | ForEach-Object { $_.name })
$unknownEndpoints = New-Object System.Collections.Generic.List[string]
foreach ($c in $connections) {
    if ($blockNames -notcontains $c.from) { $unknownEndpoints.Add("from '$($c.from)' on line: $($c.sourceLine)") }
    if ($blockNames -notcontains $c.to) { $unknownEndpoints.Add("to '$($c.to)' on line: $($c.sourceLine)") }
}
$blockTypeCounts = [ordered]@{}
foreach ($b in $blocks) {
    if ($blockTypeCounts.Contains($b.type)) { $blockTypeCounts[$b.type]++ } else { $blockTypeCounts[$b.type] = 1 }
}
$unconnected = @($blockNames | Where-Object { $n = $_; -not (@($connections | Where-Object { $_.from -eq $n -or $_.to -eq $n }).Count) })

# ---------------------------------------------------------------- output
$graph = [ordered]@{
    generatedAt    = (Get-Date).ToString('yyyy-MM-ddTHH:mm:ss')
    generator      = 'Get-SpecGraph.ps1'
    source         = $SpecPath
    sourceSha256   = (Get-FileHash -LiteralPath $SpecPath -Algorithm SHA256).Hash
    settings       = $settings
    agentTypes     = [object[]]$agentTypes
    pools          = [object[]]$pools
    blocks         = [object[]]$blocks
    blockTypes     = $blockTypeCounts
    connections    = [object[]]$connections
    experiments    = [object[]]$experiments
    consistency    = [ordered]@{
        blockCount           = $blocks.Count
        connectionCount      = $connections.Count
        unknownEndpoints     = [object[]]$unknownEndpoints
        blocksWithNoLink     = [object[]]$unconnected
    }
    sections       = [object[]]@($sections | ForEach-Object {
            [ordered]@{
                number   = $_.number
                title    = $_.title
                lineFrom = $_.lineFrom
                lineTo   = $_.lineTo
                text     = ($_.text -join "`n")
            }
        })
}

$outFull = [System.IO.Path]::GetFullPath($OutJson)
$outDir = Split-Path -Parent $outFull
if (-not (Test-Path -LiteralPath $outDir)) { New-Item -ItemType Directory -Path $outDir -Force | Out-Null }
$graph | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $outFull -Encoding UTF8

Write-Host ("source      : {0}" -f $SpecPath)
Write-Host ("time unit   : {0}" -f $settings.timeUnit)
Write-Host ("model time  : {0} h" -f $settings.modelTimeHours)
Write-Host ("seed        : {0}" -f $settings.seed)
Write-Host ("agent types : {0}" -f (@($agentTypes | ForEach-Object { $_.name }) -join ', '))
Write-Host ("pools       : {0}" -f $pools.Count)
Write-Host ("blocks      : {0}" -f $blocks.Count)
Write-Host ("block types : {0}" -f (($blockTypeCounts.Keys | ForEach-Object { '{0}x{1}' -f $_, $blockTypeCounts[$_] }) -join ', '))
Write-Host ("connections : {0}" -f $connections.Count)
Write-Host ("experiments : {0}" -f $experiments.Count)
Write-Host ("written     : {0}" -f $outFull)
if ($unknownEndpoints.Count -gt 0) {
    Write-Warning ("{0} connection endpoint(s) do not match a block name:" -f $unknownEndpoints.Count)
    foreach ($u in $unknownEndpoints) { Write-Warning "  $u" }
}
if ($unconnected.Count -gt 0) {
    Write-Warning ("block(s) with no connection in the diagram: {0}" -f ($unconnected -join ', '))
}
