param(
  [string]$JsonOut = "%USERPROFILE%\.codex\workstreams\qwen_image_comfy_windows_probe.json"
)
$ErrorActionPreference = "Continue"
$urls = @("http://127.0.0.1:8000", "http://127.0.0.1:8188")
$required = @(
  @{ set="edit-2511"; subfolder="diffusion_models"; name="qwen_image_edit_2511_bf16.safetensors" },
  @{ set="shared"; subfolder="text_encoders"; name="qwen_2.5_vl_7b_fp8_scaled.safetensors" },
  @{ set="shared"; subfolder="vae"; name="qwen_image_vae.safetensors" },
  @{ set="t2i-2512"; subfolder="diffusion_models"; name="qwen_image_2512_fp8_e4m3fn.safetensors" },
  @{ set="t2i-2512"; subfolder="loras"; name="Qwen-Image-2512-Lightning-4steps-V1.0-fp32.safetensors" }
)
$listeners = @()
try {
  $listeners = Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
    Where-Object { $_.LocalPort -in 8000,8188,8189,8190,8020,3001,9040 } |
    ForEach-Object { [ordered]@{ local_address=$_.LocalAddress; local_port=$_.LocalPort; owning_process=$_.OwningProcess } }
} catch {}
$processes = @()
try {
  $processes = Get-CimInstance Win32_Process |
    Where-Object { ($_.CommandLine -match 'ComfyUI|comfyorg|Amuse|amuse') -or ($_.Name -match 'Comfy|Amuse') } |
    ForEach-Object { [ordered]@{ process_id=$_.ProcessId; parent_process_id=$_.ParentProcessId; name=$_.Name; command_line=$_.CommandLine } }
} catch {}
$probes = @()
foreach ($u in $urls) {
  $target = $u.TrimEnd('/') + '/system_stats'
  try {
    $r = Invoke-WebRequest -UseBasicParsing -TimeoutSec 8 -Uri $target
    $probes += [ordered]@{ url=$target; ok=$true; status_code=$r.StatusCode; sample=$r.Content.Substring(0,[Math]::Min(1200,$r.Content.Length)) }
  } catch {
    $probes += [ordered]@{ url=$target; ok=$false; error=$_.Exception.Message }
  }
}
$modelRows = @()
foreach ($m in $required) {
  $p = Join-Path 'G:\AI\ComfyUI\models' (Join-Path $m.subfolder $m.name)
  if (Test-Path $p) { $i=Get-Item $p; $present=$true; $size=$i.Length } else { $present=$false; $size=$null }
  $modelRows += [ordered]@{ set=$m.set; subfolder=$m.subfolder; name=$m.name; path_windows=$p; present=$present; size_bytes=$size }
}
$httpReady = (@($probes | Where-Object { $_.ok }).Count -gt 0)
$editReady = $httpReady -and (@($modelRows | Where-Object { ($_.set -in @('edit-2511','shared')) -and (-not $_.present) }).Count -eq 0)
$t2iReady = $httpReady -and (@($modelRows | Where-Object { ($_.set -in @('t2i-2512','shared')) -and (-not $_.present) }).Count -eq 0)
$out = [ordered]@{
  ok = $true
  checked_at = (Get-Date).ToString('o')
  authority = 'windows_loopback_and_windows_paths'
  rule = 'Do not use WSL 127.0.0.1 as evidence for Windows apps.'
  comfy_listeners = $listeners
  comfy_processes = $processes
  comfy_probes = $probes
  required_models = $modelRows
  missing_models = @($modelRows | Where-Object { -not $_.present })
  ready_for_edit_2511_generation = $editReady
  ready_for_t2i_2512_generation = $t2iReady
  ready_for_generation = $editReady -or $t2iReady
}
$dir = Split-Path -Parent $JsonOut
if ($dir -and -not (Test-Path $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
$out | ConvertTo-Json -Depth 8 | Set-Content -Path $JsonOut -Encoding UTF8
$out | ConvertTo-Json -Depth 8
