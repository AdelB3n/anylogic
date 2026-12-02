#Requires -Version 5.1
<#
.SYNOPSIS
    Turns catalog\_raw_alp_inventory.json into the files the generator consumes.

.DESCRIPTION
    Reads the raw inventory (never the .alp files, never templates\) and writes:

        catalog\index.json               one entry per template, ready to query
        catalog\_template_meta.json      provenance: sha256, size, versions, libraries
        catalog\_capability_matrix.json  block class x template counts (what can be cloned)
        catalog\STRUCTURE.md             the .alp schema as verified in this library

    The capability matrix is pure fact: it counts the instances that exist. It does not
    decide what the TelaioTech specification needs - that comparison belongs to
    New-ModelFromTemplate.ps1, which owns the specification side.

.PARAMETER InventoryJson
    Raw inventory written by Get-AlpInventory.ps1.

.PARAMETER OutDir
    Destination folder (catalog). Created when missing.
#>
[CmdletBinding()]
param(
    [string]$InventoryJson,
    [string]$OutDir
)

$ErrorActionPreference = 'Stop'

$scriptDir = $PSCommandPath
if ([string]::IsNullOrEmpty($scriptDir)) { $scriptDir = $MyInvocation.MyCommand.Path }
$scriptDir = Split-Path -Parent $scriptDir
if ([string]::IsNullOrEmpty($InventoryJson)) { $InventoryJson = Join-Path $scriptDir '..\catalog\_raw_alp_inventory.json' }
if ([string]::IsNullOrEmpty($OutDir)) { $OutDir = Join-Path $scriptDir '..\catalog' }

$InventoryJson = [System.IO.Path]::GetFullPath($InventoryJson)
$OutDir = [System.IO.Path]::GetFullPath($OutDir)
if (-not (Test-Path -LiteralPath $InventoryJson)) {
    throw "Inventory not found: $InventoryJson - run scripts\Get-AlpInventory.ps1 first."
}
if (-not (Test-Path -LiteralPath $OutDir)) { New-Item -ItemType Directory -Path $OutDir -Force | Out-Null }

$inv = Get-Content -LiteralPath $InventoryJson -Raw | ConvertFrom-Json

# Package -> family. Only packages that actually appear in the library are mapped; anything
# else is 'model-local' because it is a class defined inside that project.
function Get-Family {
    param([string]$Package)
    switch ($Package) {
        'com.anylogic.libraries.processmodeling' { return 'process-library' }
        'com.anylogic.libraries.pedestrian' { return 'pedestrian-library' }
        'com.anylogic.libraries.material_handling' { return 'material-handling-library' }
        'com.anylogic.libraries.modules.rack_system_module' { return 'rack-system-library' }
        'com.anylogic.libraries.modules.markup_descriptors' { return 'markup-library' }
        default { return 'model-local' }
    }
}

# Standard PML block classes that were searched for and are NOT present anywhere in the
# library. This is a documented negative result, not an assumption.
$notPresent = @(
    'Service', 'SelectOutput', 'SelectOutput5', 'Split', 'Combine', 'Batch', 'Match', 'Assembler',
    'Schedule', 'Failure', 'Hold', 'Wait', 'TimeMeasureStart', 'TimeMeasureEnd',
    'StatisticsContinuous', 'StatisticsDiscrete', 'ResourceUnit', 'ResourceAttractor', 'Event'
)
$presentClasses = @($inv.blockClasses | ForEach-Object { $_.class })
$absenceReport = foreach ($n in $notPresent) {
    [ordered]@{ class = $n; present = ($presentClasses -contains $n); instances = 0 }
}

# ---------------------------------------------------------------- per template index
$templates = New-Object System.Collections.Generic.List[object]
foreach ($p in $inv.projects) {
    $blockCounts = [ordered]@{}
    $portUsage = [ordered]@{}
    $classSummaries = New-Object System.Collections.Generic.List[object]
    foreach ($cls in $p.classes) {
        foreach ($b in $cls.blocks) {
            if ([string]::IsNullOrEmpty($b.class)) { continue }
            if ($blockCounts.Contains($b.class)) { $blockCounts[$b.class]++ } else { $blockCounts[$b.class] = 1 }
        }
        foreach ($c in $cls.connectors) {
            foreach ($port in @($c.sourcePort, $c.targetPort)) {
                if ([string]::IsNullOrEmpty($port)) { continue }
                if ($portUsage.Contains($port)) { $portUsage[$port]++ } else { $portUsage[$port] = 1 }
            }
        }
        $classSummaries.Add([ordered]@{
            name               = $cls.name
            id                 = $cls.id
            isMain             = $cls.isMain
            declarations       = $cls.declarationCount
            functions          = @($cls.functions).Count
            blocks             = @($cls.blocks).Count
            connectors         = @($cls.connectors).Count
            agentLinks         = @($cls.agentLinks).Count
            statechartElements = if ($null -ne $cls.statechart) { $cls.statechart.count } else { 0 }
        })
    }

    $packages = @($p.classes | ForEach-Object { $_.blocks } | Where-Object { $_.class } |
        ForEach-Object { $_.package } | Sort-Object -Unique)
    $families = @($packages | ForEach-Object { Get-Family -Package $_ })

    $templates.Add([ordered]@{
        id              = $p.id
        name            = $p.fileName
        file            = $p.file
        folder          = $p.folder
        sha256          = $p.sha256
        sizeKB          = $p.sizeKB
        lastWrite       = $p.lastWrite
        anylogicVersion = $p.anylogicVersion
        alpVersion      = $p.alpVersion
        modelName       = $p.modelName
        javaPackage     = $p.javaPackage
        timeUnit        = $p.timeUnit
        libraries       = @($p.libraries)
        families        = $families
        classCount      = @($p.classes).Count
        mainClass       = (@($p.classes | Where-Object { $_.isMain } | ForEach-Object { $_.name }) -join ',')
        blockCount      = $p.blockCount
        connectorCount  = $p.connectorCount
        blockClasses    = $blockCounts
        portUsage       = $portUsage
        classes         = $classSummaries
        experiments     = @($p.experiments)
        sidecarAssets   = @($p.sidecarAssets)
        capabilities    = [ordered]@{
            hasProcessFlow        = ($p.connectorCount -gt 0)
            hasDeclarations       = (@($p.classes | Where-Object { $_.declarationCount -gt 0 }).Count -gt 0)
            hasFunctions          = (@($p.classes | Where-Object { @($_.functions).Count -gt 0 }).Count -gt 0)
            hasAgentPopulation    = (@($p.classes | ForEach-Object { $_.blocks } | Where-Object { $_.replicaFlag -eq 'true' }).Count -gt 0)
            hasStatechart         = (@($p.classes | Where-Object { $null -ne $_.statechart }).Count -gt 0)
            hasAgentLinks         = (@($p.classes | Where-Object { @($_.agentLinks).Count -gt 0 }).Count -gt 0)
            hasPedestrian         = ($families -contains 'pedestrian-library')
            hasMaterialHandling   = (($families -contains 'material-handling-library') -or ($families -contains 'rack-system-library'))
            hasCustomAgentClasses = (@($p.classes | Where-Object { -not $_.isMain }).Count -gt 0)
        }
    })
}

# ---------------------------------------------------------------- capability matrix
$matrix = New-Object System.Collections.Generic.List[object]
foreach ($bc in $inv.blockClasses) {
    if ([string]::IsNullOrEmpty($bc.class)) { continue }
    $per = [ordered]@{}
    foreach ($t in $templates) {
        $count = 0
        # $t.blockClasses is an OrderedDictionary: .PSObject.Properties would enumerate the
        # dictionary's members, so membership and lookup go through the dictionary API.
        if ($t.blockClasses.Contains($bc.class)) { $count = $t.blockClasses[$bc.class] }
        $per[$t.name] = $count
    }
    $matrix.Add([ordered]@{
        class               = $bc.class
        package             = $bc.package
        family              = Get-Family -Package $bc.package
        instances           = $bc.instances
        templates           = $per
        cloneableParameters = @($bc.sampledParameters)
    })
}

# ---------------------------------------------------------------- write json files
$index = [ordered]@{
    generatedAt   = (Get-Date).ToString('yyyy-MM-ddTHH:mm:ss')
    generatedBy   = 'Build-Catalog.ps1'
    inventory     = $InventoryJson
    templateCount = $templates.Count
    # [object[]] cast, not @(): PowerShell 5.1 throws "Argument types do not match" when
    # an array built from a List of OrderedDictionary is stored as a dictionary value.
    templates     = [object[]]$templates
}

$meta = [ordered]@{
    generatedAt    = (Get-Date).ToString('yyyy-MM-ddTHH:mm:ss')
    generatedBy    = 'Build-Catalog.ps1'
    note           = 'Provenance of every template. Re-run Get-AlpInventory.ps1 + Build-Catalog.ps1 after any template change.'
    declarationKinds = $inv.declarationKinds
    templates      = [object[]]@($templates | ForEach-Object {
        [ordered]@{
            id              = $_.id
            name            = $_.name
            file            = $_.file
            sha256          = $_.sha256
            sizeKB          = $_.sizeKB
            lastWrite       = $_.lastWrite
            anylogicVersion = $_.anylogicVersion
            alpVersion      = $_.alpVersion
            timeUnit        = $_.timeUnit
            javaPackage     = $_.javaPackage
            libraries       = $_.libraries
            families        = $_.families
            sidecarAssets   = $_.sidecarAssets
        }
    })
}

$capabilities = [ordered]@{
    generatedAt      = (Get-Date).ToString('yyyy-MM-ddTHH:mm:ss')
    generatedBy      = 'Build-Catalog.ps1'
    templateCount    = $templates.Count
    blockClasses     = [object[]]$matrix
    absentClasses    = [object[]]$absenceReport
    portVocabulary   = $inv.portVocabulary
    referenceSurface = $inv.referenceSurface
    unresolvedRefs   = @($inv.unresolvedRefs)
}

$index | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath (Join-Path $OutDir 'index.json') -Encoding UTF8
$meta | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $OutDir '_template_meta.json') -Encoding UTF8
$capabilities | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $OutDir '_capability_matrix.json') -Encoding UTF8

# ---------------------------------------------------------------- STRUCTURE.md
# Single quoted strings only: backticks stay literal there, which keeps code fences intact.
$sb = New-Object System.Text.StringBuilder
function Line { param([string]$Text) [void]$sb.AppendLine($Text) }

Line '# STRUCTURE.md - the .alp schema as it exists in templates\'
Line ''
Line ('Generated by `scripts\Build-Catalog.ps1` on {0} from `catalog\_raw_alp_inventory.json`.' -f (Get-Date).ToString('yyyy-MM-dd HH:mm'))
Line ''
Line 'Every statement below was checked against the real files in `templates\`. Where the'
Line 'library is silent the document says so instead of describing AnyLogic in general: this'
Line 'file is the contract between the templates, the inventory and the editor library.'
Line ''
Line '## 1. Templates in this library'
Line ''
Line '| Template | AnyLogic | ALP | Time unit | Classes | Blocks | Connectors | Families |'
Line '|---|---|---|---|---|---|---|---|'
foreach ($t in $templates) {
    Line ('| `{0}` | {1} | {2} | {3} | {4} | {5} | {6} | {7} |' -f `
            $t.file, $t.anylogicVersion, $t.alpVersion, $t.timeUnit, $t.classCount, $t.blockCount, $t.connectorCount, ($t.families -join ', '))
}
Line ''
Line ('Total: {0} templates, {1} block classes, {2} declarations, {3} connector references that do not resolve.' -f `
        $templates.Count, $matrix.Count, (@($inv.declarationKinds.PSObject.Properties | ForEach-Object { $_.Value } | Measure-Object -Sum).Sum), $inv.unresolvedRefs.Count)
Line ''
Line '## 2. Workspace skeleton'
Line ''
Line '    <AnyLogicWorkspace WorkspaceVersion AlpVersion AnyLogicVersion>'
Line '      <Model>'
Line '        <Id> <Name> <EngineVersion> <JavaPackageName> <ModelTimeUnit>'
Line '        <ActiveObjectClasses>'
Line '          <ActiveObjectClass>                      <- a class; the one named Main is the root'
Line '            <Id> <Name> <FlowChartsUsage>'
Line '            <Variables>                            <- optional'
Line '              <Variable Class="Parameter">         <- a declaration, not a block'
Line '                <Name>'
Line '                <Properties ModificatorType="STATIC">'
Line '                  <Type>double</Type>              <- the declared type lives here'
Line '                  <UnitType>NONE</UnitType>'
Line '                  <DefaultValue Class="CodeValue"><Code>0.01</Code></DefaultValue>'
Line '                </Properties>'
Line '              </Variable>'
Line '            </Variables>'
Line '            <Functions><Function><Name><ReturnType><Parameters><Parameter><Code>'
Line '            <Connectors><Connector>...</Connector></Connectors>'
Line '            <AgentLinks><AgentLink>...</AgentLink></AgentLinks>'
Line '            <EmbeddedObjects><EmbeddedObject>...</EmbeddedObject></EmbeddedObjects>'
Line '            <StatechartElements>...</StatechartElements>'
Line '            <Presentation>...</Presentation>'
Line '          </ActiveObjectClass>'
Line '        </ActiveObjectClasses>'
Line '        <Experiments><SimulationExperiment ActiveObjectClassId="...">'
Line '      </Model>'
Line '    </AnyLogicWorkspace>'
Line ''
Line 'Three traps, all verified:'
Line ''
Line '1. **There is no `<Parameter>` tag at class level.** A model parameter is'
Line '   `<Variable Class="Parameter">`; its type is `<Properties><Type>`, its default is'
Line '   `<Properties><DefaultValue><Code>`. Filtering on a tag named `Parameter` returns nothing'
Line '   except block parameters and function arguments - the earlier version of'
Line '   `Get-AlpInventory.ps1` did exactly that and reported zero parameters for every template.'
Line ('2. **`//ActiveObjectClass` is not the class list.** The same tag is reused for type ' +
        'references (`<EmbeddedObject><ActiveObjectClass><PackageName><ClassName>`) and for ' +
        'presentation stubs. In this library the wildcard finds 60 nodes for 6 real classes. ' +
        'Only `/AnyLogicWorkspace/Model/ActiveObjectClasses/ActiveObjectClass` is exact.')
Line '3. In PowerShell the XML adapter resolves `$element.Name` to a child `<Name>` element when'
Line '   one exists. All tooling here uses XPath with `local-name()` and never reads `.Name`.'
Line ''
Line '## 3. Declarations (parameters, variables)'
Line ''
Line ('Declarations observed in this library: {0}.' -f (($inv.declarationKinds.PSObject.Properties | ForEach-Object { '{0}={1}' -f $_.Name, $_.Value }) -join ', '))
Line ''
Line '    <Variables>'
Line '      <Variable Class="Parameter">'
Line '        <Id>1684800634904</Id>'
Line '        <Name><![CDATA[AdEffectiveness]]></Name>'
Line '        <Properties SaveInSnapshot="true" ModificatorType="STATIC">'
Line '          <Type><![CDATA[double]]></Type>'
Line '          <UnitType><![CDATA[NONE]]></UnitType>'
Line '          <SdArray>false</SdArray>'
Line '          <DefaultValue Class="CodeValue"><Code><![CDATA[0.01]]></Code></DefaultValue>'
Line '          <ParameterEditor><EditorContolType>TEXT_BOX</EditorContolType>...</ParameterEditor>'
Line '        </Properties>'
Line '      </Variable>'
Line '    </Variables>'
Line ''
Line '`Class` is the declaration kind (`Parameter` in every template here), `Properties/Type` is'
Line 'the Java type. A declaration has no `Value` child of its own: the default is'
Line '`Properties/DefaultValue`, which uses the same value encoding as block parameters.'
Line 'Function arguments are `<Function><Parameters><Parameter>` and are the only other place'
Line 'where a `Parameter` tag appears at class level.'
Line ''
Line '## 4. Blocks'
Line ''
Line 'A block is an `<EmbeddedObject>` that is a DIRECT child of `<EmbeddedObjects>`:'
Line ''
Line '    <EmbeddedObjects>'
Line '      <EmbeddedObject>'
Line '        <Id>1728052437120</Id>'
Line '        <Name><![CDATA[sourcebodies]]></Name>'
Line '        <X>30</X><Y>60</Y>'
Line '        <ActiveObjectClass>'
Line '          <PackageName><![CDATA[com.anylogic.libraries.processmodeling]]></PackageName>'
Line '          <ClassName><![CDATA[Source]]></ClassName>       <- the block type'
Line '        </ActiveObjectClass>'
Line '        <GenericParameterSubstitute><GenericParameterSubstituteReference>...</...>'
Line '        <Parameters>'
Line '          <Parameter><Name><![CDATA[arrivalType]]></Name>'
Line '                    <Value Class="CodeValue"><Code><![CDATA[self.INTERARRIVAL_TIME]]></Code></Value>'
Line '          </Parameter>'
Line '        </Parameters>'
Line '        <ReplicationFlag>false</ReplicationFlag>'
Line '        <Replication Class="CodeValue"><Code><![CDATA[100]]></Code></Replication>'
Line '        <CollectionType>ARRAY_LIST_BASED</CollectionType>'
Line '      </EmbeddedObject>'
Line '    </EmbeddedObjects>'
Line ''
Line 'Nested `<EmbeddedObject>` elements also appear under `<Presentation>/.../<PolygonNode>`'
Line 'and under `<Parameter><Value><EntityEmbeddedObject>`; neither is a block, and neither'
Line 'carries an `<Id>` in the same id space. The inventory only reads the direct children.'
Line '<GenericParameterSubstitute> must be copied together with the block: it is the link to the'
Line 'library parameter set of that class, and a clone without it is not a legal instance.'
Line ''
Line '## 5. Parameter values'
Line ''
Line '<Value> carries its own encoding in a `Class` attribute. Only these four were observed:'
Line ''
Line '| Value Class | Shape | Meaning |'
Line '|---|---|---|'
Line '| `CodeValue` | `<Code>java</Code>` | a Java expression |'
Line '| `CodeUnitValue` | `<Code>..</Code><Unit Class="TimeUnits">MINUTE</Unit>` | expression plus a unit |'
Line '| `Double` | text | plain number |'
Line '| `EntityCodeValue` | `<IsAgentEntity>true</IsAgentEntity><EntityEmbeddedObject><ActiveObjectClass>` | reference to an agent class (the entity type a Source creates) |'
Line ''
Line 'A parameter element with only `<Name>` and no `<Value>` is unset: AnyLogic then uses the'
Line 'library default. The inventory records it as absent rather than inventing a value.'
Line ''
Line 'Action hooks are ordinary parameters whose name starts with `on`: Delay exposes'
Line '`onEnter`, `onAtExit`, `onExit`, `onRemove`; Source exposes `onBeforeArrival`, `onAtExit`,'
Line '`onExit`, `onDiscard`. The Java code is `<Value Class="CodeValue"><Code>`.'
Line ''
Line '## 6. Connectors and the port model'
Line ''
Line '    <Connectors>'
Line '      <Connector>'
Line '        <Id>1728060222027</Id>'
Line '        <Name><![CDATA[connector]]></Name>'
Line '        <SourceEmbeddedObjectReference>            <- which block (by NAME)'
Line '          <PackageName><![CDATA[smallfactory]]></PackageName>'
Line '          <ClassName><![CDATA[Main]]></ClassName>'
Line '          <ItemName><![CDATA[queuebodies]]></ItemName>'
Line '        </SourceEmbeddedObjectReference>'
Line '        <SourceConnectableItemReference>           <- which port on that block'
Line '          <PackageName><![CDATA[com.anylogic.libraries.processmodeling]]></PackageName>'
Line '          <ClassName><![CDATA[Queue]]></ClassName>'
Line '          <ItemName><![CDATA[in]]></ItemName>'
Line '        </SourceConnectableItemReference>'
Line '        <TargetEmbeddedObjectReference>...</TargetEmbeddedObjectReference>'
Line '        <TargetConnectableItemReference>...</TargetConnectableItemReference>'
Line '        <Points><Point><X>0</X><Y>0</Y></Point>...</Points>'
Line '      </Connector>'
Line '    </Connectors>'
Line ''
Line 'Connections are resolved by name, not by id: renaming a block means editing every'
Line '`*EmbeddedObjectReference/ItemName` that mentions it, and rewiring means rewriting the'
Line 'four reference elements. `Points` only affects the drawing and may be copied from any'
Line 'connector of the same project.'
Line ''
Line 'The two port columns below are the XML element names, not the flow direction. The same'
Line 'class and port land on either side: `smallfactory` writes `Queue.in -> Source.out` (the'
Line 'receiver on the Source side) while `JOB SHOP` also writes `Source.out -> MoveTo.in` (the'
Line 'emitter on the Source side). `declaredSource`/`declaredTarget` therefore record only where'
Line 'a port was seen; a connector means "these two ports meet" and nothing more. Flow can be'
Line 'reasoned about from the port names (`in`, `out`, `out1`) and `allPorts` alone.'
Line ''
Line 'Port names harvested from real connectors (this is the complete legal vocabulary):'
Line ''
Line '| Block class | Ports on declaredSource side | Ports on declaredTarget side | All |'
Line '|---|---|---|---|'
foreach ($k in ($inv.portVocabulary.PSObject.Properties.Name | Sort-Object)) {
    $v = $inv.portVocabulary.$k
    Line ('| `{0}` | {1} | {2} | {3} |' -f $k, (($v.declaredSource) -join ', '), (($v.declaredTarget) -join ', '), (($v.allPorts) -join ', '))
}
Line ''
Line 'A port name that does not appear in this table was never observed in this library and must'
Line 'not be used.'
Line ''
Line '## 7. Populations and replication'
Line ''
Line 'An agent population is an `<EmbeddedObject>` whose `ActiveObjectClass` points at a'
Line 'model-local class (for example `Consumer` in `market.alp`):'
Line ''
Line '        <ReplicationFlag>true</ReplicationFlag>'
Line '        <Replication Class="CodeValue"><Code><![CDATA[500]]></Code></Replication>'
Line '        <CollectionType>ARRAY_LIST_BASED</CollectionType>'
Line ''
Line '`ReplicationFlag=false` means the element is a single instance (every process block).'
Line '`Replication` is still present with a default of `100` even when the flag is false, so the'
Line 'flag - not the value - decides whether it is a population.'
Line ''
Line '## 8. Statecharts'
Line ''
Line 'There is no `<Statechart>` tag. A statechart is a container per class:'
Line ''
Line '    <StatechartElements>'
Line '      <StatechartElement><Id>..</Id><Name><![CDATA[PotentialUser]]></Name>...</StatechartElement>'
Line '    </StatechartElements>'
Line ''
Line 'States, transitions and the chart frame are all `StatechartElement` entries distinguished by'
Line 'their inner structure, and they are referenced through `<StatechartReference>`. In `market`'
Line 'and `WOM` these are the only mechanism used to model consumer behaviour.'
Line ''
Line '## 9. Agent links'
Line ''
Line '`<AgentLinks>` holds `<AgentLink>` and `<AgentLinkBidirectional>` entries whose targets are'
Line 'listed as `ItemName` references, with `<Bidirectional>`, `<ConnectionsId>` and'
Line '`<HandleReceiveInConnections>` describing the link. The inventory stores the reference names'
Line 'as found and does not interpret them.'
Line ''
Line '## 10. Experiments'
Line ''
Line '    <Experiments>'
Line '      <SimulationExperiment ActiveObjectClassId="1728052131405">'
Line '        <Name><![CDATA[Simulation]]></Name>'
Line '        <RandomNumberGenerationType>fixedSeed</RandomNumberGenerationType>'
Line '        <SeedValue>11042023</SeedValue>'
Line '        <ModelTimeProperties>'
Line '          <StopOption>Stop at specified date</StopOption>'
Line '          <FinalTime>28800.0</FinalTime>'
Line '        </ModelTimeProperties>'
Line '      </SimulationExperiment>'
Line '    </Experiments>'
Line ''
Line '`ActiveObjectClassId` must equal the `<Id>` of an existing class. Every template uses'
Line '`fixedSeed`; `StopOption` is `Never` with `FinalTime=100.0` in five of six templates.'
Line ''
Line '## 11. Reference surface'
Line ''
Line 'These are the elements that point at something else. Copying or renaming anything means'
Line 'keeping them consistent - they are the reason a blind string replace is not enough:'
Line ''
Line '| Element | Count in library |'
Line '|---|---|'
foreach ($k in ($inv.referenceSurface.PSObject.Properties.Name | Sort-Object)) {
    Line ('| `{0}` | {1} |' -f $k, $inv.referenceSurface.$k)
}
Line ''
Line '`GenericParameterSubstituteReference` and `TableReference` occur at an identical rate in'
Line 'every template: the substitute reference is how a cloned block is bound to the parameter'
Line 'table of its library class, so the two must always be copied together.'
Line ''
Line '## 12. Block classes available for cloning'
Line ''
Line '| Class | Family | Instances | Templates using it |'
Line '|---|---|---|---|'
foreach ($m in $matrix) {
    $usedBy = @($m.templates.Keys | Where-Object { $m.templates[$_] -gt 0 })
    Line ('| `{0}` | {1} | {2} | {3} |' -f $m.class, $m.family, $m.instances, ($usedBy -join ', '))
}
Line ''
Line '## 13. Missing from this library'
Line ''
Line 'Searched for in all templates, found in none:'
Line ''
Line '| Class | Present |'
Line '|---|---|'
foreach ($a in $absenceReport) {
    Line ('| `{0}` | {1} |' -f $a.class, $a.present)
}
Line ''
Line 'Consequences for any model that needs them:'
Line ''
Line '- A **service** can be built from `Seize -> Delay -> Release` (all three exist here).'
Line '- **Selection, splitting, batching, matching** (`SelectOutput`, `Split`, `Combine`, `Batch`,'
Line '  `Match`), **shift schedules**, **failures**, **hold/wait** and the **time-measure** blocks'
Line '  have no legal substitute in this library. They must not be hand-written into the XML:'
Line '  the schema of those elements was never observed here, and .clinerules 4.8 forbids'
Line '  invented XML. Drop a real .alp that contains them into `templates\`, then re-run this'
Line '  pipeline - the class appears in the matrix and becomes cloneable.'
Line '- `Service` itself is absent as a block class; use Seize/Delay/Release unless a template'
Line '  with a genuine `Service` is added.'
Line ''
Line '## 14. Gates every editor run must pass'
Line ''
Line '`scripts\AlpEdit.ps1 -Command Test` implements these after each change:'
Line ''
Line '| Gate | Rule |'
Line '|---|---|'
Line '| Well formed | the saved file re-parses as XML |'
Line '| Unique ids | no `<Id>` appears twice anywhere in the workspace |'
Line '| Unique block names | block names are unique per class (connectors resolve by name) |'
Line '| References resolve | every connector ItemName exists as a block in that class |'
Line '| Ports legal | every connector port appears in the vocabulary of its block class |'
Line '| Experiment target | `ActiveObjectClassId` matches a real class id |'
Line ''
Line '## 15. Regenerate'
Line ''
Line '    powershell -NoProfile -File scripts\Get-AlpInventory.ps1'
Line '    powershell -NoProfile -File scripts\Build-Catalog.ps1'
Line ''
Line 'Outputs: `catalog\_raw_alp_inventory.json`, `catalog\_port_vocabulary.json`,'
Line '`catalog\index.json`, `catalog\_template_meta.json`, `catalog\_capability_matrix.json`,'
Line '`catalog\STRUCTURE.md`.'
Line ''

$structurePath = Join-Path $OutDir 'STRUCTURE.md'
[System.IO.File]::WriteAllText($structurePath, $sb.ToString(), (New-Object System.Text.UTF8Encoding($false)))

Write-Host ("templates     : {0}" -f $templates.Count)
Write-Host ("block classes : {0}" -f $matrix.Count)
Write-Host ("absent classes: {0} of {1} probed" -f (@($absenceReport | Where-Object { -not $_.present })).Count, $absenceReport.Count)
Write-Host ("written       : {0}" -f (Join-Path $OutDir 'index.json'))
Write-Host ("written       : {0}" -f (Join-Path $OutDir '_template_meta.json'))
Write-Host ("written       : {0}" -f (Join-Path $OutDir '_capability_matrix.json'))
Write-Host ("written       : {0}" -f $structurePath)





