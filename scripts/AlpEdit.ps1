#Requires -Version 5.1
<#
.SYNOPSIS
    The .alp editor library: clone blocks from real templates, wire them, validate the result.

.DESCRIPTION
    Nothing in here invents XML. Every mutation is one of:

      * clone an existing element from a real .alp (Add-Block, Add-Connector prototypes)
      * rewrite the text of an element that already exists (ids, names, coordinates, values)
      * delete an element that exists (Remove-Block)

    A component that is not available in templates\ produces an error, never a new tag.

    Dot-source it to use the functions, or call it with -Operation for the CLI subset:

        . .\AlpEdit.ps1
        $ctx = Open-Alp -Path ..\generated\demo\Demo.alp
        Add-Block -Context $ctx -Type Source -Name Source_Orders -From 'smallfactory\smallfactory.alp::sourcebodies'
        Add-Connector -Context $ctx -FromBlock Source_Orders -FromPort out -ToBlock Queue_Orders -ToPort in
        Set-BlockParameter -Context $ctx -Block Source_Orders -Parameter interarrivalTime -Value 'exponential(1.0/10.0)' -Unit MINUTE
        Set-Action -Context $ctx -Block Queue_Orders -Hook onEnter -Code '// [Queue_Orders] on enter - count arrivals'
        Set-PoolCapacity -Context $ctx -Pool Operators -Value 'isOnShift() ? 4 : 0'
        Set-Replication -Context $ctx -Block Consumers -Count 500
        Set-Experiment -Context $ctx -Seed 12345 -FinalTime 8760 -StopOption 'Stop at specified time'
        Save-Alp -Context $ctx -Backup
        Test-Alp -Context $ctx -ThrowOnFailure

    Ids: AnyLogic uses millisecond-style numeric ids. New ids here are max(existing id) + 1, which
    is unique inside the file and reproducible run to run (no clocks, no random numbers).
#>
[CmdletBinding()]
param(
    [string]$Operation,
    [string]$Alp,
    [string]$From,
    [string]$To,
    [string]$ModelName,
    [string]$JavaPackage,
    [switch]$Force
)

$ErrorActionPreference = 'Stop'

$script:AlpEditDir = $PSCommandPath
if ([string]::IsNullOrEmpty($script:AlpEditDir)) { $script:AlpEditDir = $PSScriptRoot }
if ([string]::IsNullOrEmpty($script:AlpEditDir)) { $script:AlpEditDir = $MyInvocation.MyCommand.Path }
if (-not [string]::IsNullOrEmpty($script:AlpEditDir)) { $script:AlpEditDir = Split-Path -Parent $script:AlpEditDir }
else { $script:AlpEditDir = (Get-Location).Path }

$script:RepoRoot = Split-Path -Parent $script:AlpEditDir
$script:VocabularyCache = $null
$script:PortCache = $null

# ---------------------------------------------------------------- xml helpers
function Get-X {
    param($Node, [string]$XPath)
    if ($null -eq $Node) { return $null }
    return $Node.SelectSingleNode($XPath)
}

function Get-XAll {
    param($Node, [string]$XPath)
    if ($null -eq $Node) { return @() }
    return @($Node.SelectNodes($XPath))
}

function Get-XText {
    param($Node, [string]$Tag)
    $el = Get-X $Node "*[local-name()='$Tag']"
    if ($null -eq $el) { return $null }
    return $el.InnerText.Trim()
}

function Set-XText {
    param($Node, [string]$Tag, [string]$Value, [switch]$CData)
    $el = Get-X $Node "*[local-name()='$Tag']"
    if ($null -eq $el) { throw "element <$($Node.LocalName)> has no child <$Tag>; refusing to create it" }
    while ($el.HasChildNodes) { [void]$el.RemoveChild($el.FirstChild) }
    if ($CData) { [void]$el.AppendChild($Node.OwnerDocument.CreateCDataSection($Value)) }
    else { $el.InnerText = $Value }
}

function Assert-Name {
    param([string]$Value, [string]$What)
    if ([string]::IsNullOrWhiteSpace($Value)) { throw "$What must not be empty" }
    if ($Value -notmatch '^[A-Za-z_][A-Za-z0-9_]*$') {
        throw "$What '$Value' is not a legal AnyLogic identifier (letters, digits, underscore; no spaces)"
    }
}

function Get-AlpVocabulary {
    param([switch]$Refresh)
    if ($null -ne $script:VocabularyCache -and -not $Refresh) { return $script:VocabularyCache }
    $path = Join-Path $script:RepoRoot 'catalog\_capability_matrix.json'
    if (-not (Test-Path -LiteralPath $path)) {
        throw "catalog\_capability_matrix.json not found. Run scripts\Get-AlpInventory.ps1 and scripts\Build-Catalog.ps1 first."
    }
    $script:VocabularyCache = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
    return $script:VocabularyCache
}

function Get-PortVocabulary {
    param([switch]$Refresh)
    if ($null -ne $script:PortCache -and -not $Refresh) { return $script:PortCache }
    $path = Join-Path $script:RepoRoot 'catalog\_port_vocabulary.json'
    if (-not (Test-Path -LiteralPath $path)) { throw "catalog\_port_vocabulary.json not found. Run scripts\Get-AlpInventory.ps1 first." }
    $script:PortCache = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
    return $script:PortCache
}

# ---------------------------------------------------------------- context
function Open-Alp {
    param([Parameter(Mandatory)][string]$Path)

    $full = [System.IO.Path]::GetFullPath($Path)
    if (-not (Test-Path -LiteralPath $full)) { throw "file not found: $full" }
    $doc = New-Object System.Xml.XmlDocument
    $doc.PreserveWhitespace = $false
    $doc.Load($full)
    if ($doc.DocumentElement.LocalName -ne 'AnyLogicWorkspace') {
        throw "not an AnyLogic workspace file (root element is <$($doc.DocumentElement.LocalName)>): $full"
    }
    $ctx = [pscustomobject]@{
        Path               = $full
        Doc                = $doc
        NextId             = [long]0
        Log                = New-Object System.Collections.Generic.List[string]
        Dirty              = $false
        ConnectorPrototype = $null
    }
    $ctx.NextId = [long](Get-MaxId -Context $ctx) + 1
    return $ctx
}

function Get-MaxId {
    param($Context)
    $max = [long]0
    foreach ($n in (Get-XAll $Context.Doc "//*[local-name()='Id']")) {
        $v = [long]0
        if ([long]::TryParse($n.InnerText.Trim(), [ref]$v)) { if ($v -gt $max) { $max = $v } }
    }
    return $max
}

function New-AlpId {
    param($Context)
    $id = [string]$Context.NextId
    $Context.NextId = [long]$Context.NextId + 1
    return $id
}

function Write-AlpLog {
    param($Context, [string]$Message)
    $Context.Log.Add($Message)
    Write-Verbose $Message
}

function Get-ClassNode {
    param($Context, [string]$ClassName = 'Main')
    Assert-Name $ClassName 'class name'
    $node = Get-X $Context.Doc "/AnyLogicWorkspace/Model/ActiveObjectClasses/ActiveObjectClass[*[local-name()='Name']/text()='$ClassName']"
    if ($null -eq $node) { throw "class '$ClassName' not found" }
    return $node
}

function Get-ClassId {
    param($Context, [string]$ClassName = 'Main')
    return (Get-XText (Get-ClassNode -Context $Context -ClassName $ClassName) 'Id')
}

function Get-BlockNode {
    param($Context, [string]$Block, [string]$ClassName = 'Main')
    Assert-Name $Block 'block name'
    $cls = Get-ClassNode -Context $Context -ClassName $ClassName
    $node = Get-X $cls "EmbeddedObjects/EmbeddedObject[*[local-name()='Name']/text()='$Block']"
    if ($null -eq $node) { throw "block '$Block' not found in class '$ClassName'" }
    return $node
}

function Get-BlockType {
    param($Node)
    return (Get-XText (Get-X $Node "*[local-name()='ActiveObjectClass']") 'ClassName')
}

function Get-BlockNames {
    param($Context, [string]$ClassName = 'Main')
    $cls = Get-ClassNode -Context $Context -ClassName $ClassName
    return @(Get-XAll $cls "EmbeddedObjects/EmbeddedObject" | ForEach-Object { Get-XText $_ 'Name' })
}

# ---------------------------------------------------------------- save / create
function Save-Alp {
    param($Context, [string]$Path, [switch]$Backup, [switch]$DryRun)

    if ([string]::IsNullOrWhiteSpace($Path)) { $Path = $Context.Path }
    $full = [System.IO.Path]::GetFullPath($Path)

    if ($DryRun) {
        Write-Host ("[dry-run] would write {0}" -f $full)
        return $full
    }

    $dir = Split-Path -Parent $full
    if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }

    if ($Backup -and (Test-Path -LiteralPath $full)) {
        $bak = $full + '.bak'
        if (Test-Path -LiteralPath $bak) { Remove-Item -LiteralPath $bak -Force }
        Copy-Item -LiteralPath $full -Destination $bak
        Write-Host ("backup : {0}" -f $bak)
    }

    # Match the format AnyLogic itself writes: declaration kept, UTF-8 without BOM, no indentation.
    $settings = New-Object System.Xml.XmlWriterSettings
    $settings.Indent = $false
    $settings.NewLineHandling = [System.Xml.NewLineHandling]::None
    $settings.Encoding = New-Object System.Text.UTF8Encoding($false)
    $writer = [System.Xml.XmlWriter]::Create($full, $settings)
    try { $Context.Doc.Save($writer) } finally { $writer.Dispose() }

    $Context.Path = $full
    $Context.Dirty = $false
    Write-Host ("written: {0}" -f $full)
    return $full
}

function Set-ModelIdentity {
    param($Context, [string]$ModelName, [string]$JavaPackage)

    $model = Get-X $Context.Doc "/AnyLogicWorkspace/Model"
    if (-not [string]::IsNullOrWhiteSpace($ModelName)) {
        Set-XText $model 'Name' $ModelName -CData
        Write-AlpLog $Context ("model name -> {0}" -f $ModelName)
    }
    if (-not [string]::IsNullOrWhiteSpace($JavaPackage)) {
        Assert-Name $JavaPackage 'java package'
        Set-XText $model 'JavaPackageName' $JavaPackage -CData
        # the package also appears in every reference to a model-local class; library packages
        # (com.anylogic.*) are left untouched
        foreach ($ref in (Get-XAll $Context.Doc "//*[local-name()='PackageName']")) {
            $t = $ref.InnerText.Trim()
            if ($t -eq '' -or $t -like 'com.anylogic.*') { continue }
            while ($ref.HasChildNodes) { [void]$ref.RemoveChild($ref.FirstChild) }
            [void]$ref.AppendChild($Context.Doc.CreateCDataSection($JavaPackage))
        }
        Write-AlpLog $Context ("java package -> {0}" -f $JavaPackage)
    }
}

function New-AlpProject {
    param(
        [Parameter(Mandatory)][string]$From,
        [Parameter(Mandatory)][string]$To,
        [string]$ModelName,
        [string]$JavaPackage,
        [switch]$CopySidecarAssets,
        [switch]$Force
    )

    $srcFull = [System.IO.Path]::GetFullPath($From)
    if (-not (Test-Path -LiteralPath $srcFull)) { throw "template not found: $srcFull" }
    $dstFull = [System.IO.Path]::GetFullPath($To)
    if ((Test-Path -LiteralPath $dstFull) -and -not $Force) {
        throw "target already exists: $dstFull (use -Force; generated\ is regenerated, never hand edited)"
    }
    $dstDir = Split-Path -Parent $dstFull
    if (-not (Test-Path -LiteralPath $dstDir)) { New-Item -ItemType Directory -Path $dstDir -Force | Out-Null }

    Copy-Item -LiteralPath $srcFull -Destination $dstFull -Force

    $ctx = Open-Alp -Path $dstFull
    Set-ModelIdentity -Context $ctx -ModelName $ModelName -JavaPackage $JavaPackage

    if ($CopySidecarAssets) {
        foreach ($a in (Get-ChildItem -LiteralPath (Split-Path -Parent $srcFull) -File |
                Where-Object { $_.Extension -in @('.dae', '.png', '.jpg', '.jpeg', '.gif', '.csv', '.xlsx', '.txt') })) {
            Copy-Item -LiteralPath $a.FullName -Destination (Join-Path $dstDir $a.Name) -Force
            Write-AlpLog $ctx ("asset copied: {0}" -f $a.Name)
        }
    }

    Save-Alp -Context $ctx | Out-Null
    return $ctx
}

# ---------------------------------------------------------------- clone sources
function Resolve-AlpReference {
    param([Parameter(Mandatory)][string]$Reference)
    # 'file.alp::blockName' - the file may be relative to templates\ or absolute
    if ($Reference -notmatch '^(?<file>.+?\.alp)::(?<block>[A-Za-z_][A-Za-z0-9_]*)$') {
        throw "reference '$Reference' must look like 'folder\file.alp::blockName'"
    }
    $file = $Matches['file']
    $block = $Matches['block']
    $full = $file
    if (-not [System.IO.Path]::IsPathRooted($full)) {
        $candidate = Join-Path $script:RepoRoot (Join-Path 'templates' $file)
        if (Test-Path -LiteralPath $candidate) { $full = $candidate }
        else { $full = [System.IO.Path]::GetFullPath((Join-Path (Get-Location).Path $file)) }
    }
    if (-not (Test-Path -LiteralPath $full)) { throw "prototype file not found: $full" }
    return [pscustomobject]@{ File = $full; Block = $block }
}

function Get-PrototypeBlockNode {
    param([Parameter(Mandatory)][string]$Reference, [string]$ExpectType)

    $r = Resolve-AlpReference -Reference $Reference
    $doc = New-Object System.Xml.XmlDocument
    $doc.PreserveWhitespace = $false
    $doc.Load($r.File)
    $node = Get-X $doc "/AnyLogicWorkspace/Model/ActiveObjectClasses/ActiveObjectClass/EmbeddedObjects/EmbeddedObject[*[local-name()='Name']/text()='$($r.Block)']"
    if ($null -eq $node) { throw "block '$($r.Block)' not found in $($r.File)" }
    $type = Get-BlockType $node
    if (-not [string]::IsNullOrEmpty($ExpectType) -and $type -ne $ExpectType) {
        throw "prototype '$($r.Block)' is a $type, not a $ExpectType"
    }
    return [pscustomobject]@{ Node = $node; Type = $type; File = $r.File; SourceDoc = $doc }
}

# ---------------------------------------------------------------- add block
function Add-Block {
    <#
        Clones a block that already exists in a real .alp and gives it a new name, id and
        position. Configured parameter values are dropped so the clone starts from the
        library defaults; GenericParameterSubstitute is kept because a block instance
        without it is not valid.
    #>
    param(
        $Context,
        [Parameter(Mandatory)][string]$Type,
        [Parameter(Mandatory)][string]$Name,
        [Parameter(Mandatory)][string]$From,
        [string]$InClass = 'Main',
        [int]$X = 100,
        [int]$Y = 100,
        [switch]$DryRun
    )

    Assert-Name $Name 'block name'
    Assert-Name $Type 'block type'

    $vocab = Get-AlpVocabulary
    $known = @($vocab.blockClasses | ForEach-Object { $_.class })
    if ($known -notcontains $Type) {
        throw ("block class '{0}' is not available in this library. Available: {1}" -f $Type, ($known -join ', '))
    }

    $cls = Get-ClassNode -Context $Context -ClassName $InClass
    $existing = @(Get-BlockNames -Context $Context -ClassName $InClass)
    if ($existing -contains $Name) { throw "block '$Name' already exists in class '$InClass'" }

    $proto = Get-PrototypeBlockNode -Reference $From -ExpectType $Type
    $clone = $Context.Doc.ImportNode($proto.Node, $true)

    Set-XText $clone 'Id' (New-AlpId $Context)
    Set-XText $clone 'Name' $Name -CData
    if ($null -ne (Get-X $clone "*[local-name()='X']")) { Set-XText $clone 'X' ([string]$X) }
    if ($null -ne (Get-X $clone "*[local-name()='Y']")) { Set-XText $clone 'Y' ([string]$Y) }
    if ($null -ne (Get-X $clone "*[local-name()='ReplicationFlag']")) { Set-XText $clone 'ReplicationFlag' 'false' }

    $unset = 0
    foreach ($p in (Get-XAll $clone "Parameters/Parameter")) {
        $v = Get-X $p "*[local-name()='Value']"
        if ($null -ne $v) { [void]$p.RemoveChild($v); $unset++ }
    }

    $container = Get-X $cls "EmbeddedObjects"
    if ($null -eq $container) { throw "class '$InClass' has no <EmbeddedObjects> element; refusing to create one" }

    if ($DryRun) {
        Write-Host ("[dry-run] would add {0} '{1}' to {2} (clone of {3}::{4}, {5} values reset)" -f `
                $Type, $Name, $InClass, (Split-Path -Leaf $proto.File), $proto.Node.SelectSingleNode("*[local-name()='Name']").InnerText, $unset)
        return $null
    }

    [void]$container.AppendChild($clone)
    $Context.Dirty = $true
    Write-AlpLog $Context ("add-block {0} '{1}' <- {2}:{3}" -f $Type, $Name, (Split-Path -Leaf $proto.File), $proto.Node.SelectSingleNode("*[local-name()='Name']").InnerText)
    return $clone
}

# ---------------------------------------------------------------- ports
function Get-ClassPorts {
    param([string]$Type)
    $pv = Get-PortVocabulary
    $prop = $pv.PSObject.Properties[$Type]
    if ($null -eq $prop -or $null -eq $prop.Value.allPorts) { return @() }
    return @($prop.Value.allPorts)
}

function Assert-Port {
    param([string]$Type, [string]$Port, [string]$Block)
    $ports = Get-ClassPorts -Type $Type
    if ($ports.Count -eq 0) {
        throw "no port vocabulary for block class '$Type' (block '$Block'); add a template that uses it"
    }
    if ($ports -notcontains $Port) {
        throw ("port '{0}' is not legal on {1} (block '{2}'). Legal ports: {3}" -f $Port, $Type, $Block, ($ports -join ', '))
    }
}

function Get-ModelPackage {
    param($Context)
    $m = Get-X $Context.Doc "/AnyLogicWorkspace/Model"
    $p = Get-XText $m 'JavaPackageName'
    if ([string]::IsNullOrEmpty($p)) { return 'model' }
    return $p
}

# ---------------------------------------------------------------- add connector
function Add-Connector {
    <#
        Wires two existing blocks. The connector element is cloned from a connector that
        already exists in the same class (so Points and every attribute come from a real
        file), then the four references are rewritten to the new block names and ports.
        Ports are validated against the harvested vocabulary, not against assumptions.
    #>
    param(
        $Context,
        [Parameter(Mandatory)][string]$FromBlock,
        [Parameter(Mandatory)][string]$FromPort,
        [Parameter(Mandatory)][string]$ToBlock,
        [Parameter(Mandatory)][string]$ToPort,
        [string]$InClass = 'Main',
        [switch]$DryRun
    )

    $cls = Get-ClassNode -Context $Context -ClassName $InClass
    $fb = Get-BlockNode -Context $Context -Block $FromBlock -ClassName $InClass
    $tb = Get-BlockNode -Context $Context -Block $ToBlock -ClassName $InClass
    $ft = Get-BlockType $fb
    $tt = Get-BlockType $tb

    Assert-Port -Type $ft -Port $FromPort -Block $FromBlock
    Assert-Port -Type $tt -Port $ToPort -Block $ToBlock
    if ($FromBlock -eq $ToBlock) { throw "cannot connect '$FromBlock' to itself" }

    foreach ($c in (Get-XAll $cls "Connectors/Connector")) {
        $sn = Get-XText (Get-X $c "SourceEmbeddedObjectReference") 'ItemName'
        $sp = Get-XText (Get-X $c "SourceConnectableItemReference") 'ItemName'
        $tn = Get-XText (Get-X $c "TargetEmbeddedObjectReference") 'ItemName'
        $tp = Get-XText (Get-X $c "TargetConnectableItemReference") 'ItemName'
        if ($sn -eq $FromBlock -and $sp -eq $FromPort -and $tn -eq $ToBlock -and $tp -eq $ToPort) {
            throw "connector $FromBlock.$FromPort -> $ToBlock.$ToPort already exists"
        }
    }

    $container = Get-X $cls "Connectors"
    if ($null -eq $container) {
        throw "class '$InClass' has no <Connectors> element; nothing to clone the connector from (add a template that already has connectors)"
    }
    $proto = Get-X $container "Connector"
    if ($null -eq $proto -and $null -ne $Context.ConnectorPrototype) { $proto = $Context.ConnectorPrototype }
    if ($null -eq $proto) {
        throw "class '$InClass' has an empty <Connectors> element and no prototype was captured; no prototype connector available"
    }

    if ($DryRun) {
        Write-Host ("[dry-run] would connect {0}.{1} -> {2}.{3} in {4}" -f $FromBlock, $FromPort, $ToBlock, $ToPort, $InClass)
        return $null
    }

    $clone = $Context.Doc.ImportNode($proto, $true)
    Set-XText $clone 'Id' (New-AlpId $Context)

    $pkg = Get-ModelPackage -Context $Context
    foreach ($pair in @(
            @('SourceEmbeddedObjectReference', $FromBlock, $InClass),
            @('SourceConnectableItemReference', $FromPort, $ft),
            @('TargetEmbeddedObjectReference', $ToBlock, $InClass),
            @('TargetConnectableItemReference', $ToPort, $tt))) {
        $refName = $pair[0]
        $item = $pair[1]
        $clsName = $pair[2]
        $ref = Get-X $clone "*[local-name()='$refName']"
        if ($null -eq $ref) { throw "prototype connector has no <$refName>" }
        $isPort = $refName -like '*ConnectableItemReference'
        if ($null -ne (Get-X $ref "*[local-name()='PackageName']")) {
            Set-XText $ref 'PackageName' $(if ($isPort) { 'com.anylogic.libraries.processmodeling' } else { $pkg }) -CData
        }
        Set-XText $ref 'ClassName' $clsName -CData
        Set-XText $ref 'ItemName' $item -CData
    }

    [void]$container.AppendChild($clone)
    $Context.Dirty = $true
    Write-AlpLog $Context ("add-connector {0}.{1} -> {2}.{3}" -f $FromBlock, $FromPort, $ToBlock, $ToPort)
    return $clone
}

# ---------------------------------------------------------------- parameter values
function Set-BlockParameter {
    <#
        Writes a value into a parameter that the block already declares. The value encoding
        follows what is already there: a parameter that carries a <Unit> keeps its unit class,
        a plain one stays a CodeValue. A parameter name that the block does not declare is an
        error - that is the guard against typo-driven invented parameters.
    #>
    param(
        $Context,
        [Parameter(Mandatory)][string]$Block,
        [Parameter(Mandatory)][string]$Parameter,
        [Parameter(Mandatory)][string]$Value,
        [string]$Unit,
        [string]$UnitClass,
        [string]$InClass = 'Main',
        [switch]$DryRun
    )

    $node = Get-BlockNode -Context $Context -Block $Block -ClassName $InClass
    $type = Get-BlockType $node
    $p = Get-X $node "Parameters/Parameter[*[local-name()='Name']/text()='$Parameter']"
    if ($null -eq $p) {
        $available = @(Get-XAll $node "Parameters/Parameter" | ForEach-Object { Get-XText $_ 'Name' })
        throw ("block '{0}' ({1}) does not declare a parameter '{2}'. Declared: {3}" -f $Block, $type, $Parameter, ($available -join ', '))
    }

    $val = Get-X $p "*[local-name()='Value']"
    $unitNode = $null
    if ($null -ne $val) { $unitNode = Get-X $val "*[local-name()='Unit']" }

    if (-not [string]::IsNullOrWhiteSpace($Unit)) {
        if ($null -ne $unitNode) {
            $UnitClass = $unitNode.GetAttribute('Class')
        }
        elseif ([string]::IsNullOrWhiteSpace($UnitClass)) {
            throw ("parameter '{0}' has no <Unit> yet; pass -UnitClass (for example TimeUnits) to create one" -f $Parameter)
        }
    }

    if ($DryRun) {
        Write-Host ("[dry-run] {0}.{1} = '{2}'{3}" -f $Block, $Parameter, $Value, $(if ($Unit) { " [$Unit]" } else { '' }))
        return $null
    }

    if ($null -eq $val) {
        $val = $Context.Doc.CreateElement('Value')
        $val.SetAttribute('Class', $(if ($Unit) { 'CodeUnitValue' } else { 'CodeValue' }))
        [void]$p.AppendChild($val)
        $unitNode = $null
    }

    $codeNode = Get-X $val "*[local-name()='Code']"
    if ($null -eq $codeNode) {
        $codeNode = $Context.Doc.CreateElement('Code')
        [void]$val.InsertBefore($codeNode, $val.FirstChild)
    }
    while ($codeNode.HasChildNodes) { [void]$codeNode.RemoveChild($codeNode.FirstChild) }
    [void]$codeNode.AppendChild($Context.Doc.CreateCDataSection($Value))

    if (-not [string]::IsNullOrWhiteSpace($Unit)) {
        if ($null -eq $unitNode) {
            $unitNode = $Context.Doc.CreateElement('Unit')
            $unitNode.SetAttribute('Class', $UnitClass)
            [void]$val.AppendChild($unitNode)
        }
        while ($unitNode.HasChildNodes) { [void]$unitNode.RemoveChild($unitNode.FirstChild) }
        [void]$unitNode.AppendChild($Context.Doc.CreateCDataSection($Unit))
        $val.SetAttribute('Class', 'CodeUnitValue')
    }
    elseif ($val.GetAttribute('Class') -eq '') {
        $val.SetAttribute('Class', 'CodeValue')
    }

    $Context.Dirty = $true
    Write-AlpLog $Context ("set {0}.{1} = '{2}'{3}" -f $Block, $Parameter, $Value, $(if ($Unit) { " [$Unit]" } else { '' }))
    return $val
}

function Set-Action {
    <#
        Java code goes into the action hooks the block already declares (onEnter, onExit,
        onAtExit, onRemove, ...). A hook the block does not declare is an error.
    #>
    param(
        $Context,
        [Parameter(Mandatory)][string]$Block,
        [Parameter(Mandatory)][string]$Hook,
        [Parameter(Mandatory)][string]$Code,
        [string]$InClass = 'Main',
        [switch]$DryRun
    )
    if ($Hook -notmatch '^on[A-Z][A-Za-z]*$') {
        throw "action hook '$Hook' is not shaped like an AnyLogic action (onEnter, onExit, onAtExit, ...)"
    }
    return Set-BlockParameter -Context $Context -Block $Block -Parameter $Hook -Value $Code -InClass $InClass -DryRun:$DryRun
}

function Set-PoolCapacity {
    param(
        $Context,
        [Parameter(Mandatory)][string]$Pool,
        [Parameter(Mandatory)][string]$Value,
        [string]$InClass = 'Main',
        [switch]$DryRun
    )
    return Set-BlockParameter -Context $Context -Block $Pool -Parameter 'capacity' -Value $Value -InClass $InClass -DryRun:$DryRun
}

# ---------------------------------------------------------------- populations / experiments
function Set-Replication {
    param(
        $Context,
        [Parameter(Mandatory)][string]$Block,
        [Parameter(Mandatory)][string]$Count,
        [string]$InClass = 'Main',
        [switch]$DryRun
    )

    $node = Get-BlockNode -Context $Context -Block $Block -ClassName $InClass
    $flag = Get-X $node "*[local-name()='ReplicationFlag']"
    $rep = Get-X $node "*[local-name()='Replication']"
    if ($null -eq $flag -or $null -eq $rep) {
        throw "block '$Block' has no <ReplicationFlag>/<Replication>; it is not a population element"
    }
    if ($DryRun) {
        Write-Host ("[dry-run] {0} replication = {1}" -f $Block, $Count)
        return $null
    }
    while ($flag.HasChildNodes) { [void]$flag.RemoveChild($flag.FirstChild) }
    $flag.InnerText = 'true'
    $code = Get-X $rep "*[local-name()='Code']"
    if ($null -eq $code) {
        $code = $Context.Doc.CreateElement('Code')
        [void]$rep.AppendChild($code)
    }
    while ($code.HasChildNodes) { [void]$code.RemoveChild($code.FirstChild) }
    [void]$code.AppendChild($Context.Doc.CreateCDataSection($Count))
    if ($rep.GetAttribute('Class') -eq '') { $rep.SetAttribute('Class', 'CodeValue') }
    $Context.Dirty = $true
    Write-AlpLog $Context ("replication {0} = {1}" -f $Block, $Count)
    return $rep
}

function Set-Experiment {
    param(
        $Context,
        [string]$Seed,
        [string]$FinalTime,
        [string]$StopOption,
        [string]$ExperimentName,
        [string]$MainClass = 'Main',
        [switch]$DryRun
    )

    $exp = $null
    if (-not [string]::IsNullOrWhiteSpace($ExperimentName)) {
        $exp = Get-X $Context.Doc "/AnyLogicWorkspace/Model/Experiments/*[*[local-name()='Name']/text()='$ExperimentName']"
    }
    else {
        $exp = Get-X $Context.Doc "//*[local-name()='Experiments']/*"
    }
    if ($null -eq $exp) { throw 'no experiment found in this workspace' }

    $mtp = Get-X $exp "*[local-name()='ModelTimeProperties']"
    if (-not [string]::IsNullOrWhiteSpace($FinalTime) -and $null -eq $mtp) {
        throw "experiment '$($exp.LocalName)' has no <ModelTimeProperties>"
    }

    if ($DryRun) {
        Write-Host ("[dry-run] experiment '{0}': seed={1} stopOption={2} finalTime={3}" -f `
                (Get-XText $exp 'Name'), $Seed, $StopOption, $FinalTime)
        return $null
    }

    if (-not [string]::IsNullOrWhiteSpace($Seed)) {
        if ($null -eq (Get-X $exp "*[local-name()='SeedValue']")) { throw 'experiment has no <SeedValue>' }
        Set-XText $exp 'SeedValue' $Seed
    }
    if (-not [string]::IsNullOrWhiteSpace($StopOption)) {
        $so = Get-X $mtp "*[local-name()='StopOption']"
        if ($null -eq $so) { throw 'experiment has no <StopOption>' }
        while ($so.HasChildNodes) { [void]$so.RemoveChild($so.FirstChild) }
        $so.InnerText = $StopOption
    }
    if (-not [string]::IsNullOrWhiteSpace($FinalTime)) {
        if ($null -eq (Get-X $mtp "*[local-name()='FinalTime']")) { throw 'experiment has no <FinalTime>' }
        Set-XText $mtp 'FinalTime' $FinalTime
    }
    # the experiment must point at the root class of this workspace
    $mainId = Get-ClassId -Context $Context -ClassName $MainClass
    if ($exp.HasAttribute('ActiveObjectClassId') -and $exp.GetAttribute('ActiveObjectClassId') -ne $mainId) {
        $exp.SetAttribute('ActiveObjectClassId', $mainId)
        Write-AlpLog $Context ("experiment retargeted to {0} ({1})" -f $MainClass, $mainId)
    }

    $Context.Dirty = $true
    Write-AlpLog $Context ("experiment '{0}': seed={1} stopOption={2} finalTime={3}" -f (Get-XText $exp 'Name'), $Seed, $StopOption, $FinalTime)
    return $exp
}

# ---------------------------------------------------------------- remove / rename
function Remove-Block {
    param(
        $Context,
        [Parameter(Mandatory)][string]$Block,
        [string]$InClass = 'Main',
        [switch]$DryRun
    )

    $cls = Get-ClassNode -Context $Context -ClassName $InClass
    $node = Get-BlockNode -Context $Context -Block $Block -ClassName $InClass

    $doomed = New-Object System.Collections.Generic.List[object]
    foreach ($c in (Get-XAll $cls "Connectors/Connector")) {
        $sn = Get-XText (Get-X $c "SourceEmbeddedObjectReference") 'ItemName'
        $tn = Get-XText (Get-X $c "TargetEmbeddedObjectReference") 'ItemName'
        if ($sn -eq $Block -or $tn -eq $Block) { $doomed.Add($c) }
    }

    if ($DryRun) {
        Write-Host ("[dry-run] would remove '{0}' and {1} connector(s)" -f $Block, $doomed.Count)
        return $doomed.Count
    }

    foreach ($c in $doomed) { [void]$c.ParentNode.RemoveChild($c) }
    [void]$node.ParentNode.RemoveChild($node)
    $Context.Dirty = $true
    Write-AlpLog $Context ("remove-block {0} (+{1} connector(s))" -f $Block, $doomed.Count)
    return $doomed.Count
}

function Clear-Blocks {
    <#
        Removes every block (and every connector that touches them) from a class, but keeps a
        detached copy of one connector so that Add-Connector still has a real element to clone.
        Used by the generator to start from an empty flow inside a real project.
    #>
    param(
        $Context,
        [string]$InClass = 'Main',
        [switch]$DryRun
    )

    $cls = Get-ClassNode -Context $Context -ClassName $InClass
    $blocks = @(Get-XAll $cls "EmbeddedObjects/EmbeddedObject")
    $links = @(Get-XAll $cls "Connectors/Connector")
    if ($DryRun) {
        Write-Host ("[dry-run] would clear {0} block(s) and {1} connector(s) from {2}" -f $blocks.Count, $links.Count, $InClass)
        return $blocks.Count
    }
    if ($links.Count -gt 0 -and $null -eq $Context.ConnectorPrototype) {
        $Context.ConnectorPrototype = $Context.Doc.ImportNode($links[0], $true)
        Write-AlpLog $Context 'connector prototype captured before clearing'
    }
    foreach ($c in $links) { [void]$c.ParentNode.RemoveChild($c) }
    foreach ($b in $blocks) { [void]$b.ParentNode.RemoveChild($b) }
    $Context.Dirty = $true
    Write-AlpLog $Context ("clear-blocks {0}: -{1} blocks, -{2} connectors" -f $InClass, $blocks.Count, $links.Count)
    return $blocks.Count
}

function Rename-Block {
    param(
        $Context,
        [Parameter(Mandatory)][string]$Block,
        [Parameter(Mandatory)][string]$NewName,
        [string]$InClass = 'Main',
        [switch]$DryRun
    )

    Assert-Name $NewName 'new block name'
    $cls = Get-ClassNode -Context $Context -ClassName $InClass
    $node = Get-BlockNode -Context $Context -Block $Block -ClassName $InClass
    if (@(Get-BlockNames -Context $Context -ClassName $InClass) -contains $NewName) {
        throw "block '$NewName' already exists in class '$InClass'"
    }

    $touched = 0
    if ($DryRun) {
        foreach ($r in (Get-XAll $cls "Connectors/Connector//*[local-name()='ItemName']")) { if ($r.InnerText.Trim() -eq $Block) { $touched++ } }
        foreach ($r in (Get-XAll $cls "AgentLinks//*[local-name()='ItemName']")) { if ($r.InnerText.Trim() -eq $Block) { $touched++ } }
        Write-Host ("[dry-run] would rename '{0}' -> '{1}' and update {2} reference(s)" -f $Block, $NewName, $touched)
        return $touched
    }

    Set-XText $node 'Name' $NewName -CData
    # connectors and agent links resolve blocks by name: every reference must follow
    foreach ($r in (Get-XAll $cls "Connectors/Connector//*[local-name()='ItemName']")) {
        if ($r.InnerText.Trim() -eq $Block) {
            while ($r.HasChildNodes) { [void]$r.RemoveChild($r.FirstChild) }
            [void]$r.AppendChild($Context.Doc.CreateCDataSection($NewName))
            $touched++
        }
    }
    foreach ($r in (Get-XAll $cls "AgentLinks//*[local-name()='ItemName']")) {
        if ($r.InnerText.Trim() -eq $Block) {
            while ($r.HasChildNodes) { [void]$r.RemoveChild($r.FirstChild) }
            [void]$r.AppendChild($Context.Doc.CreateCDataSection($NewName))
            $touched++
        }
    }
    $Context.Dirty = $true
    Write-AlpLog $Context ("rename-block {0} -> {1} ({2} references)" -f $Block, $NewName, $touched)
    Write-Warning "Java action code is not rewritten: check any code that mentions '$Block'."
    return $touched
}

# ---------------------------------------------------------------- gates
function Test-Alp {
    <#
        The gates of .clinerules and STRUCTURE.md section 14. Every check re-reads the
        serialized document, so it validates exactly what would be written to disk.
    #>
    param($Context, [switch]$ThrowOnFailure)

    $results = New-Object System.Collections.Generic.List[object]
    $add = {
        param($gate, $ok, $detail)
        $results.Add([pscustomobject]@{ gate = $gate; ok = [bool]$ok; detail = $detail })
    }

    $doc2 = $null
    try {
        $doc2 = New-Object System.Xml.XmlDocument
        $doc2.LoadXml($Context.Doc.OuterXml)
        & $add 'well-formed' $true 'serialized workspace parses as XML'
    }
    catch {
        & $add 'well-formed' $false $_.Exception.Message
        $doc2 = $null
    }

    if ($null -ne $doc2) {
        $seen = @{}
        $dupes = New-Object System.Collections.Generic.List[string]
        foreach ($n in (Get-XAll $doc2 "//*[local-name()='Id']")) {
            $t = $n.InnerText.Trim()
            if ($t -eq '') { continue }
            if ($seen.ContainsKey($t)) { $dupes.Add($t) } else { $seen[$t] = 1 }
        }
        $idDetail = if ($dupes.Count -eq 0) { '{0} ids, all unique' -f $seen.Count } else { 'duplicates: ' + (($dupes | Sort-Object -Unique) -join ', ') }
        & $add 'unique ids' ($dupes.Count -eq 0) $idDetail

        $vocab = $null
        try { $vocab = Get-AlpVocabulary } catch { $vocab = $null }
        $known = @()
        if ($null -ne $vocab) { $known = @($vocab.blockClasses | ForEach-Object { $_.class }) }

        $blockNameIssues = New-Object System.Collections.Generic.List[string]
        $refIssues = New-Object System.Collections.Generic.List[string]
        $portIssues = New-Object System.Collections.Generic.List[string]
        $typeIssues = New-Object System.Collections.Generic.List[string]

        foreach ($cls in (Get-XAll $doc2 "/AnyLogicWorkspace/Model/ActiveObjectClasses/ActiveObjectClass")) {
            $clsName = Get-XText $cls 'Name'
            $names = New-Object System.Collections.Generic.List[string]
            $types = @{}
            foreach ($b in (Get-XAll $cls "EmbeddedObjects/EmbeddedObject")) {
                $bn = Get-XText $b 'Name'
                $bt = Get-BlockType $b
                $types[$bn] = $bt
                if ($names -contains $bn) { $blockNameIssues.Add("$clsName/$bn") }
                $names.Add($bn)
                if ($known.Count -gt 0 -and $known -notcontains $bt) {
                    # a population points at a model-local agent class, which is legitimate
                    $isLocal = ($null -ne (Get-X $doc2 "/AnyLogicWorkspace/Model/ActiveObjectClasses/ActiveObjectClass[*[local-name()='Name']/text()='$bt']"))
                    if (-not $isLocal) { $typeIssues.Add("$clsName/$bn -> $bt") }
                }
            }
            foreach ($c in (Get-XAll $cls "Connectors/Connector")) {
                $cid = Get-XText $c 'Id'
                foreach ($side in @('Source', 'Target')) {
                    $blockRef = Get-XText (Get-X $c "${side}EmbeddedObjectReference") 'ItemName'
                    $portRef = Get-XText (Get-X $c "${side}ConnectableItemReference") 'ItemName'
                    if (-not $types.ContainsKey($blockRef)) {
                        $refIssues.Add("connector $cid $side -> '$blockRef' (not a block of $clsName)")
                        continue
                    }
                    $ports = Get-ClassPorts -Type $types[$blockRef]
                    if ($ports.Count -gt 0 -and $ports -notcontains $portRef) {
                        $portIssues.Add("connector $cid $side port '$portRef' on $($types[$blockRef])/$blockRef")
                    }
                }
            }
        }

        $bnDetail = if ($blockNameIssues.Count -eq 0) { 'unique inside every class' } else { 'duplicates: ' + ($blockNameIssues -join ', ') }
        $refDetail = if ($refIssues.Count -eq 0) { 'every connector names an existing block' } else { $refIssues -join '; ' }
        $portDetail = if ($portIssues.Count -eq 0) { 'every port is in the harvested vocabulary' } else { $portIssues -join '; ' }
        $typeDetail = if ($typeIssues.Count -eq 0) { 'every block class is in the catalog' } else { $typeIssues -join '; ' }
        & $add 'unique block names' ($blockNameIssues.Count -eq 0) $bnDetail
        & $add 'references resolve' ($refIssues.Count -eq 0) $refDetail
        & $add 'ports legal' ($portIssues.Count -eq 0) $portDetail
        & $add 'block classes known' ($typeIssues.Count -eq 0) $typeDetail

        $expIssues = New-Object System.Collections.Generic.List[string]
        $classIds = @(Get-XAll $doc2 "/AnyLogicWorkspace/Model/ActiveObjectClasses/ActiveObjectClass" | ForEach-Object { Get-XText $_ 'Id' })
        foreach ($e in (Get-XAll $doc2 "/AnyLogicWorkspace/Model/Experiments/*")) {
            if ($e.HasAttribute('ActiveObjectClassId')) {
                $t = $e.GetAttribute('ActiveObjectClassId')
                if ($classIds -notcontains $t) { $expIssues.Add("experiment '$($e.LocalName)' -> $t") }
            }
        }
        $expDetail = if ($expIssues.Count -eq 0) { 'experiments point at an existing class' } else { $expIssues -join '; ' }
        & $add 'experiment target' ($expIssues.Count -eq 0) $expDetail
    }

    $failed = @($results | Where-Object { -not $_.ok })
    foreach ($r in $results) {
        $mark = if ($r.ok) { 'PASS' } else { 'FAIL' }
        Write-Host ("  [{0}] {1}: {2}" -f $mark, $r.gate, $r.detail)
    }
    if ($failed.Count -gt 0 -and $ThrowOnFailure) {
        throw ("{0} gate(s) failed: {1}" -f $failed.Count, (($failed | ForEach-Object { $_.gate }) -join ', '))
    }
    return $results
}

function Get-AlpSummary {
    param($Context)
    $model = Get-X $Context.Doc "/AnyLogicWorkspace/Model"
    $classNodes = $Context.Doc.SelectNodes("/AnyLogicWorkspace/Model/ActiveObjectClasses/ActiveObjectClass")
    $blockNodes = $Context.Doc.SelectNodes("/AnyLogicWorkspace/Model/ActiveObjectClasses/ActiveObjectClass/EmbeddedObjects/EmbeddedObject")
    $linkNodes = $Context.Doc.SelectNodes("/AnyLogicWorkspace/Model/ActiveObjectClasses/ActiveObjectClass/Connectors/Connector")
    return [pscustomobject][ordered]@{
        path       = $Context.Path
        modelName  = Get-XText $model 'Name'
        timeUnit   = Get-XText $model 'ModelTimeUnit'
        classes    = $classNodes.Count
        blocks     = $blockNodes.Count
        connectors = $linkNodes.Count
        changes    = $Context.Log.Count
    }
}

# ---------------------------------------------------------------- cli subset
# Dot-sourcing runs none of this; the generator calls the functions directly.
if (-not [string]::IsNullOrWhiteSpace($Operation)) {
    switch ($Operation) {
        'Info' {
            if ([string]::IsNullOrWhiteSpace($Alp)) { throw '-Alp is required for -Operation Info' }
            $ctx = Open-Alp -Path $Alp
            Get-AlpSummary -Context $ctx | Format-List
        }
        'Test' {
            if ([string]::IsNullOrWhiteSpace($Alp)) { throw '-Alp is required for -Operation Test' }
            $ctx = Open-Alp -Path $Alp
            $res = Test-Alp -Context $ctx
            if (@($res | Where-Object { -not $_.ok }).Count -gt 0) { exit 1 }
        }
        'NewProject' {
            if ([string]::IsNullOrWhiteSpace($From) -or [string]::IsNullOrWhiteSpace($To)) {
                throw '-From and -To are required for -Operation NewProject'
            }
            $ctx = New-AlpProject -From $From -To $To -ModelName $ModelName -JavaPackage $JavaPackage -CopySidecarAssets
            Get-AlpSummary -Context $ctx | Format-List
        }
        default { throw "unknown operation '$Operation'" }
    }
}
