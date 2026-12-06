[CmdletBinding()]
param(
  [string]$RepoRoot = "",
  [string]$TaskName = "SkillArbiter-ProcessPolicyGuard",
  [double]$IntervalSeconds = 2.0,
  [double]$HeartbeatSeconds = 60.0,
  [string]$StateRoot = "",
  [switch]$RunNow,
  [switch]$ResolveOnly
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if (-not $RepoRoot) {
  $RepoRoot = Split-Path -Parent $PSScriptRoot
}

function Test-PythonCandidate {
  param([string]$Source)
  if (-not $Source) {
    return $false
  }
  if ($Source -like "*\Microsoft\WindowsApps\*") {
    return $false
  }
  $probeScript = Join-Path ([System.IO.Path]::GetTempPath()) ("skill-arbiter-python-probe-{0}.py" -f ([System.Guid]::NewGuid().ToString("N")))
  try {
    "import sys" | Set-Content -LiteralPath $probeScript -Encoding UTF8
    $process = Start-Process -FilePath $Source -ArgumentList @($probeScript) -Wait -PassThru
    return ($process.ExitCode -eq 0)
  } catch {
    return $false
  } finally {
    Remove-Item -LiteralPath $probeScript -Force -ErrorAction SilentlyContinue
  }
}

function Resolve-PythonPair {
  $candidates = @(
    "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe",
    "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
    "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe",
    "$env:LOCALAPPDATA\Programs\Python\Python310\python.exe",
    "python.exe"
  )
  foreach ($candidate in $candidates) {
    $resolved = Get-Command $candidate -ErrorAction SilentlyContinue
    if ($resolved -and (Test-PythonCandidate -Source $resolved.Source)) {
      $pythonw = Join-Path (Split-Path -Parent $resolved.Source) "pythonw.exe"
      if (-not (Test-Path -LiteralPath $pythonw -PathType Leaf)) {
        continue
      }
      return [pscustomobject]@{
        console = [IO.Path]::GetFullPath($resolved.Source)
        windowless = [IO.Path]::GetFullPath($pythonw)
      }
    }
  }
  throw "Unable to resolve a matching python.exe/pythonw.exe pair for Skill Arbiter process guard."
}

$repo = Resolve-Path -LiteralPath $RepoRoot
$pythonPair = Resolve-PythonPair
$python = [string]$pythonPair.console
$pythonw = [string]$pythonPair.windowless
$script = Join-Path $repo "scripts\process_policy_guard.py"
if (-not (Test-Path -LiteralPath $script -PathType Leaf)) {
  throw "Process policy guard script is missing: $script"
}
if ([string]::IsNullOrWhiteSpace($StateRoot)) {
  if (-not [string]::IsNullOrWhiteSpace([string]$env:SKILL_ARBITER_PROCESS_GUARD_STATE_ROOT)) {
    $StateRoot = [string]$env:SKILL_ARBITER_PROCESS_GUARD_STATE_ROOT
  } else {
    $repoDrive = [IO.Path]::GetPathRoot([string]$repo.Path)
    $StateRoot = Join-Path $repoDrive "AI\Skill-Arbiter\Private\process-policy-guard"
  }
}
$resolvedStateRoot = [IO.Path]::GetFullPath($StateRoot)
$systemDrive = [IO.Path]::GetPathRoot([Environment]::GetFolderPath("Windows"))
if ([string]::Equals([IO.Path]::GetPathRoot($resolvedStateRoot), $systemDrive, [StringComparison]::OrdinalIgnoreCase)) {
  throw "Process policy guard state must remain off the Windows system drive: $resolvedStateRoot"
}
New-Item -ItemType Directory -Force -Path $resolvedStateRoot | Out-Null
$jsonOut = Join-Path $resolvedStateRoot "process-policy-guard-status.json"
$eventLog = Join-Path $resolvedStateRoot "process-policy-guard-events.jsonl"
$mutexName = "Local\SkillArbiter.ProcessPolicyGuard.Singleton"
$stopEventName = "Local\SkillArbiter.ProcessPolicyGuard.Stop"

if ($ResolveOnly) {
  [pscustomobject]@{
    repo_root = $repo.Path
    python = $python
    pythonw = $pythonw
    script = $script
    state_root = $resolvedStateRoot
    json_out = $jsonOut
    event_log = $eventLog
    action_execute = $pythonw
    action_uses_shell = $false
  } | ConvertTo-Json -Depth 4
  return
}

$actionArgs = @(
  "`"$script`"",
  "--interval-seconds", ([string]$IntervalSeconds),
  "--heartbeat-seconds", ([string]$HeartbeatSeconds),
  "--json-out", "`"$jsonOut`"",
  "--log-file", "`"$eventLog`"",
  "--mutex-name", "`"$mutexName`"",
  "--stop-event-name", "`"$stopEventName`""
) -join " "

$action = New-ScheduledTaskAction -Execute $pythonw -Argument $actionArgs -WorkingDirectory $repo
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settingsArgs = @{
  AllowStartIfOnBatteries = $true
  ExecutionTimeLimit = [TimeSpan]::Zero
  MultipleInstances = "IgnoreNew"
}
if ((Get-Command New-ScheduledTaskSettingsSet).Parameters.ContainsKey("DisallowStartIfOnBatteries")) {
  $settingsArgs["DisallowStartIfOnBatteries"] = $false
}
$settings = New-ScheduledTaskSettingsSet @settingsArgs
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Force | Out-Null

if ($RunNow) {
  Start-ScheduledTask -TaskName $TaskName
  Start-Sleep -Seconds 2
}

[pscustomobject]@{
  task_name = $TaskName
  repo_root = $repo.Path
  python = $python
  pythonw = $pythonw
  script = $script
  state_root = $resolvedStateRoot
  json_out = $jsonOut
  event_log = $eventLog
  action_execute = $pythonw
  action_arguments = $actionArgs
  action_uses_shell = $false
  singleton_mutex = $mutexName
  cooperative_stop_event = $stopEventName
  run_now = [bool]$RunNow
} | ConvertTo-Json -Depth 4
