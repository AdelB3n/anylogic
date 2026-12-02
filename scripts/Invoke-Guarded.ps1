#Requires -Version 5.1
<#
.SYNOPSIS
    Runs exactly one heavy command, serialised and at low CPU priority, so the laptop stays usable.

.DESCRIPTION
    .clinerules 8 caps this host (i7-1265U, 12 logical CPUs) at one heavy process at a time. This
    wrapper enforces that mechanically instead of relying on discipline:

        serialisation   a named mutex refuses to start a second guarded command anywhere on the
                        machine; the second caller fails instead of stacking processes
        priority        the child runs at BelowNormal so the desktop and the IDE keep their slices
        CPU watch       total CPU is sampled while the child runs; MaxHighSamples consecutive
                        samples above CpuCeilingPercent kill the child and fail the run
        wall clock      MaxSeconds caps the run; on expiry the child is killed and the run fails

    Output markers are printed so the result is readable even when terminal capture is broken:

        GUARDED-START <path>
        GUARDED-CPU-PEAK <percent>
        GUARDED-EXIT <code>

    The wrapper never edits files and never touches templates\ or generated\; it only runs the
    command it is given (.clinerules 2).

.PARAMETER FilePath
    Executable to run, for example python.exe or powershell.exe.

.PARAMETER Arguments
    Argument array passed through, each element quoted only when it contains a space or a quote.

.PARAMETER ArgumentLine
    Pre-quoted argument string. Wins over Arguments when set; use it when the caller already knows
    the exact quoting the child expects.

.PARAMETER WorkingDirectory
    Directory for the child process. Defaults to the repository root.

.PARAMETER CpuCeilingPercent
    Machine-wide CPU percentage treated as "too hot". Default 85.

.PARAMETER MaxHighSamples
    Consecutive hot samples tolerated before the child is killed. Default 5 (about 15 s).

.PARAMETER MaxSeconds
    Wall-clock cap for the child. Default 600.

.PARAMETER PollSeconds
    Sampling period. Default 3.

.PARAMETER WaitSeconds
    Time to wait for the machine-wide lock before failing. Default 0 (fail fast).

.PARAMETER AllowNonZero
    Return the child exit code instead of throwing when it is not zero.

.EXAMPLE
    .\scripts\Invoke-Guarded.ps1 -FilePath python -Arguments '-m','app','build','production_line'

.EXAMPLE
    .\scripts\Invoke-Guarded.ps1 -FilePath powershell -Arguments '-File','scripts\Get-SpecGraph.ps1'
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$FilePath,
    [string[]]$Arguments = @(),
    [string]$ArgumentLine,
    [string]$WorkingDirectory,
    [double]$CpuCeilingPercent = 85,
    [int]$MaxHighSamples = 5,
    [int]$MaxSeconds = 600,
    [int]$PollSeconds = 3,
    [int]$WaitSeconds = 0,
    [switch]$AllowNonZero
)

$ErrorActionPreference = 'Stop'

$scriptDir = $PSCommandPath
if ([string]::IsNullOrEmpty($scriptDir)) { $scriptDir = $PSScriptRoot }
if ([string]::IsNullOrEmpty($scriptDir)) { $scriptDir = (Get-Location).Path }
$repoRoot = Split-Path -Parent (Split-Path -Parent $scriptDir)

if ([string]::IsNullOrEmpty($WorkingDirectory)) { $WorkingDirectory = $repoRoot }
$WorkingDirectory = [System.IO.Path]::GetFullPath($WorkingDirectory)
if (-not (Test-Path -LiteralPath $WorkingDirectory)) {
    throw "working directory not found: $WorkingDirectory"
}

function Get-TotalCpuPercent {
    # -1 means "not measurable"; the loop treats that as a skipped sample, never as hot.
    # Get-Counter first: it differences two raw samples over the interval, so it reports the real
    # load. Win32_PerfFormattedData returned 0 while a child was spinning at full tilt, which
    # would have let an overloaded machine pass unnoticed.
    try {
        $s = Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 1 -MaxSamples 1 -ErrorAction Stop
        return [double](($s.CounterSamples | Select-Object -First 1).CookedValue)
    } catch { }
    try {
        $d = Get-CimInstance -ClassName Win32_PerfFormattedData_PerfOS_Processor -Filter "Name='_Total'" -ErrorAction Stop
        return [double]$d.PercentProcessorTime
    } catch {
        return -1
    }
}

$mutexName = 'Global\AnyLogicAI.guarded.command'
$mutex = $null
$acquired = $false
try {
    $mutex = New-Object System.Threading.Mutex($false, $mutexName)
    try {
        if ($WaitSeconds -gt 0) { $acquired = $mutex.WaitOne($WaitSeconds * 1000) } else { $acquired = $mutex.WaitOne(0) }
    } catch [System.Threading.AbandonedMutexException] {
        $acquired = $true
    }
} catch {
    # Global namespace unavailable (restricted session): warn, continue, stay serialised by rule.
    Write-Warning "guarded mutex unavailable, continuing without machine-wide lock: $($_.Exception.Message)"
    $mutex = $null
    $acquired = $true
}

if (-not $acquired) {
    throw "another guarded command is already running; refusing to start a second one (.clinerules 8)"
}

$child = $null
$peakCpu = 0.0
$hotSamples = 0
$exitCode = $null
$sw = [System.Diagnostics.Stopwatch]::StartNew()

function ConvertTo-ArgumentLine {
    param([string[]]$Items)
    $parts = @()
    foreach ($item in $Items) {
        if ($null -eq $item) { continue }
        if ($item -match '[\s"]') { $parts += ('"{0}"' -f ($item -replace '"', '\"')) } else { $parts += $item }
    }
    return ($parts -join ' ')
}

$effectiveArgs = $ArgumentLine
if ([string]::IsNullOrEmpty($effectiveArgs)) { $effectiveArgs = ConvertTo-ArgumentLine $Arguments }

try {
    # ProcessStartInfo instead of Start-Process: Start-Process -PassThru loses the handle on exit,
    # which made ExitCode null, and it re-joins the argument array without honouring boundaries.
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $FilePath
    $psi.Arguments = $effectiveArgs
    $psi.WorkingDirectory = $WorkingDirectory
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $false

    Write-Host ("GUARDED-START {0} {1}" -f $FilePath, $effectiveArgs)
    $child = [System.Diagnostics.Process]::Start($psi)
    try { $child.PriorityClass = [System.Diagnostics.ProcessPriorityClass]::BelowNormal } catch { Write-Warning "could not lower priority: $($_.Exception.Message)" }

    while (-not $child.HasExited) {
        Start-Sleep -Milliseconds ($PollSeconds * 1000)
        if ($child.HasExited) { break }

        $cpu = Get-TotalCpuPercent
        if ($cpu -ge 0) {
            if ($cpu -gt $peakCpu) { $peakCpu = $cpu }
            if ($cpu -ge $CpuCeilingPercent) {
                $hotSamples++
                Write-Warning ("CPU {0:N0}% above ceiling {1:N0}% (sample {2}/{3})" -f $cpu, $CpuCeilingPercent, $hotSamples, $MaxHighSamples)
                if ($hotSamples -ge $MaxHighSamples) {
                    try { $child.Kill(); $child.WaitForExit(5000) | Out-Null } catch { }
                    throw ("CPU stayed above {0:N0}% for {1} samples; child {2} killed" -f $CpuCeilingPercent, $MaxHighSamples, $child.Id)
                }
            } else {
                $hotSamples = 0
            }
        }

        if ($sw.Elapsed.TotalSeconds -ge $MaxSeconds) {
            try { $child.Kill(); $child.WaitForExit(5000) | Out-Null } catch { }
            throw ("wall clock {0} s exceeded; child {1} killed" -f $MaxSeconds, $child.Id)
        }
    }

    $child.WaitForExit()
    $exitCode = $child.ExitCode
} finally {
    $sw.Stop()
    Write-Host ("GUARDED-CPU-PEAK {0:N0}" -f $peakCpu)
    if ($null -ne $exitCode) { Write-Host ("GUARDED-EXIT {0}" -f $exitCode) } else { Write-Host 'GUARDED-EXIT unknown' }
    if ($acquired -and $null -ne $mutex) { try { $mutex.ReleaseMutex() } catch { } }
    if ($null -ne $mutex) { $mutex.Dispose() }
}

if ($null -eq $exitCode) { throw 'guarded command exit code could not be determined' }
if ($exitCode -ne 0 -and -not $AllowNonZero) {
    throw "guarded command failed with exit code $exitCode"
}

exit $exitCode
