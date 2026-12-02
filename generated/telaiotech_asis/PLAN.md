# PLAN - TelaioTech_ASIS

Generated 2026-12-02 01:21 by `scripts\New-ModelFromTemplate.ps1`.

* spec graph: `C:\Users\ShkoupPc\Documents\management engineering BG\OM\AnyLogicAI\specifications\spec_graph.json` (sha256 A6E75CFEE5C1BE110F0511F4E97385EF5857077F7F5703C8C57EBCC96BC3AA31)
* catalog   : `catalog\index.json`, `catalog\_capability_matrix.json`
* status    : **BLOCKED - the library cannot express the whole specification**

## 1. Requirements against the library

| Spec block type | Count | Resolution | Detail |
|---|---|---|---|
| `Source` | 1 | direct | available in the library |
| `Service` | 17 | composite | no Service block in the library; built from Seize -> Delay -> Release -> ResourcePool |
| `SelectOutput` | 5 | unsupported | no SelectOutput block in the library and no legal substitute (see catalog\STRUCTURE.md section 13) |
| `Split` | 1 | unsupported | no Split block in the library and no legal substitute (see catalog\STRUCTURE.md section 13) |
| `Combine` | 1 | unsupported | no Combine block in the library and no legal substitute (see catalog\STRUCTURE.md section 13) |
| `Sink` | 1 | direct | available in the library |
| `ResourcePool` | 1 | direct | available in the library |

## 2. Template ranking

| Template | Score | Blocks | Connectors | Time unit | Notes |
|---|---|---|---|---|---|
| `JOB SHOP\JOB SHOP.alp` **<- chosen** | 17 | 16 | 11 | Minute | has connectors to clone; extra agent classes must be kept or removed by hand |
| `smallfactory\smallfactory.alp` | 13 | 4 | 3 | Second | has connectors to clone |
| `Airoport\Airoport.alp` | 7 | 8 | 8 | Minute | has connectors to clone; extra agent classes must be kept or removed by hand |
| `market\market.alp` | 0 | 1 | 0 | Second | extra agent classes must be kept or removed by hand |
| `WOM\WOM.alp` | 0 | 1 | 0 | Minute | extra agent classes must be kept or removed by hand |
| `agent_based\agent based\agent based.alp` | 0 | 0 | 0 | Second |  |

Chosen donor: `JOB SHOP\JOB SHOP.alp`

## 3. Planned operations (165)

| # | Kind | Target | Detail |
|---|---|---|---|
| 1 | block | `orderRelease` | clone Source from JOB SHOP\JOB SHOP.alp::sourcePalette |
| 2 | block | `openOrder_seize` | clone Seize (entry of the Service service) |
| 3 | block | `openOrder_delay` | clone Delay (work content) |
| 4 | block | `openOrder_release` | clone Release (exit of the Service service) |
| 5 | connector | `openOrder_seize -> openOrder_delay` | in -> in |
| 6 | connector | `openOrder_delay -> openOrder_release` | out -> in |
| 7 | parameter | `openOrder_seize` | resourceSets = { { Planner } } |
| 8 | parameter | `openOrder_delay` | delayTime = triangular(0.5, 1, 1.5) |
| 9 | block | `verifyOrder_seize` | clone Seize (entry of the Service service) |
| 10 | block | `verifyOrder_delay` | clone Delay (work content) |
| 11 | block | `verifyOrder_release` | clone Release (exit of the Service service) |
| 12 | connector | `verifyOrder_seize -> verifyOrder_delay` | in -> in |
| 13 | connector | `verifyOrder_delay -> verifyOrder_release` | out -> in |
| 14 | parameter | `verifyOrder_seize` | resourceSets = { { Planner } } |
| 15 | parameter | `verifyOrder_delay` | delayTime = triangular(2, 3, 4) |
| 16 | unsupported | `dataComplete` | no SelectOutput block in the library and no legal substitute (see catalog\STRUCTURE.md section 13) |
| 17 | block | `checkMaterial_seize` | clone Seize (entry of the Service service) |
| 18 | block | `checkMaterial_delay` | clone Delay (work content) |
| 19 | block | `checkMaterial_release` | clone Release (exit of the Service service) |
| 20 | connector | `checkMaterial_seize -> checkMaterial_delay` | in -> in |
| 21 | connector | `checkMaterial_delay -> checkMaterial_release` | out -> in |
| 22 | parameter | `checkMaterial_seize` | resourceSets = { { WarehouseOperators } } |
| 23 | parameter | `checkMaterial_delay` | delayTime = triangular(6, 10, 14) |
| 24 | unsupported | `kitComplete` | no SelectOutput block in the library and no legal substitute (see catalog\STRUCTURE.md section 13) |
| 25 | block | `shortage_seize` | clone Seize (entry of the Service service) |
| 26 | block | `shortage_delay` | clone Delay (work content) |
| 27 | block | `shortage_release` | clone Release (exit of the Service service) |
| 28 | connector | `shortage_seize -> shortage_delay` | in -> in |
| 29 | connector | `shortage_delay -> shortage_release` | out -> in |
| 30 | parameter | `shortage_seize` | resourceSets = { { Planner } } |
| 31 | parameter | `shortage_delay` | delayTime = uniform(2, 6) |
| 32 | unsupported | `splitParallel` | no Split block in the library and no legal substitute (see catalog\STRUCTURE.md section 13) |
| 33 | block | `framePrep_seize` | clone Seize (entry of the Service service) |
| 34 | block | `framePrep_delay` | clone Delay (work content) |
| 35 | block | `framePrep_release` | clone Release (exit of the Service service) |
| 36 | connector | `framePrep_seize -> framePrep_delay` | in -> in |
| 37 | connector | `framePrep_delay -> framePrep_release` | out -> in |
| 38 | parameter | `framePrep_seize` | resourceSets = { { MachiningOperators } } |
| 39 | parameter | `framePrep_delay` | delayTime = triangular(14, 18, 22) |
| 40 | block | `painting_seize` | clone Seize (entry of the Service service) |
| 41 | block | `painting_delay` | clone Delay (work content) |
| 42 | block | `painting_release` | clone Release (exit of the Service service) |
| 43 | connector | `painting_seize -> painting_delay` | in -> in |
| 44 | connector | `painting_delay -> painting_release` | out -> in |
| 45 | parameter | `painting_seize` | resourceSets = { { PaintingBooth, Painter } } |
| 46 | parameter | `painting_delay` | delayTime = uniform(6, 10) |
| 47 | block | `modulePrep_seize` | clone Seize (entry of the Service service) |
| 48 | block | `modulePrep_delay` | clone Delay (work content) |
| 49 | block | `modulePrep_release` | clone Release (exit of the Service service) |
| 50 | connector | `modulePrep_seize -> modulePrep_delay` | in -> in |
| 51 | connector | `modulePrep_delay -> modulePrep_release` | out -> in |
| 52 | parameter | `modulePrep_seize` | resourceSets = { { PreassemblyOperators } } |
| 53 | parameter | `modulePrep_delay` | delayTime = triangular(24, 30, 36) |
| 54 | unsupported | `joinAssembly` | no Combine block in the library and no legal substitute (see catalog\STRUCTURE.md section 13) |
| 55 | block | `finalAssembly_seize` | clone Seize (entry of the Service service) |
| 56 | block | `finalAssembly_delay` | clone Delay (work content) |
| 57 | block | `finalAssembly_release` | clone Release (exit of the Service service) |
| 58 | connector | `finalAssembly_seize -> finalAssembly_delay` | in -> in |
| 59 | connector | `finalAssembly_delay -> finalAssembly_release` | out -> in |
| 60 | parameter | `finalAssembly_seize` | resourceSets = { { Assemblers } } |
| 61 | parameter | `finalAssembly_delay` | delayTime = triangular(56, 68, 80) |
| 62 | block | `electrical_seize` | clone Seize (entry of the Service service) |
| 63 | block | `electrical_delay` | clone Delay (work content) |
| 64 | block | `electrical_release` | clone Release (exit of the Service service) |
| 65 | connector | `electrical_seize -> electrical_delay` | in -> in |
| 66 | connector | `electrical_delay -> electrical_release` | out -> in |
| 67 | parameter | `electrical_seize` | resourceSets = { { Electricians } } |
| 68 | parameter | `electrical_delay` | delayTime = uniform(36, 52) |
| 69 | block | `software_seize` | clone Seize (entry of the Service service) |
| 70 | block | `software_delay` | clone Delay (work content) |
| 71 | block | `software_release` | clone Release (exit of the Service service) |
| 72 | connector | `software_seize -> software_delay` | in -> in |
| 73 | connector | `software_delay -> software_release` | out -> in |
| 74 | parameter | `software_seize` | resourceSets = { { AutomationTechs } } |
| 75 | parameter | `software_delay` | delayTime = triangular(6, 8, 10) |
| 76 | block | `fat_seize` | clone Seize (entry of the Service service) |
| 77 | block | `fat_delay` | clone Delay (work content) |
| 78 | block | `fat_release` | clone Release (exit of the Service service) |
| 79 | connector | `fat_seize -> fat_delay` | in -> in |
| 80 | connector | `fat_delay -> fat_release` | out -> in |
| 81 | parameter | `fat_seize` | resourceSets = { { Testers } } |
| 82 | parameter | `fat_delay` | delayTime = triangular(14, 18, 22) |
| 83 | unsupported | `fatPassed` | no SelectOutput block in the library and no legal substitute (see catalog\STRUCTURE.md section 13) |
| 84 | unsupported | `reworkTypeSplit` | no SelectOutput block in the library and no legal substitute (see catalog\STRUCTURE.md section 13) |
| 85 | block | `reworkWiring_seize` | clone Seize (entry of the Service service) |
| 86 | block | `reworkWiring_delay` | clone Delay (work content) |
| 87 | block | `reworkWiring_release` | clone Release (exit of the Service service) |
| 88 | connector | `reworkWiring_seize -> reworkWiring_delay` | in -> in |
| 89 | connector | `reworkWiring_delay -> reworkWiring_release` | out -> in |
| 90 | parameter | `reworkWiring_seize` | resourceSets = { { Electricians } } |
| 91 | parameter | `reworkWiring_delay` | delayTime = triangular(6, 9, 12) |
| 92 | block | `reworkMechanical_seize` | clone Seize (entry of the Service service) |
| 93 | block | `reworkMechanical_delay` | clone Delay (work content) |
| 94 | block | `reworkMechanical_release` | clone Release (exit of the Service service) |
| 95 | connector | `reworkMechanical_seize -> reworkMechanical_delay` | in -> in |
| 96 | connector | `reworkMechanical_delay -> reworkMechanical_release` | out -> in |
| 97 | parameter | `reworkMechanical_seize` | resourceSets = { { Assemblers } } |
| 98 | parameter | `reworkMechanical_delay` | delayTime = triangular(8, 12, 16) |
| 99 | block | `reworkSoftware_seize` | clone Seize (entry of the Service service) |
| 100 | block | `reworkSoftware_delay` | clone Delay (work content) |
| 101 | block | `reworkSoftware_release` | clone Release (exit of the Service service) |
| 102 | connector | `reworkSoftware_seize -> reworkSoftware_delay` | in -> in |
| 103 | connector | `reworkSoftware_delay -> reworkSoftware_release` | out -> in |
| 104 | parameter | `reworkSoftware_seize` | resourceSets = { { AutomationTechs } } |
| 105 | parameter | `reworkSoftware_delay` | delayTime = uniform(3, 7) |
| 106 | block | `reworkLeaks_seize` | clone Seize (entry of the Service service) |
| 107 | block | `reworkLeaks_delay` | clone Delay (work content) |
| 108 | block | `reworkLeaks_release` | clone Release (exit of the Service service) |
| 109 | connector | `reworkLeaks_seize -> reworkLeaks_delay` | in -> in |
| 110 | connector | `reworkLeaks_delay -> reworkLeaks_release` | out -> in |
| 111 | parameter | `reworkLeaks_seize` | resourceSets = { { PreassemblyOperators } } |
| 112 | parameter | `reworkLeaks_delay` | delayTime = triangular(4, 6, 8) |
| 113 | block | `reworkDocs_seize` | clone Seize (entry of the Service service) |
| 114 | block | `reworkDocs_delay` | clone Delay (work content) |
| 115 | block | `reworkDocs_release` | clone Release (exit of the Service service) |
| 116 | connector | `reworkDocs_seize -> reworkDocs_delay` | in -> in |
| 117 | connector | `reworkDocs_delay -> reworkDocs_release` | out -> in |
| 118 | parameter | `reworkDocs_seize` | resourceSets = { { Testers } } |
| 119 | parameter | `reworkDocs_delay` | delayTime = uniform(3, 5) |
| 120 | block | `shipment_seize` | clone Seize (entry of the Service service) |
| 121 | block | `shipment_delay` | clone Delay (work content) |
| 122 | block | `shipment_release` | clone Release (exit of the Service service) |
| 123 | connector | `shipment_seize -> shipment_delay` | in -> in |
| 124 | connector | `shipment_delay -> shipment_release` | out -> in |
| 125 | parameter | `shipment_seize` | resourceSets = { { LogisticsOperators } } |
| 126 | parameter | `shipment_delay` | delayTime = triangular(8, 12, 16) |
| 127 | unsupported | `packagingOk` | no SelectOutput block in the library and no legal substitute (see catalog\STRUCTURE.md section 13) |
| 128 | block | `shipped` | clone Sink from JOB SHOP\JOB SHOP.alp::sinkPalette |
| 129 | block | `Planner` | clone ResourcePool (capacity 1) |
| 130 | parameter | `Planner` | capacity = 1 |
| 131 | block | `WarehouseOperators` | clone ResourcePool (capacity 2) |
| 132 | parameter | `WarehouseOperators` | capacity = 2 |
| 133 | block | `MachiningOperators` | clone ResourcePool (capacity 6) |
| 134 | parameter | `MachiningOperators` | capacity = 6 |
| 135 | block | `PaintingBooth` | clone ResourcePool (capacity 1) |
| 136 | parameter | `PaintingBooth` | capacity = 1 |
| 137 | block | `Painter` | clone ResourcePool (capacity 1) |
| 138 | parameter | `Painter` | capacity = 1 |
| 139 | block | `PreassemblyOperators` | clone ResourcePool (capacity 5) |
| 140 | parameter | `PreassemblyOperators` | capacity = 5 |
| 141 | block | `Assemblers` | clone ResourcePool (capacity 10) |
| 142 | parameter | `Assemblers` | capacity = 10 |
| 143 | block | `Electricians` | clone ResourcePool (capacity 4) |
| 144 | parameter | `Electricians` | capacity = 4 |
| 145 | block | `AutomationTechs` | clone ResourcePool (capacity 2) |
| 146 | parameter | `AutomationTechs` | capacity = 2 |
| 147 | block | `Testers` | clone ResourcePool (capacity 2) |
| 148 | parameter | `Testers` | capacity = 2 |
| 149 | block | `LogisticsOperators` | clone ResourcePool (capacity 2) |
| 150 | parameter | `LogisticsOperators` | capacity = 2 |
| 151 | block | `MaintenanceTechnician` | clone ResourcePool (capacity 1) |
| 152 | parameter | `MaintenanceTechnician` | capacity = 1 |
| 153 | connector | `orderRelease -> openOrder` | orderRelease.out -> openOrder_seize.in |
| 154 | connector | `openOrder -> verifyOrder` | openOrder_release.out -> verifyOrder_seize.in |
| 155 | connector | `shortage -> checkMaterial` | shortage_release.out -> checkMaterial_seize.in |
| 156 | connector | `framePrep -> painting` | framePrep_release.out -> painting_seize.in |
| 157 | connector | `finalAssembly -> electrical` | finalAssembly_release.out -> electrical_seize.in |
| 158 | connector | `electrical -> software` | electrical_release.out -> software_seize.in |
| 159 | connector | `software -> fat` | software_release.out -> fat_seize.in |
| 160 | connector | `reworkWiring -> fat` | reworkWiring_release.out -> fat_seize.in |
| 161 | connector | `reworkMechanical -> fat` | reworkMechanical_release.out -> fat_seize.in |
| 162 | connector | `reworkSoftware -> fat` | reworkSoftware_release.out -> fat_seize.in |
| 163 | connector | `reworkLeaks -> fat` | reworkLeaks_release.out -> fat_seize.in |
| 164 | connector | `reworkDocs -> fat` | reworkDocs_release.out -> fat_seize.in |
| 165 | experiment | `Simulation` | seed 12345, stop at 8760 hours |

## 4. Unsupported requirements (7)

* `dataComplete`: no SelectOutput block in the library and no legal substitute (see catalog\STRUCTURE.md section 13)
* `kitComplete`: no SelectOutput block in the library and no legal substitute (see catalog\STRUCTURE.md section 13)
* `splitParallel`: no Split block in the library and no legal substitute (see catalog\STRUCTURE.md section 13)
* `joinAssembly`: no Combine block in the library and no legal substitute (see catalog\STRUCTURE.md section 13)
* `fatPassed`: no SelectOutput block in the library and no legal substitute (see catalog\STRUCTURE.md section 13)
* `reworkTypeSplit`: no SelectOutput block in the library and no legal substitute (see catalog\STRUCTURE.md section 13)
* `packagingOk`: no SelectOutput block in the library and no legal substitute (see catalog\STRUCTURE.md section 13)

Nothing was written. To unblock, drop a real .alp that contains these blocks into
`templates\`, then re-run the pipeline:

    powershell -NoProfile -File scripts\Get-AlpInventory.ps1
    powershell -NoProfile -File scripts\Build-Catalog.ps1
    powershell -NoProfile -File scripts\New-ModelFromTemplate.ps1

## 5. Manual steps that the generator never does

* Open the project in AnyLogic and check that it compiles (this tooling cannot compile).
* Draw the presentation geometry; block positions are only approximate.
* Attach the shift `Schedule` to the pools (no Schedule block exists in the library).
* Add failures, statistics and agent statecharts if the specification asks for them.

