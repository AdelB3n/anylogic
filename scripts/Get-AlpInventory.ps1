#Requires -Version 5.1
<#
.SYNOPSIS
    Reads the AnyLogic projects in templates\ and writes a machine readable inventory.

.DESCRIPTION
    templates\ is READ-ONLY for this script: files are opened, parsed and closed. Nothing in
    templates\ is written, renamed or deleted.

    The inventory is the only place where facts about the template library are stated, so that
    Build-Catalog.ps1, AlpEdit.ps1 and New-ModelFromTemplate.ps1 never have to guess. Every
    value below was verified against the real files in templates\ and is copied verbatim.

    Verified layout of a .alp workspace file (AnyLogic 8.x):

        <AnyLogicWorkspace WorkspaceVersion AlpVersion AnyLogicVersion>
          <Model>
            <Id> <Name> <EngineVersion> <JavaPackageName> <ModelTimeUnit>
            <ActiveObjectClasses>
              <ActiveObjectClass>                 <- a class; the first one is Main
                <Id> <Name> <FlowChartsUsage>
                <Variables>                       <- optional container
                  <Variable Class="Parameter">    <- declares a parameter
                    <Name>
                    <Properties ModificatorType="STATIC">
                      <Type>double</Type>         <- the declared TYPE lives here
                      <UnitType>NONE</UnitType>
                      <DefaultValue Class="CodeValue"><Code>0.01</Code></DefaultValue>
                    </Properties>
                  </Variable>
                </Variables>
                <Functions><Function><Name>...<ReturnType>...<Parameters><Parameter>..</Function></Functions>
                <Connectors><Connector>...</Connector></Connectors>
                <AgentLinks><AgentLink>...</AgentLink></AgentLinks>
                <EmbeddedObjects>
                  <EmbeddedObject>                <- one block / agent population instance
                    <Id> <Name> <X> <Y>
                    <ActiveObjectClass><PackageName/><ClassName/></ActiveObjectClass>
                    <Parameters><Parameter><Name/><Value Class="CodeValue"/></Parameter></Parameters>
                    <ReplicationFlag> <Replication> <CollectionType>
                  </EmbeddedObject>
                </EmbeddedObjects>
                <StatechartElements>...</StatechartElements>
              </ActiveObjectClass>
            </ActiveObjectClasses>
            <Experiments><SimulationExperiment ActiveObjectClassId="..."/></Experiments>
          </Model>
        </AnyLogicWorkspace>

    Two traps this script avoids (both cost a debugging session before):

    1. PowerShell's XML adapter resolves $element.Name to a CHILD <Name> element when the
       element has one. Every tag test therefore goes through XPath with local-name().
    2. $node.SelectNodes('ActiveObjectClasses/ActiveObjectClass') is exact, whereas
       //ActiveObjectClass also matches <ActiveObjectClass><ClassName> type references and
       presentation stubs (60 vs 6 hits in this library). Only the exact path defines classes.

.PARAMETER Root
    Folder searched recursively for *.alp. Defaults to ..\templates.

.PARAMETER OutJson
    Raw inventory destination. Defaults to ..\catalog\_raw_alp_inventory.json.

.PARAMETER PortVocabularyJson
    Port vocabulary destination. Defaults to ..\catalog\_port_vocabulary.json.

.EXAMPLE
    .\Get-AlpInventory.ps1
    .\Get-AlpInventory.ps1 -Root ..\templates -OutJson ..\catalog\_raw_alp_inventory.json
#>
[CmdletBinding()]
param(
    [string]$Root,
    [string]$OutJson,
    [string]$PortVocabularyJson
)

$ErrorActionPreference = 'Stop'

# $PSScriptRoot is not populated while parameters are being bound when the script is launched
# with -File, so the defaults are resolved here instead of in the param block.
$scriptDir = $PSCommandPath
if ([string]::IsNullOrEmpty($scriptDir)) { $scriptDir = $MyInvocation.MyCommand.Path }
if ([string]::IsNullOrEmpty($scriptDir)) { $scriptDir = (Get-Location).Path }
$scriptDir = Split-Path -Parent $scriptDir
if ([string]::IsNullOrEmpty($Root)) { $Root = Join-Path $scriptDir '..\templates' }
if ([string]::IsNullOrEmpty($OutJson)) { $OutJson = Join-Path $scriptDir '..\catalog\_raw_alp_inventory.json' }
if ([string]::IsNullOrEmpty($PortVocabularyJson)) { $PortVocabularyJson = Join-Path $scriptDir '..\catalog\_port_vocabulary.json' }

# Backups and sidecars that must never be inventoried as if they were templates.
$excludePatterns = @('*.original.alp', '*.bak', '*.backup.alp', '*.tmp.alp')

# ---------------------------------------------------------------- xml helpers
function Get-One {
    param($Node, [string]$XPath)
    if ($null -eq $Node) { return $null }
    return $Node.SelectSingleNode($XPath)
}

function Get-All {
    param($Node, [string]$XPath)
    if ($null -eq $Node) { return @() }
    return @($Node.SelectNodes($XPath))
}

function Get-ElementText {
    param($Node, [string]$Tag)
    if ($null -eq $Node) { return $null }
    $el = $Node.SelectSingleNode("*[local-name()='$Tag']")
    if ($null -eq $el) { return $null }
    $t = $el.InnerText
    if ([string]::IsNullOrEmpty($t)) { return $null }
    $t = $t.Trim()
    if ($t.Length -eq 0) { return $null }
    return $t
}

function Get-Attribute {
    param($Node, [string]$Name)
    if ($null -eq $Node) { return $null }
    if (-not $Node.HasAttribute($Name)) { return $null }
    $v = $Node.GetAttribute($Name)
    if ([string]::IsNullOrEmpty($v)) { return $null }
    return $v
}

function Get-ParentChain {
    param($Node)
    $parts = New-Object System.Collections.Generic.List[string]
    $p = $Node.ParentNode
    while ($null -ne $p -and $p -is [System.Xml.XmlElement]) {
        $parts.Insert(0, $p.LocalName)
        $p = $p.ParentNode
    }
    return ($parts -join '/')
}

function Get-ChildTags {
    param($Node)
    if ($null -eq $Node) { return @() }
    return @($Node.SelectNodes('*') | ForEach-Object { $_.LocalName })
}

# A <Value> child carries its own type: CodeValue, CodeUnitValue, Double, EntityCodeValue.
# The shape is always { valueClass, code, unit } - never invented, only copied.
function ConvertFrom-ValueElement {
    param($ValueElement)
    if ($null -eq $ValueElement) { return $null }
    $childTags = @($ValueElement.SelectNodes('*') | ForEach-Object { $_.LocalName })
    $entry = [ordered]@{
        valueClass = Get-Attribute $ValueElement 'Class'
        code       = (Get-ElementText $ValueElement 'Code')
        unit       = $null
        unitClass  = $null
        entityClass = $null
        valueTags  = $childTags
    }
    $codeNode = $ValueElement.SelectSingleNode("*[local-name()='Code']")
    if ($null -ne $codeNode -and $null -eq $entry.code) { $entry.code = $codeNode.InnerText }
    $unitNode = $ValueElement.SelectSingleNode("*[local-name()='Unit']")
    if ($null -ne $unitNode) {
        $entry.unit = $unitNode.InnerText.Trim()
        $entry.unitClass = Get-Attribute $unitNode 'Class'
    }
    # EntityCodeValue points at an agent class instead of carrying code:
    # <EntityEmbeddedObject><ActiveObjectClass><ClassName>Palete</ClassName>...
    $ent = $ValueElement.SelectSingleNode(".//*[local-name()='EntityEmbeddedObject']/*[local-name()='ActiveObjectClass']/*[local-name()='ClassName']")
    if ($null -ne $ent) { $entry.entityClass = $ent.InnerText.Trim() }
    # plain leaf value (no child elements at all) - safe to take the text
    if ($null -eq $entry.code -and $childTags.Count -eq 0) { $entry.code = $ValueElement.InnerText.Trim() }
    return $entry
}

function Get-ParameterValue {
    param($ParameterNode)
    if ($null -eq $ParameterNode) { return $null }
    $v = $ParameterNode.SelectSingleNode("*[local-name()='Value']")
    if ($null -eq $v) { return $null }
    return ConvertFrom-ValueElement $v
}

# Declarations: <Variable Class="Parameter|Variable|..."> with the real type inside
# <Properties><Type>. There is no <Parameter> tag at class level in any template.
function Read-Declaration {
    param($VariableNode)
    $props = $VariableNode.SelectSingleNode("*[local-name()='Properties']")
    $default = $null
    $type = $null
    $unitType = $null
    $modificator = $null
    if ($null -ne $props) {
        $type = Get-ElementText $props 'Type'
        $unitType = Get-ElementText $props 'UnitType'
        $modificator = Get-Attribute $props 'ModificatorType'
        $dv = $props.SelectSingleNode("*[local-name()='DefaultValue']")
        if ($null -ne $dv) { $default = ConvertFrom-ValueElement $dv }
        $iv = $props.SelectSingleNode("*[local-name()='InitialValue']")
        if ($null -ne $iv -and $null -eq $default) { $default = ConvertFrom-ValueElement $iv }
    }
    $editor = $null
    $ed = $VariableNode.SelectSingleNode(".//*[local-name()='ParameterEditor']/*[local-name()='EditorContolType']")
    if ($null -ne $ed) { $editor = $ed.InnerText.Trim() }
    return [ordered]@{
        kind        = Get-Attribute $VariableNode 'Class'
        name        = Get-ElementText $VariableNode 'Name'
        id          = Get-ElementText $VariableNode 'Id'
        type        = $type
        unitType    = $unitType
        modificator = $modificator
        default     = if ($null -ne $default) { $default.code } else { $null }
        defaultValueClass = if ($null -ne $default) { $default.valueClass } else { $null }
        editor      = $editor
        propertyTags = (Get-ChildTags $props)
    }
}

# Blocks: only direct children of <EmbeddedObjects> are blocks. Nested <EmbeddedObject>
# elements also exist under <Presentation>/.../<PolygonNode> and under
# <Parameter><Value><EntityEmbeddedObject>, and those are NOT blocks.
function Read-Block {
    param($BlockNode, [string]$OwnerClassName)
    $type = $BlockNode.SelectSingleNode("*[local-name()='ActiveObjectClass']")
    $configured = [ordered]@{}
    $parameterNames = New-Object System.Collections.Generic.List[string]
    $hookNames = New-Object System.Collections.Generic.List[string]
    foreach ($p in (Get-All $BlockNode "Parameters/Parameter")) {
        $pname = Get-ElementText $p 'Name'
        if ($null -eq $pname) { continue }
        $parameterNames.Add($pname)
        $val = Get-ParameterValue $p
        if ($null -ne $val) {
            $configured[$pname] = $val
            if ($pname -like 'on*') { $hookNames.Add($pname) }
        }
    }
    $repNode = $BlockNode.SelectSingleNode("*[local-name()='Replication']")
    $repCount = $null
    if ($null -ne $repNode) { $repCount = ConvertFrom-ValueElement $repNode }
    return [ordered]@{
        name              = Get-ElementText $BlockNode 'Name'
        id                = Get-ElementText $BlockNode 'Id'
        class             = Get-ElementText $type 'ClassName'
        package           = Get-ElementText $type 'PackageName'
        ownerClass        = $OwnerClassName
        replicaFlag       = Get-ElementText $BlockNode 'ReplicationFlag'
        replication       = if ($null -ne $repCount) { $repCount.code } else { $null }
        collectionType    = Get-ElementText $BlockNode 'CollectionType'
        x                 = Get-ElementText $BlockNode 'X'
        y                 = Get-ElementText $BlockNode 'Y'
        parameterCount    = $parameterNames.Count
        parameterNames    = $parameterNames
        configuredParameters = $configured
        actionHooks       = $hookNames
        genericParameterSubstitutes = @(Get-All $BlockNode "GenericParameterSubstitute/GenericParameterSubstituteReference" |
            ForEach-Object { Get-ElementText $_ 'ItemName' })
    }
}

# Connectors are name based: Source/TargetEmbeddedObjectReference/ItemName is the block,
# Source/TargetConnectableItemReference/ItemName is the port. No numeric ids to resolve.
function Read-Connector {
    param($ConnectorNode)
    $srcObj = $ConnectorNode.SelectSingleNode("*[local-name()='SourceEmbeddedObjectReference']")
    $trgObj = $ConnectorNode.SelectSingleNode("*[local-name()='TargetEmbeddedObjectReference']")
    $srcPort = $ConnectorNode.SelectSingleNode("*[local-name()='SourceConnectableItemReference']")
    $trgPort = $ConnectorNode.SelectSingleNode("*[local-name()='TargetConnectableItemReference']")
    return [ordered]@{
        id              = Get-ElementText $ConnectorNode 'Id'
        name            = Get-ElementText $ConnectorNode 'Name'
        sourceBlock     = Get-ElementText $srcObj 'ItemName'
        sourceClass     = Get-ElementText $srcObj 'ClassName'
        sourcePort      = Get-ElementText $srcPort 'ItemName'
        sourcePortOwner = Get-ElementText $srcPort 'ClassName'
        targetBlock     = Get-ElementText $trgObj 'ItemName'
        targetClass     = Get-ElementText $trgObj 'ClassName'
        targetPort      = Get-ElementText $trgPort 'ItemName'
        targetPortOwner = Get-ElementText $trgPort 'ClassName'
    }
}

function Read-Experiment {
    param($ExperimentNode, [string]$ModelTimeUnit)
    $mtp = $ExperimentNode.SelectSingleNode("*[local-name()='ModelTimeProperties']")
    $timeProps = [ordered]@{}
    if ($null -ne $mtp) {
        foreach ($c in $mtp.SelectNodes('*')) { $timeProps[$c.LocalName] = $c.InnerText.Trim() }
    }
    return [ordered]@{
        kind                = $ExperimentNode.LocalName
        name                = Get-ElementText $ExperimentNode 'Name'
        id                  = Get-ElementText $ExperimentNode 'Id'
        activeObjectId      = Get-Attribute $ExperimentNode 'ActiveObjectClassId'
        seed                = Get-ElementText $ExperimentNode 'SeedValue'
        rngType             = Get-ElementText $ExperimentNode 'RandomNumberGenerationType'
        stopOption          = Get-ElementText $mtp 'StopOption'
        finalTime           = Get-ElementText $mtp 'FinalTime'
        modelTimeUnit       = $ModelTimeUnit
        modelTimeProperties = $timeProps
    }
}

function Read-Class {
    param($ClassNode)

    $name = Get-ElementText $ClassNode 'Name'
    $id = Get-ElementText $ClassNode 'Id'

    $declarations = New-Object System.Collections.Generic.List[object]
    foreach ($vh in (Get-All $ClassNode 'Variables')) {
        foreach ($v in (Get-All $vh 'Variable')) { $declarations.Add((Read-Declaration $v)) }
    }

    $functions = New-Object System.Collections.Generic.List[object]
    foreach ($f in (Get-All $ClassNode "Functions/Function")) {
        $code = $f.SelectSingleNode("*[local-name()='Code']")
        $functions.Add([ordered]@{
            name       = Get-ElementText $f 'Name'
            returnType = Get-ElementText $f 'ReturnType'
            parameters = @(Get-All $f "Parameters/Parameter" | ForEach-Object {
                [ordered]@{ name = (Get-ElementText $_ 'Name'); type = (Get-ElementText $_ 'Type') }
            })
            bodyChars  = if ($null -ne $code) { $code.InnerText.Length } else { 0 }
        })
    }

    $blocks = New-Object System.Collections.Generic.List[object]
    foreach ($b in (Get-All $ClassNode "EmbeddedObjects/EmbeddedObject")) {
        $blocks.Add((Read-Block $b $name))
    }

    $connectors = New-Object System.Collections.Generic.List[object]
    foreach ($c in (Get-All $ClassNode "Connectors/Connector")) {
        $connectors.Add((Read-Connector $c))
    }

    # Agent links are recorded faithfully but not interpreted: the inventory lists which
    # components a link points at, not what the model means by the link.
    $agentLinks = New-Object System.Collections.Generic.List[object]
    foreach ($al in (Get-All $ClassNode "AgentLinks/*")) {
        $refs = @(Get-All $al ".//*[local-name()='ItemName']" | ForEach-Object { $_.InnerText.Trim() })
        $agentLinks.Add([ordered]@{
            kind      = $al.LocalName
            id        = Get-ElementText $al 'Id'
            name      = Get-ElementText $al 'Name'
            refs      = $refs
            childTags = (Get-ChildTags $al)
        })
    }

    $statechart = $null
    $sc = $ClassNode.SelectSingleNode("*[local-name()='StatechartElements']")
    if ($null -ne $sc) {
        $elements = New-Object System.Collections.Generic.List[object]
        foreach ($el in $sc.SelectNodes('*')) {
            $elements.Add([ordered]@{
                kind      = $el.LocalName
                id        = Get-ElementText $el 'Id'
                name      = Get-ElementText $el 'Name'
                childTags = (Get-ChildTags $el)
            })
        }
        $statechart = [ordered]@{ tag = $sc.LocalName; count = $elements.Count; elements = $elements }
    }

    $counts = @{}
    foreach ($n in $ClassNode.SelectNodes('.//*')) {
        $t = $n.LocalName
        if ($counts.ContainsKey($t)) { $counts[$t]++ } else { $counts[$t] = 1 }
    }
    $topTags = @($counts.GetEnumerator() | Sort-Object -Property Value -Descending |
        Select-Object -First 25 | ForEach-Object { [ordered]@{ tag = $_.Key; count = $_.Value } })

    return [ordered]@{
        name             = $name
        id               = $id
        isMain           = ($name -eq 'Main')
        flowChartsUsage  = Get-ElementText $ClassNode 'FlowChartsUsage'
        childTags        = (Get-ChildTags $ClassNode)
        declarationCount = $declarations.Count
        declarations     = $declarations
        functions        = $functions
        blocks           = $blocks
        connectors       = $connectors
        agentLinks       = $agentLinks
        statechart       = $statechart
        distinctTagCount = $counts.Count
        tagCountsTop     = $topTags
    }
}

# ---------------------------------------------------------------- discovery
$rootFull = (Resolve-Path -LiteralPath $Root).Path
$excluded = New-Object System.Collections.Generic.List[object]
$alpFiles = New-Object System.Collections.Generic.List[object]

foreach ($f in (Get-ChildItem -LiteralPath $rootFull -Recurse -File -Filter '*.alp' | Sort-Object FullName)) {
    $rel = $f.FullName.Substring($rootFull.Length).TrimStart('\')
    $reason = $null
    foreach ($p in $excludePatterns) { if ($f.Name -like $p) { $reason = "excluded by pattern '$p'" } }
    if ($null -eq $reason -and $f.Length -lt 2048) { $reason = 'smaller than 2 KB - not a project file' }
    if ($null -ne $reason) {
        $excluded.Add([ordered]@{ file = $rel; sizeKB = [math]::Round($f.Length / 1KB, 1); reason = $reason })
        continue
    }
    $alpFiles.Add($f)
}

$projects = New-Object System.Collections.Generic.List[object]
$blockClassIndex = [ordered]@{}
$portIndex = [ordered]@{}
$referenceCensus = @{}
$unresolved = New-Object System.Collections.Generic.List[object]

foreach ($file in $alpFiles) {
    $rel = $file.FullName.Substring($rootFull.Length).TrimStart('\')
    $record = [ordered]@{
        id               = ($rel -replace '\.alp$', '' -replace '[\\/]', '/' -replace '[^A-Za-z0-9/_-]', '_').ToLower()
        file             = $rel
        fileName         = $file.Name
        folder           = $file.Directory.FullName.Substring($rootFull.Length).TrimStart('\')
        sizeKB           = [math]::Round($file.Length / 1KB, 1)
        lastWrite        = $file.LastWriteTime.ToString('yyyy-MM-dd')
        sha256           = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash
        parseOk          = $false
        parseError       = $null
        workspaceVersion = $null
        anylogicVersion  = $null
        alpVersion       = $null
        modelName        = $null
        engineVersion    = $null
        javaPackage      = $null
        timeUnit         = $null
        libraries        = @()
        sidecarAssets    = @()
        classes          = @()
        experiments      = @()
        blockCount       = 0
        connectorCount   = 0
        blockClasses     = @()
    }

    try {
        $doc = New-Object System.Xml.XmlDocument
        $doc.PreserveWhitespace = $false
        $doc.Load($file.FullName)
    }
    catch {
        $record.parseError = $_.Exception.Message
        $projects.Add([pscustomobject]$record)
        Write-Warning ("unparsed : {0} - {1}" -f $rel, $_.Exception.Message)
        continue
    }

    $ws = $doc.DocumentElement
    $record.workspaceVersion = Get-Attribute $ws 'WorkspaceVersion'
    $record.anylogicVersion = Get-Attribute $ws 'AnyLogicVersion'
    $record.alpVersion = Get-Attribute $ws 'AlpVersion'

    $model = $ws.SelectSingleNode("*[local-name()='Model']")
    if ($null -eq $model) {
        $record.parseError = 'no <Model> element under <AnyLogicWorkspace>'
        $projects.Add([pscustomobject]$record)
        Write-Warning ("unparsed : {0} - {1}" -f $rel, $record.parseError)
        continue
    }
    $record.parseOk = $true
    $record.modelName = Get-ElementText $model 'Name'
    $record.engineVersion = Get-ElementText $model 'EngineVersion'
    $record.javaPackage = Get-ElementText $model 'JavaPackageName'
    $record.timeUnit = Get-ElementText $model 'ModelTimeUnit'

    foreach ($lib in (Get-All $model "RequiredLibraryReference")) {
        $libName = Get-ElementText $lib 'LibraryName'
        if ($null -ne $libName) { $record.libraries += $libName }
    }

    # assets stored next to the .alp that must travel with a copied project
    $record.sidecarAssets = @(Get-ChildItem -LiteralPath $file.Directory.FullName -File |
        Where-Object { $_.Extension -in @('.dae', '.png', '.jpg', '.jpeg', '.gif', '.csv', '.xlsx', '.txt') } |
        ForEach-Object { $_.Name } | Sort-Object)

    foreach ($exp in (Get-All $model "Experiments/*")) {
        $record.experiments += (Read-Experiment $exp $record.timeUnit)
    }

    # exact path: //ActiveObjectClass also matches type references (60 hits vs 6 real classes)
    $classes = New-Object System.Collections.Generic.List[object]
    foreach ($cls in (Get-All $model "ActiveObjectClasses/ActiveObjectClass")) {
        $classes.Add((Read-Class $cls))
    }
    $record.classes = $classes
    foreach ($cls in $classes) {
        $knownNames = @($cls.blocks | ForEach-Object { $_.name })
        foreach ($b in $cls.blocks) {
            if ([string]::IsNullOrEmpty($b.class)) { continue }
            $key = '{0}|{1}' -f $b.package, $b.class
            if (-not $blockClassIndex.Contains($key)) {
                $blockClassIndex[$key] = [ordered]@{
                    package = $b.package; class = $b.class; instances = 0; files = @(); sampledParameters = @()
                }
            }
            $blockClassIndex[$key].instances++
            if ($blockClassIndex[$key].files -notcontains $rel) { $blockClassIndex[$key].files += $rel }
            if ($blockClassIndex[$key].sampledParameters.Count -eq 0) {
                $blockClassIndex[$key].sampledParameters = @($b.configuredParameters.Keys)
            }
        }
        foreach ($c in $cls.connectors) {
            # the port owner (ClassName inside the ConnectableItemReference) is the block class;
            # Source/TargetEmbeddedObjectReference/ClassName is only the owning agent class.
            #
            # NAMING: Source/Target are the XML element names, never the flow direction. The
            # same class and port land on either side: smallfactory writes
            # 'Queue.in -> Source.out' (the receiver on the Source side) while JOB SHOP also
            # writes 'Source.out -> MoveTo.in' (the emitter on the Source side). These lists
            # are recorded as declaredSource/declaredTarget for that reason; only allPorts and
            # the port names (in, out, out1) may be used to reason about flow.
            if ($null -ne $c.sourcePortOwner -and $null -ne $c.sourcePort) {
                if (-not $portIndex.Contains($c.sourcePortOwner)) {
                    $portIndex[$c.sourcePortOwner] = [ordered]@{ class = $c.sourcePortOwner; declaredSource = @(); declaredTarget = @() }
                }
                if ($portIndex[$c.sourcePortOwner].declaredSource -notcontains $c.sourcePort) {
                    $portIndex[$c.sourcePortOwner].declaredSource += $c.sourcePort
                }
            }
            if ($null -ne $c.targetPortOwner -and $null -ne $c.targetPort) {
                if (-not $portIndex.Contains($c.targetPortOwner)) {
                    $portIndex[$c.targetPortOwner] = [ordered]@{ class = $c.targetPortOwner; declaredSource = @(); declaredTarget = @() }
                }
                if ($portIndex[$c.targetPortOwner].declaredTarget -notcontains $c.targetPort) {
                    $portIndex[$c.targetPortOwner].declaredTarget += $c.targetPort
                }
            }
            foreach ($side in @('source', 'target')) {
                $blockName = if ($side -eq 'source') { $c.sourceBlock } else { $c.targetBlock }
                if ($knownNames -notcontains $blockName) {
                    $unresolved.Add([ordered]@{
                        file        = $rel
                        className   = $cls.name
                        connectorId = $c.id
                        side        = $side
                        block       = $blockName
                        port        = if ($side -eq 'source') { $c.sourcePort } else { $c.targetPort }
                        reason      = 'connector points at a block name that does not exist in the class'
                    })
                }
            }
        }
    }

    $record.blockCount = [int](($classes | ForEach-Object { $_.blocks.Count } | Measure-Object -Sum).Sum)
    $record.connectorCount = [int](($classes | ForEach-Object { $_.connectors.Count } | Measure-Object -Sum).Sum)
    $record.blockClasses = @($classes | ForEach-Object { $_.blocks } |
        Where-Object { $_.class } | ForEach-Object { $_.class } | Sort-Object -Unique)

    # reference surface census: counted, never interpreted
    foreach ($r in $doc.SelectNodes("//*[contains(local-name(),'Reference')]")) {
        $t = $r.LocalName
        if ($referenceCensus.ContainsKey($t)) { $referenceCensus[$t]++ } else { $referenceCensus[$t] = 1 }
    }

    $projects.Add([pscustomobject]$record)
    Write-Host ("parsed   : {0}  classes={1} blocks={2} connectors={3} experiments={4}" -f `
            $rel, $classes.Count, $record.blockCount, $record.connectorCount, $record.experiments.Count)
}
# ---------------------------------------------------------------- output
$portVocabulary = [ordered]@{}
foreach ($k in ($portIndex.Keys | Sort-Object)) {
    $portVocabulary[$k] = [ordered]@{
        class          = $k
        declaredSource = @($portIndex[$k].declaredSource)
        declaredTarget = @($portIndex[$k].declaredTarget)
        allPorts       = @(@($portIndex[$k].declaredSource) + @($portIndex[$k].declaredTarget) | Sort-Object -Unique)
    }
}

$declarationKinds = @{}
foreach ($p in $projects) {
    foreach ($cls in $p.classes) {
        foreach ($d in $cls.declarations) {
            $k = if ($null -eq $d.kind) { '<no Class attribute>' } else { $d.kind }
            if ($declarationKinds.ContainsKey($k)) { $declarationKinds[$k]++ } else { $declarationKinds[$k] = 1 }
        }
    }
}

$inventory = [ordered]@{
    generatedAt      = (Get-Date).ToString('yyyy-MM-ddTHH:mm:ss')
    generator        = 'Get-AlpInventory.ps1'
    generatorVersion = 2
    root             = $rootFull
    projectCount     = $projects.Count
    parsedCount      = @($projects | Where-Object { $_.parseOk }).Count
    excludedFiles    = $excluded
    projects         = $projects
    blockClasses     = @($blockClassIndex.Keys | Sort-Object | ForEach-Object { $blockClassIndex[$_] })
    portVocabulary   = $portVocabulary
    referenceSurface = $referenceCensus
    declarationKinds = $declarationKinds
    unresolvedRefs   = $unresolved
}

$outFull = [System.IO.Path]::GetFullPath($OutJson)
$outDir = Split-Path -Parent $outFull
if (-not (Test-Path -LiteralPath $outDir)) { New-Item -ItemType Directory -Path $outDir -Force | Out-Null }
$inventory | ConvertTo-Json -Depth 16 | Set-Content -LiteralPath $outFull -Encoding UTF8

$portFull = [System.IO.Path]::GetFullPath($PortVocabularyJson)
$portVocabulary | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $portFull -Encoding UTF8

Write-Host ''
Write-Host ("alp files      : {0} parsed, {1} excluded" -f $projects.Count, $excluded.Count)
Write-Host ("block classes  : {0}" -f @($blockClassIndex.Keys).Count)
Write-Host ("port classes   : {0}" -f @($portVocabulary.Keys).Count)
Write-Host ("unresolved refs: {0}" -f $unresolved.Count)
Write-Host ("written        : {0}" -f $outFull)
Write-Host ("written        : {0}" -f $portFull)
foreach ($e in $excluded) { Write-Host ("  excluded: {0} ({1})" -f $e.file, $e.reason) }
if ($unresolved.Count -gt 0) {
    Write-Warning ("{0} connector reference(s) do not resolve - see unresolvedRefs" -f $unresolved.Count)
}
