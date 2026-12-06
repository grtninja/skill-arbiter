param(
    [string]$InstallerPath = "C:\Users\$env:USERNAME\Downloads\MemryXInstaller.exe",
    [string]$ExtractDir = "C:\MemryX_official_extract",
    [switch]$ApplyFix,
    [switch]$SkipExtract,
    [switch]$VerboseOutput,
    [string]$ResultFile = ""
)

$ErrorActionPreference = "Stop"

function Write-Log {
    param([string]$Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss.fff"
    Write-Host "[$timestamp] $Message"
}

function Test-IsAdmin {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Get-FileHashSafe {
    param([string]$Path)
    if (-not (Test-Path $Path)) {
        return $null
    }
    return (Get-FileHash -Path $Path -Algorithm SHA256).Hash
}

function Get-FileMetaSafe {
    param([string]$Path)
    if (-not (Test-Path $Path)) {
        return [ordered]@{
            path = $Path
            exists = $false
            hash_sha256 = $null
            size = $null
            last_write_time = $null
            file_version = $null
            product_version = $null
        }
    }

    $item = Get-Item -LiteralPath $Path
    return [ordered]@{
        path = $Path
        exists = $true
        hash_sha256 = (Get-FileHash -Path $Path -Algorithm SHA256).Hash
        size = $item.Length
        last_write_time = $item.LastWriteTime.ToString("o")
        file_version = $item.VersionInfo.FileVersion
        product_version = $item.VersionInfo.ProductVersion
    }
}

if (-not (Test-IsAdmin)) {
    $relayResult = if ([string]::IsNullOrWhiteSpace($ResultFile)) {
        Join-Path $env:TEMP ("official_hw_check_result_{0}.json" -f $PID)
    }
    else {
        $ResultFile
    }

    $forwardedArgs = @()
    foreach ($entry in $PSBoundParameters.GetEnumerator()) {
        $name = [string]$entry.Key
        if ($name -eq "ResultFile") {
            continue
        }

        $value = $entry.Value
        if ($value -is [System.Management.Automation.SwitchParameter]) {
            if ($value.IsPresent) {
                $forwardedArgs += "-$name"
            }
            continue
        }

        $forwardedArgs += "-$name"
        $forwardedArgs += "`"$value`""
    }

    $argList = @(
        "-NoProfile",
        "-ExecutionPolicy", "Bypass",
        "-File", "`"$PSCommandPath`"",
        "-ResultFile", "`"$relayResult`""
    ) + $forwardedArgs

    $child = Start-Process -FilePath "powershell.exe" `
        -ArgumentList $argList `
        -Verb RunAs `
        -WindowStyle Hidden `
        -PassThru `
        -Wait
    if (Test-Path $relayResult) {
        Get-Content -LiteralPath $relayResult
    }
    exit $child.ExitCode
}

$serviceName = "MxaManagerSvc"
$eventLogService = "EventLog"
$acclBenchPath = "C:\Program Files\MemryX\acclBench\acclBench.exe"
$programFilesUdriver = "C:\Program Files\MemryX\lib\udriver.dll"
$system32Udriver = "C:\Windows\System32\udriver.dll"
$officialUdriver = Join-Path $ExtractDir "lib\udriver.dll"
$extractLog = Join-Path $env:TEMP "MemryXInstaller_skill_extract.log"

$result = [ordered]@{
    timestamp = (Get-Date).ToString("o")
    installer_path = $InstallerPath
    extract_dir = $ExtractDir
    apply_fix = [bool]$ApplyFix
    skip_extract = [bool]$SkipExtract
    steps = @()
    files = [ordered]@{}
    service = [ordered]@{}
    probe = [ordered]@{}
    acclbench = [ordered]@{}
    pass = $false
}

if (-not $SkipExtract) {
    if (-not (Test-Path $InstallerPath)) {
        throw "Installer not found: $InstallerPath"
    }

    Write-Log "Extracting official installer payload to $ExtractDir"
    if (Test-Path $ExtractDir) {
        Remove-Item -LiteralPath $ExtractDir -Recurse -Force -ErrorAction SilentlyContinue
    }

    $args = @(
        "/VERYSILENT",
        "/SUPPRESSMSGBOXES",
        "/NORESTART",
        "/DIR=$ExtractDir",
        "/LOG=$extractLog"
    )
    $proc = Start-Process -FilePath $InstallerPath -ArgumentList $args -Wait -PassThru
    $result.steps += [ordered]@{ step = "extract_official_payload"; exit_code = $proc.ExitCode; log = $extractLog }

    if ($proc.ExitCode -ne 0) {
        throw "Installer extraction failed with exit code $($proc.ExitCode)"
    }
}

$result.files.official = Get-FileMetaSafe -Path $officialUdriver
$result.files.program_files = Get-FileMetaSafe -Path $programFilesUdriver
$result.files.system32 = Get-FileMetaSafe -Path $system32Udriver

if ($ApplyFix) {
    if (-not (Test-Path $officialUdriver)) {
        throw "Official udriver.dll not found at: $officialUdriver"
    }

    Write-Log "Stopping $serviceName before DLL replacement"
    sc.exe stop $serviceName | Out-Null
    Start-Sleep -Seconds 2

    $stamp = Get-Date -Format "yyyyMMdd_HHmmss"
    if (Test-Path $programFilesUdriver) {
        $pfBak = "${programFilesUdriver}.bak_$stamp"
        Copy-Item -LiteralPath $programFilesUdriver -Destination $pfBak -Force
        $result.steps += [ordered]@{ step = "backup_program_files_udriver"; path = $pfBak }
    }
    if (Test-Path $system32Udriver) {
        $sysBak = "${system32Udriver}.bak_$stamp"
        Copy-Item -LiteralPath $system32Udriver -Destination $sysBak -Force
        $result.steps += [ordered]@{ step = "backup_system32_udriver"; path = $sysBak }
    }

    Copy-Item -LiteralPath $officialUdriver -Destination $programFilesUdriver -Force
    Copy-Item -LiteralPath $officialUdriver -Destination $system32Udriver -Force
    $result.steps += [ordered]@{ step = "replace_udriver_dll"; source = $officialUdriver }

    $result.files.program_files = Get-FileMetaSafe -Path $programFilesUdriver
    $result.files.system32 = Get-FileMetaSafe -Path $system32Udriver
}

Write-Log "Ensuring $eventLogService is running"
sc.exe start $eventLogService | Out-Null
Start-Sleep -Seconds 1

Write-Log "Starting $serviceName"
sc.exe start $serviceName | Out-Null
Start-Sleep -Seconds 3

$svc = Get-Service -Name $serviceName -ErrorAction SilentlyContinue
$result.service = [ordered]@{
    name = $serviceName
    status = if ($svc) { [string]$svc.Status } else { "NotFound" }
}

Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class MemxProbeSkill {
  [DllImport("udriver.dll", CallingConvention=CallingConvention.Cdecl)]
  public static extern int memx_get_feature(byte group_id, byte chip_id, int opcode, IntPtr buffer);
}
"@

$buf = [System.Runtime.InteropServices.Marshal]::AllocHGlobal(256)
try {
    $status = [MemxProbeSkill]::memx_get_feature([byte]0, [byte]0, 18, $buf)
    $result.probe = [ordered]@{
        opcode_get_hw_info = 18
        group_id = 0
        chip_id = 0
        status = [int]$status
    }
}
finally {
    [System.Runtime.InteropServices.Marshal]::FreeHGlobal($buf)
}

if (-not (Test-Path $acclBenchPath)) {
    throw "acclBench not found: $acclBenchPath"
}

Write-Log "Running official check: acclBench --hello"
$acclOutput = & $acclBenchPath --hello 2>&1 | ForEach-Object { $_.ToString() }
$acclText = ($acclOutput -join "`n")

$deviceLine = $acclOutput | Where-Object { $_ -match "^\s*\d+\s*\|\s*\d+\s*\|" } | Select-Object -First 1
$chipCount = 0
if ($deviceLine -and $deviceLine -match "^\s*\d+\s*\|\s*(\d+)\s*\|") {
    $chipCount = [int]$matches[1]
}

$result.acclbench = [ordered]@{
    command = "$acclBenchPath --hello"
    chip_count = $chipCount
    output = $acclOutput
}

$serviceOk = ($result.service.status -eq "Running")
$probeOk = ($result.probe.status -eq 0)
$benchOk = ($chipCount -gt 0)
$result.pass = ($serviceOk -and $probeOk -and $benchOk)

if ($VerboseOutput) {
    Write-Log "acclBench output:"
    $acclOutput | ForEach-Object { Write-Host $_ }
}

$json = $result | ConvertTo-Json -Depth 8
if (-not [string]::IsNullOrWhiteSpace($ResultFile)) {
    Set-Content -LiteralPath $ResultFile -Value $json -Encoding UTF8
}

Write-Output $json

if (-not $result.pass) {
    exit 2
}
