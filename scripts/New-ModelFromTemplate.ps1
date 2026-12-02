#Requires -Version 5.1
<#
.SYNOPSIS
    Generates an AnyLogic project from a spec graph, using only blocks that exist in templates\.

.DESCRIPTION
    The pipeline is deliberately boring so every step can be audited:

        1. read specifications\spec_graph.json (Get-SpecGraph.ps1) and catalog\index.json
        2. resolve every spec block type against the capability matrix
           - direct      the class exists in the library and is cloned from a real instance
           - composite   the class does not exist but the library has the pieces
                         (Service = Seize -> Delay -> Release) and the substitution is recorded
           - unsupported SelectOutput / Split / Combine / Schedule / Failure / TimeMeasure / Hold
                         have no legal substitute; the run stops and reports the gap
        3. rank the templates and pick the best donor
        4. write PLAN.md with the full operation list
        5. apply the operations through scripts\AlpEdit.ps1 (clone, wire, set values)
        6. run the gates, then write README.md, VALIDATION.md and GENERATED.md

    -DryRun stops after step 4. Nothing is ever written into templates\, and no .alp is
    produced when the plan contains an unsupported requirement.

.PARAMETER SpecGraph
    specifications\spec_graph.json

.PARAMETER ModelName
    CamelCase model name used for the file and the manifest.

.PARAMETER Template
    Force a donor template (folder\file.alp). Default: capability ranking.

.PARAMETER Apply
    Write the .alp. Without it the run is a dry run that only produces PLAN.md.
#>
[CmdletBinding()]
param(
    [string]$SpecGraph,
    [string]$ModelName,
    [string]$Template,
    [string]$OutRoot,
    [switch]$Apply,
    [switch]$Force
)

$ErrorActionPreference = 'Stop'

$scriptDir = $PSCommandPath
if ([string]::IsNullOrEmpty($scriptDir)) { $scriptDir = $PSScriptRoot }
if ([string]::IsNullOrEmpty($scriptDir)) { $scriptDir = (Get-Location).Path }
$scriptDir = Split-Path -Parent $scriptDir
$repoRoot = Split-Path -Parent $scriptDir

if ([string]::IsNullOrEmpty($SpecGraph)) { $SpecGraph = Join-Path $repoRoot 'specifications\spec_graph.json' }
if ([string]::IsNullOrEmpty($OutRoot)) { $OutRoot = Join-Path $repoRoot 'generated' }
$SpecGraph = [System.IO.Path]::GetFullPath($SpecGraph)
if (-not (Test-Path -LiteralPath $SpecGraph)) { throw "spec graph not found: $SpecGraph (run scripts\Get-SpecGraph.ps1)" }

# AlpEdit.ps1 carries its own param block, so dot-sourcing it binds ITS parameters into this
# scope and would silently blank out $ModelName and $Force. Keep the generator's own inputs.
$genModelName = $ModelName
$genForce = [bool]$Force
. (Join-Path $scriptDir 'AlpEdit.ps1')
$ModelName = $genModelName
$Force = [switch]$genForce

$spec = Get-Content -LiteralPath $SpecGraph -Raw | ConvertFrom-Json
if ([string]::IsNullOrEmpty($ModelName)) {
    $ModelName = if ($spec.agentTypes -and $spec.agentTypes[0].name) { 'Model_' + $spec.agentTypes[0].name } else { 'GeneratedModel' }
}
$modelDir = Join-Path $OutRoot ($ModelName.ToLower())
$alpPath = Join-Path $modelDir ($ModelName + '.alp')

$indexPath = Join-Path $repoRoot 'catalog\index.json'
$matrixPath = Join-Path $repoRoot 'catalog\_capability_matrix.json'
if (-not (Test-Path -LiteralPath $indexPath) -or -not (Test-Path -LiteralPath $matrixPath)) {
    throw 'catalog\index.json or catalog\_capability_matrix.json missing - run Get-AlpInventory.ps1 then Build-Catalog.ps1'
}
$index = Get-Content -LiteralPath $indexPath -Raw | ConvertFrom-Json
$matrix = Get-Content -LiteralPath $matrixPath -Raw | ConvertFrom-Json

$availableClasses = @($matrix.blockClasses | Where-Object { $_.family -ne 'model-local' } | ForEach-Object { $_.class })
$hasClass = { param([string]$C) $availableClasses -contains $C }

# Substitutions that the library can actually honour. The parts must all exist.
$composites = @{
    'Service' = @('Seize', 'Delay', 'Release', 'ResourcePool')
}
# Classes that the specification may ask for and the library cannot provide.
$unsupportable = @('SelectOutput', 'SelectOutput5', 'Split', 'Combine', 'Batch', 'Match', 'Assembler',
    'Schedule', 'Failure', 'Hold', 'Wait', 'TimeMeasureStart', 'TimeMeasureEnd', 'StatisticsContinuous')

# ---------------------------------------------------------------- requirement resolution
function Resolve-Requirement {
    param([string]$Type)
    if (& $hasClass $Type) {
        return [pscustomobject]@{ type = $Type; kind = 'direct'; parts = @($Type); reason = 'available in the library' }
    }
    if ($composites.ContainsKey($Type)) {
        $parts = $composites[$Type]
        $missing = @($parts | Where-Object { -not (& $hasClass $_) })
        if ($missing.Count -eq 0) {
            return [pscustomobject]@{
                type   = $Type
                kind   = 'composite'
                parts  = $parts
                reason = "no $Type block in the library; built from " + ($parts -join ' -> ')
            }
        }
    }
    $reason = if ($unsupportable -contains $Type) {
        "no $Type block in the library and no legal substitute (see catalog\STRUCTURE.md section 13)"
    }
    else { "no $Type block in the library and no substitution is defined for it" }
    return [pscustomobject]@{ type = $Type; kind = 'unsupported'; parts = @(); reason = $reason }
}

$specTypes = @($spec.blockTypes.PSObject.Properties.Name)
$requirements = New-Object System.Collections.Generic.List[object]
foreach ($t in $specTypes) { $requirements.Add((Resolve-Requirement -Type $t)) }
# the pools and the composite parts also need classes
if (@($spec.pools).Count -gt 0) { $requirements.Add((Resolve-Requirement -Type 'ResourcePool')) }

$unsupported = @($requirements | Where-Object { $_.kind -eq 'unsupported' })
$blocked = ($unsupported.Count -gt 0)

# ---------------------------------------------------------------- prototype lookup
# The instance name inside the donor file comes from the raw inventory, which is the only
# place where block names are recorded.
$rawInventory = Get-Content -LiteralPath (Join-Path $repoRoot 'catalog\_raw_alp_inventory.json') -Raw | ConvertFrom-Json
function Get-PrototypeInstance {
    param([string]$Class)
    foreach ($p in $rawInventory.projects) {
        foreach ($c in $p.classes) {
            foreach ($b in $c.blocks) {
                if ($b.class -eq $Class) {
                    return [pscustomobject]@{ File = $p.file; Block = $b.name; Type = $Class }
                }
            }
        }
    }
    return $null
}

function Get-PrototypeString {
    param([string]$Class)
    $inst = Get-PrototypeInstance -Class $Class
    if ($null -eq $inst) { throw "no instance of '$Class' exists in the library, so nothing can be cloned" }
    return ('{0}::{1}' -f ($inst.File -replace '/', '\'), $inst.Block)
}

# ---------------------------------------------------------------- template ranking
$ranked = New-Object System.Collections.Generic.List[object]
foreach ($t in $index.templates) {
    $score = 0
    $notes = New-Object System.Collections.Generic.List[string]
    foreach ($r in $requirements) {
        if ($r.kind -eq 'direct' -and @($t.blockClasses.PSObject.Properties.Name) -contains $r.type) {
            $score += 3
        }
        elseif ($r.kind -eq 'composite') {
            $present = @($r.parts | Where-Object { @($t.blockClasses.PSObject.Properties.Name) -contains $_ })
            if ($present.Count -eq $r.parts.Count) { $score += 2 }
        }
    }
    if ($t.capabilities.hasProcessFlow) { $score += 4; $notes.Add('has connectors to clone') }
    if ($t.capabilities.hasProcessFlow -and $t.connectorCount -ge 3) { $score += 2 }
    if ($t.blockCount -ge 4) { $score += 1 }
    if ($t.capabilities.hasDeclarations) { $score += 1 }
    if ($t.classCount -gt 1) { $score -= 1; $notes.Add('extra agent classes must be kept or removed by hand') }
    $ranked.Add([pscustomobject]@{ template = $t; score = $score; notes = $notes })
}
$rankedSorted = @($ranked | Sort-Object -Property @{ Expression = 'score'; Descending = $true }, @{ Expression = { $_.template.blockCount }; Descending = $true })

$chosen = $null
if (-not [string]::IsNullOrWhiteSpace($Template)) {
    $chosen = @($index.templates | Where-Object { $_.file -eq $Template -or $_.name -eq $Template }) | Select-Object -First 1
    if ($null -eq $chosen) { throw "template '$Template' is not in catalog\index.json" }
}
else {
    $chosen = $rankedSorted[0].template
}

# The donor must be able to host connectors: Add-Connector clones a real <Connector>.
$donorHasConnectors = $chosen.connectorCount -gt 0

# ---------------------------------------------------------------- build the operation plan
$ops = New-Object System.Collections.Generic.List[object]
function Add-Op {
    param([string]$Kind, [string]$Target, [string]$Detail, $Data)
    $ops.Add([pscustomobject]@{ index = $ops.Count + 1; kind = $Kind; target = $Target; detail = $Detail; data = $Data })
}

# Each spec block becomes one or more concrete blocks; this map is what the wiring uses.
$blockPlan = [ordered]@{}
$layout = @{ col = 0; row = 0 }

foreach ($b in $spec.blocks) {
    $req = $requirements | Where-Object { $_.type -eq $b.type } | Select-Object -First 1
    $entry = [ordered]@{
        specName = $b.name
        type     = $b.type
        kind     = $req.kind
        blocks   = @()
        inBlock  = $null
        outBlock = $null
        pools    = @($b.pools)
        delay    = $b.delay
    }

    $x = 40 + (60 * $layout.col)
    $y = 40 + (90 * $layout.row)
    $layout.col++
    if ($layout.col -ge 14) { $layout.col = 0; $layout.row++ }

    switch ($req.kind) {
        'direct' {
            $proto = Get-PrototypeString $b.type
            Add-Op 'block' $b.name ("clone {0} from {1}" -f $b.type, $proto) @{ type = $b.type; name = $b.name; from = $proto; x = $x; y = $y }
            $entry.blocks = @($b.name)
            $entry.inBlock = $b.name
            $entry.outBlock = $b.name
            if ($null -ne $b.delay -and $b.type -eq 'Delay') {
                Add-Op 'parameter' $b.name ("delayTime = {0}" -f $b.delay) @{ block = $b.name; parameter = 'delayTime'; value = $b.delay; unit = $spec.settings.timeUnit; unitClass = 'TimeUnits' }
            }
        }
        'composite' {
            $seize = $b.name + '_seize'
            $delay = $b.name + '_delay'
            $release = $b.name + '_release'
            Add-Op 'block' $seize ("clone Seize (entry of the {0} service)" -f $b.type) @{ type = 'Seize'; name = $seize; from = (Get-PrototypeString 'Seize'); x = $x; y = $y }
            Add-Op 'block' $delay 'clone Delay (work content)' @{ type = 'Delay'; name = $delay; from = (Get-PrototypeString 'Delay'); x = $x + 20; y = $y + 50 }
            Add-Op 'block' $release ("clone Release (exit of the {0} service)" -f $b.type) @{ type = 'Release'; name = $release; from = (Get-PrototypeString 'Release'); x = $x + 20; y = $y + 100 }
            Add-Op 'connector' "$seize -> $delay" 'in -> in' @{ from = $seize; fromPort = 'out'; to = $delay; toPort = 'in' }
            Add-Op 'connector' "$delay -> $release" 'out -> in' @{ from = $delay; fromPort = 'out'; to = $release; toPort = 'in' }
            if ($entry.pools.Count -gt 0) {
                $set = '{ { ' + ($entry.pools -join ', ') + ' } }'
                Add-Op 'parameter' $seize ("resourceSets = {0}" -f $set) @{ block = $seize; parameter = 'resourceSets'; value = $set; unit = $null }
            }
            if ($null -ne $b.delay) {
                Add-Op 'parameter' $delay ("delayTime = {0}" -f $b.delay) @{ block = $delay; parameter = 'delayTime'; value = $b.delay; unit = $spec.settings.timeUnit; unitClass = 'TimeUnits' }
            }
            $entry.blocks = @($seize, $delay, $release)
            $entry.inBlock = $seize
            $entry.outBlock = $release
        }
        default {
            Add-Op 'unsupported' $b.name $req.reason $null
        }
    }
    $blockPlan[$b.name] = $entry
}

# pools: a ResourcePool block per spec pool
if (@($spec.pools).Count -gt 0) {
    foreach ($p in $spec.pools) {
        Add-Op 'block' $p.name ("clone ResourcePool (capacity {0})" -f $p.capacity) @{ type = 'ResourcePool'; name = $p.name; from = (Get-PrototypeString 'ResourcePool'); x = 40; y = 260 + (60 * [int]$spec.pools.IndexOf($p)) }
        if ($null -ne $p.capacity) {
            Add-Op 'parameter' $p.name ("capacity = {0}" -f $p.capacity) @{ block = $p.name; parameter = 'capacity'; value = ([string][int]$p.capacity); unit = $null }
        }
    }
}

# wiring: only edges whose two ends were actually created
$edgeCount = 0
foreach ($c in $spec.connections) {
    $fromEntry = $blockPlan[$c.from]
    $toEntry = $blockPlan[$c.to]
    if ($null -eq $fromEntry -or $null -eq $toEntry) { continue }
    if ($null -eq $fromEntry.outBlock -or $null -eq $toEntry.inBlock) { continue }

    # a labelled edge means conditional routing, which only SelectOutput can express
    if ($null -ne $c.condition -or $null -ne $c.probability) {
        $bits = @()
        if ($null -ne $c.condition) { $bits += ('condition=' + $c.condition) }
        if ($null -ne $c.probability) { $bits += ('p=' + $c.probability) }
        Add-Op 'unsupported' ("{0} -> {1}" -f $c.from, $c.to) `
        ('conditional edge [' + ($bits -join ', ') + '] needs a SelectOutput block, which the library does not have')
        continue
    }

    $edgeCount++
    Add-Op 'connector' ("{0} -> {1}" -f $c.from, $c.to) ('{0}.out -> {1}.in' -f $fromEntry.outBlock, $toEntry.inBlock) `
        @{ from = $fromEntry.outBlock; fromPort = 'out'; to = $toEntry.inBlock; toPort = 'in' }
}

# experiment
if ($null -ne $spec.settings) {
    $seed = if ($null -ne $spec.settings.seed) { [string]$spec.settings.seed } else { '12345' }
    $final = if ($null -ne $spec.settings.modelTimeHours) { [string][double]$spec.settings.modelTimeHours } else { '100' }
    Add-Op 'experiment' 'Simulation' ("seed {0}, stop at {1} {2}" -f $seed, $final, $spec.settings.timeUnit)
}

# the plan decides whether the model can be built at all
$blocked = @($ops | Where-Object { $_.kind -eq 'unsupported' }).Count -gt 0
$pkg = ($ModelName -replace '[^A-Za-z0-9]', '').ToLower()
$specSha = (Get-FileHash -LiteralPath $SpecGraph -Algorithm SHA256).Hash
$templatePath = Join-Path $repoRoot ('templates\' + ($chosen.file -replace '/', '\'))

# ---------------------------------------------------------------- PLAN.md
function New-PlanMarkdown {
    $sb = New-Object System.Text.StringBuilder
    $PlanLine = { param($s) [void]$sb.AppendLine([string]$s) }

    & $PlanLine ('# PLAN - {0}' -f $ModelName)
    & $PlanLine ''
    & $PlanLine ('Generated {0} by `scripts\New-ModelFromTemplate.ps1`.' -f (Get-Date).ToString('yyyy-MM-dd HH:mm'))
    & $PlanLine ''
    & $PlanLine ('* spec graph: `{0}` (sha256 {1})' -f $SpecGraph, $specSha)
    & $PlanLine ('* catalog   : `catalog\index.json`, `catalog\_capability_matrix.json`')
    & $PlanLine ('* status    : **{0}**' -f $(if ($blocked) { 'BLOCKED - the library cannot express the whole specification' } else { 'READY - every requirement maps to a cloneable block' }))
    & $PlanLine ''
    & $PlanLine '## 1. Requirements against the library'
    & $PlanLine ''
    & $PlanLine '| Spec block type | Count | Resolution | Detail |'
    & $PlanLine '|---|---|---|---|'
    foreach ($r in $requirements) {
        $n = 1
        if ($null -ne $spec.blockTypes -and @($spec.blockTypes.PSObject.Properties.Name) -contains $r.type) { $n = $spec.blockTypes.($r.type) }
        & $PlanLine ('| `{0}` | {1} | {2} | {3} |' -f $r.type, $n, $r.kind, $r.reason)
    }
    & $PlanLine ''
    & $PlanLine '## 2. Template ranking'
    & $PlanLine ''
    & $PlanLine '| Template | Score | Blocks | Connectors | Time unit | Notes |'
    & $PlanLine '|---|---|---|---|---|---|'
    foreach ($r in $rankedSorted) {
        $mark = if ($r.template.file -eq $chosen.file) { ' **<- chosen**' } else { '' }
        & $PlanLine ('| `{0}`{1} | {2} | {3} | {4} | {5} | {6} |' -f $r.template.file, $mark, $r.score, $r.template.blockCount, $r.template.connectorCount, $r.template.timeUnit, ($r.notes -join '; '))
    }
    & $PlanLine ''
    & $PlanLine ('Chosen donor: `{0}`' -f $chosen.file)
    & $PlanLine ''
    & $PlanLine ('## 3. Planned operations ({0})' -f $ops.Count)
    & $PlanLine ''
    & $PlanLine '| # | Kind | Target | Detail |'
    & $PlanLine '|---|---|---|---|'
    foreach ($o in $ops) { & $PlanLine ('| {0} | {1} | `{2}` | {3} |' -f $o.index, $o.kind, $o.target, ($o.detail -replace '\|', '/')) }
    & $PlanLine ''
    $bad = @($ops | Where-Object { $_.kind -eq 'unsupported' })
    if ($bad.Count -gt 0) {
        & $PlanLine ('## 4. Unsupported requirements ({0})' -f $bad.Count)
        & $PlanLine ''
        foreach ($o in $bad) { & $PlanLine ('* `{0}`: {1}' -f $o.target, $o.detail) }
        & $PlanLine ''
        & $PlanLine 'Nothing was written. To unblock, drop a real .alp that contains these blocks into'
        & $PlanLine '`templates\`, then re-run the pipeline:'
        & $PlanLine ''
        & $PlanLine '    powershell -NoProfile -File scripts\Get-AlpInventory.ps1'
        & $PlanLine '    powershell -NoProfile -File scripts\Build-Catalog.ps1'
        & $PlanLine '    powershell -NoProfile -File scripts\New-ModelFromTemplate.ps1'
        & $PlanLine ''
    }
    & $PlanLine '## 5. Manual steps that the generator never does'
    & $PlanLine ''
    & $PlanLine '* Open the project in AnyLogic and check that it compiles (this tooling cannot compile).'
    & $PlanLine '* Draw the presentation geometry; block positions are only approximate.'
    & $PlanLine '* Attach the shift `Schedule` to the pools (no Schedule block exists in the library).'
    & $PlanLine '* Add failures, statistics and agent statecharts if the specification asks for them.'
    & $PlanLine ''
    return $sb.ToString()
}

$planPath = Join-Path $modelDir 'PLAN.md'
if (-not (Test-Path -LiteralPath $modelDir)) { New-Item -ItemType Directory -Path $modelDir -Force | Out-Null }
$planText = New-PlanMarkdown
[System.IO.File]::WriteAllText($planPath, $planText, (New-Object System.Text.UTF8Encoding($false)))
Write-Host ("plan        : {0}" -f $planPath)
Write-Host ("status      : {0}" -f $(if ($blocked) { 'BLOCKED' } else { 'READY' }))
Write-Host ("template    : {0}" -f $chosen.file)
Write-Host ("operations  : {0} ({1} unsupported)" -f $ops.Count, @($ops | Where-Object { $_.kind -eq 'unsupported' }).Count)

if ($blocked) {
    Write-Host ''
    Write-Host 'The library cannot express every block of this specification, so no .alp was written.'
    Write-Host 'See section 4 of PLAN.md.'
    exit 2
}

if (-not $Apply) {
    Write-Host ''
    Write-Host 'Dry run only. Re-run with -Apply to write the project.'
    exit 0
}

# ---------------------------------------------------------------- apply
function ConvertTo-TimeUnit {
    param([string]$Text)
    if ([string]::IsNullOrWhiteSpace($Text)) { return $null }
    switch ($Text.Trim().ToLower()) {
        'hour' { return 'HOUR' }
        'hours' { return 'HOUR' }
        'minute' { return 'MINUTE' }
        'minutes' { return 'MINUTE' }
        'second' { return 'SECOND' }
        'seconds' { return 'SECOND' }
        'day' { return 'DAY' }
        'days' { return 'DAY' }
        'week' { return 'WEEK' }
        'weeks' { return 'WEEK' }
        default { return $null }
    }
}

Write-Host ''
Write-Host '--- applying the plan'
$ctx = New-AlpProject -From $templatePath -To $alpPath -ModelName $ModelName -JavaPackage $pkg -Force:$Force
Clear-Blocks -Context $ctx | Out-Null

$timeUnit = ConvertTo-TimeUnit $spec.settings.timeUnit
foreach ($o in $ops) {
    switch ($o.kind) {
        'block' {
            Add-Block -Context $ctx -Type $o.data.type -Name $o.data.name -From $o.data.from -X $o.data.x -Y $o.data.y | Out-Null
        }
        'connector' {
            Add-Connector -Context $ctx -FromBlock $o.data.from -FromPort $o.data.fromPort -ToBlock $o.data.to -ToPort $o.data.toPort | Out-Null
        }
        'parameter' {
            $setArgs = @{
                Context   = $ctx
                Block     = $o.data.block
                Parameter = $o.data.parameter
                Value     = $o.data.value
            }
            if (-not [string]::IsNullOrWhiteSpace($o.data.unit) -and $null -ne $timeUnit) { $setArgs['Unit'] = $timeUnit }
            if (-not [string]::IsNullOrWhiteSpace($o.data.unitClass)) { $setArgs['UnitClass'] = $o.data.unitClass }
            Set-BlockParameter @setArgs | Out-Null
        }
        'unsupported' { throw ("refusing to skip an unsupported requirement: {0} - {1}" -f $o.target, $o.detail) }
        'experiment' { }   # applied once, after the whole flow exists
        default { throw ("unknown operation kind '{0}'" -f $o.kind) }
    }
}

$seed = if ($null -ne $spec.settings.seed) { [string]$spec.settings.seed } else { '12345' }
$finalTime = if ($null -ne $spec.settings.modelTimeHours) { [string][double]$spec.settings.modelTimeHours } else { $null }
# The stop condition stays exactly as the donor wrote it: this library only contains "Never"
# and "Stop at specified date", so the enum for "stop at specified time" would have to be
# invented. It is listed as a manual step instead.
Set-Experiment -Context $ctx -Seed $seed -FinalTime $finalTime | Out-Null

Save-Alp -Context $ctx -Backup | Out-Null
$gateResults = Test-Alp -Context $ctx -ThrowOnFailure
$summary = Get-AlpSummary -Context $ctx
$alpSha = (Get-FileHash -LiteralPath $alpPath -Algorithm SHA256).Hash

$manualSteps = @(
    ('Open the project in AnyLogic {0} and press Build - this tooling cannot compile a model.' -f $chosen.anylogicVersion),
    ('In the experiment, set the stop condition so that the run ends at {0} {1}.' -f $spec.settings.modelTimeHours, $spec.settings.timeUnit),
    'Attach the shift Schedule to the resource pools (no Schedule block exists in the library).',
    'Draw or adjust the presentation geometry; the generated coordinates are a simple layout.',
    'Add the logic that depends on agent attributes and on the quality split probabilities.',
    'Add failures, statistics elements and statecharts where the specification asks for them.'
)

# ---------------------------------------------------------------- README.md
$doc = New-Object System.Text.StringBuilder
$ReadmeLine = { param($s) [void]$doc.AppendLine([string]$s) }

& $ReadmeLine ('# {0}' -f $ModelName)
& $ReadmeLine ''
& $ReadmeLine ('Generated {0} from `{1}` - **not opened in AnyLogic yet**.' -f (Get-Date).ToString('yyyy-MM-dd'), $SpecGraph)
& $ReadmeLine ''
& $ReadmeLine '## What it is'
& $ReadmeLine ''
& $ReadmeLine ('A Process Modelling Library model with {0} blocks, {1} connectors and {2} resource pools,' -f $summary.blocks, $summary.connectors, @($spec.pools).Count)
& $ReadmeLine ('built by cloning existing blocks from `{0}`.' -f $chosen.file)
& $ReadmeLine ''
& $ReadmeLine '## How to open and run'
& $ReadmeLine ''
& $ReadmeLine ('1. Open AnyLogic and choose *File > Open* on `{0}`.' -f (Split-Path -Leaf $alpPath))
& $ReadmeLine '2. Press *Build* to compile the model.'
& $ReadmeLine '3. Run the `Simulation` experiment.'
& $ReadmeLine ''
& $ReadmeLine '## Blocks: specification name -> generated blocks'
& $ReadmeLine ''
& $ReadmeLine '| Spec block | Type | Resolution | Generated blocks |'
& $ReadmeLine '|---|---|---|---|'
foreach ($k in $blockPlan.Keys) {
    $e = $blockPlan[$k]
    & $ReadmeLine ('| `{0}` | {1} | {2} | {3} |' -f $e.specName, $e.type, $e.kind, (($e.blocks | ForEach-Object { '`' + $_ + '`' }) -join ', '))
}
& $ReadmeLine ''
& $ReadmeLine '## Resource pools'
& $ReadmeLine ''
& $ReadmeLine '| Pool | Capacity in the model | Shift in the specification |'
& $ReadmeLine '|---|---|---|'
foreach ($p in $spec.pools) {
    & $ReadmeLine ('| `{0}` | {1} | {2} |' -f $p.name, $p.capacity, $(if ($p.shift) { $p.shift } else { 'none' }))
}
& $ReadmeLine ''
& $ReadmeLine '## Experiment'
& $ReadmeLine ''
& $ReadmeLine ('* seed: `{0}`' -f $seed)
& $ReadmeLine ('* model time unit: `{0}`' -f $spec.settings.timeUnit)
& $ReadmeLine ('* final time written: `{0}` (the stop condition itself must be selected in AnyLogic)' -f $finalTime)
& $ReadmeLine ''
& $ReadmeLine '## Deviations from the specification'
& $ReadmeLine ''
$deviations = @($requirements | Where-Object { $_.kind -ne 'direct' })
if ($deviations.Count -eq 0) { & $ReadmeLine 'None: every block type exists in the library.' }
else { foreach ($d in $deviations) { & $ReadmeLine ('* `{0}`: {1}' -f $d.type, $d.reason) } }
& $ReadmeLine ''
& $ReadmeLine '## Manual steps'
& $ReadmeLine ''
foreach ($m in $manualSteps) { & $ReadmeLine ('* ' + $m) }
& $ReadmeLine ''
[System.IO.File]::WriteAllText((Join-Path $modelDir 'README.md'), $doc.ToString(), (New-Object System.Text.UTF8Encoding($false)))

# ---------------------------------------------------------------- VALIDATION.md
$val = New-Object System.Text.StringBuilder
$ValidLine = { param($s) [void]$val.AppendLine([string]$s) }
& $ValidLine ('# VALIDATION - {0}' -f $ModelName)
& $ValidLine ''
& $ValidLine '## Compile status'
& $ValidLine ''
& $ValidLine '**NOT COMPILED IN ANYLOGIC.** The file was produced by XML editing on top of a real'
& $ValidLine 'AnyLogic project and passed the structural gates below. Only AnyLogic can confirm that'
& $ValidLine 'the model compiles and runs.'
& $ValidLine ''
& $ValidLine '## Gates'
& $ValidLine ''
& $ValidLine '| Gate | Result | Detail |'
& $ValidLine '|---|---|---|'
foreach ($g in $gateResults) {
    & $ValidLine ('| {0} | {1} | {2} |' -f $g.gate, $(if ($g.ok) { 'PASS' } else { 'FAIL' }), ($g.detail -replace '\|', '/'))
}
& $ValidLine ''
& $ValidLine '## Structure produced'
& $ValidLine ''
& $ValidLine '| Item | Value |'
& $ValidLine '|---|---|'
& $ValidLine ('| model name | `{0}` |' -f $summary.modelName)
& $ValidLine ('| classes | {0} |' -f $summary.classes)
& $ValidLine ('| blocks | {0} |' -f $summary.blocks)
& $ValidLine ('| connectors | {0} |' -f $summary.connectors)
& $ValidLine ('| operations applied | {0} |' -f $ops.Count)
& $ValidLine ('| sha256 | `{0}` |' -f $alpSha)
& $ValidLine ''
& $ValidLine '## Not validated'
& $ValidLine ''
& $ValidLine '* Java compilation of action code (this run generates no action code).'
& $ValidLine '* Behaviour: lead time, WIP and throughput against the analytical benchmark.'
& $ValidLine '* Presentation: block layout and animation.'
& $ValidLine ''
& $ValidLine '## Manual steps'
& $ValidLine ''
foreach ($m in $manualSteps) { & $ValidLine ('* ' + $m) }
& $ValidLine ''
[System.IO.File]::WriteAllText((Join-Path $modelDir 'VALIDATION.md'), $val.ToString(), (New-Object System.Text.UTF8Encoding($false)))

# ---------------------------------------------------------------- GENERATED.md
$manifest = New-Object System.Text.StringBuilder
$ManifestLine = { param($s) [void]$manifest.AppendLine([string]$s) }
& $ManifestLine ('# GENERATED - {0}' -f $ModelName)
& $ManifestLine ''
& $ManifestLine '| Field | Value |'
& $ManifestLine '|---|---|'
& $ManifestLine ('| model | `{0}` |' -f $ModelName)
& $ManifestLine ('| generated | {0} |' -f (Get-Date).ToString('yyyy-MM-dd HH:mm:ss'))
& $ManifestLine '| tool | `scripts\New-ModelFromTemplate.ps1` |'
& $ManifestLine ('| spec graph | `{0}` |' -f $SpecGraph)
& $ManifestLine ('| spec sha256 | `{0}` |' -f $specSha)
& $ManifestLine ('| template | `{0}` |' -f $chosen.file)
& $ManifestLine ('| template sha256 | `{0}` |' -f $chosen.sha256)
& $ManifestLine ('| template AnyLogic version | {0} |' -f $chosen.anylogicVersion)
& $ManifestLine ('| operations applied | {0} |' -f $ops.Count)
& $ManifestLine ('| model sha256 | `{0}` |' -f $alpSha)
& $ManifestLine ''
& $ManifestLine '## Files'
& $ManifestLine ''
& $ManifestLine '| File | Bytes | sha256 |'
& $ManifestLine '|---|---|---|'
foreach ($f in (Get-ChildItem -LiteralPath $modelDir -File | Sort-Object Name)) {
    & $ManifestLine ('| `{0}` | {1} | `{2}` |' -f $f.Name, $f.Length, (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash)
}
& $ManifestLine ''
& $ManifestLine '## Deviations'
& $ManifestLine ''
if ($deviations.Count -eq 0) { & $ManifestLine 'None.' }
else { foreach ($d in $deviations) { & $ManifestLine ('* `{0}`: {1}' -f $d.type, $d.reason) } }
& $ManifestLine ''
[System.IO.File]::WriteAllText((Join-Path $modelDir 'GENERATED.md'), $manifest.ToString(), (New-Object System.Text.UTF8Encoding($false)))

Write-Host ''
Write-Host ('written     : {0}' -f $alpPath)
Write-Host ('written     : {0}' -f (Join-Path $modelDir 'README.md'))
Write-Host ('written     : {0}' -f (Join-Path $modelDir 'VALIDATION.md'))
Write-Host ('written     : {0}' -f (Join-Path $modelDir 'GENERATED.md'))
Write-Host ('sha256      : {0}' -f $alpSha)
Write-Host 'compile     : NOT COMPILED IN ANYLOGIC'


