param(
  [string]$ComfyBase = (Join-Path $env:USERPROFILE "Documents\ComfyUI"),
  [string]$ModelRoot = "G:\AI\ComfyUI\models",
  [string]$ExtraConfig = (Join-Path $env:USERPROFILE "AppData\Roaming\ComfyUI\extra_models_config.yaml"),
  [string]$JsonOut = (Join-Path $env:USERPROFILE ".codex\workstreams\qwen_image_comfy_model_path_repair.json")
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $ModelRoot)) {
  throw "Model root missing: $ModelRoot"
}
if (-not (Test-Path -LiteralPath $ComfyBase)) {
  throw "Comfy base missing: $ComfyBase"
}

$backup = $null
if (Test-Path -LiteralPath $ExtraConfig) {
  $backup = "$ExtraConfig.bak_$(Get-Date -Format yyyyMMdd_HHmmss)"
  Copy-Item -LiteralPath $ExtraConfig -Destination $backup -Force
}

$configBlock = @"

starframe_g_ai:
  base_path: G:\AI\ComfyUI
  diffusion_models: |
    models/diffusion_models/
    models/unet/
  text_encoders: |
    models/text_encoders/
    models/clip/
  vae: models/vae/
  loras: models/loras/
  checkpoints: models/checkpoints/
  upscale_models: models/upscale_models/
"@

$configText = if (Test-Path -LiteralPath $ExtraConfig) { Get-Content -LiteralPath $ExtraConfig -Raw -Encoding UTF8 } else { "" }
if ($configText -notmatch "(?m)^starframe_g_ai:") {
  $configText = $configText.TrimEnd() + "`r`n" + $configBlock.TrimStart() + "`r`n"
  $dir = Split-Path -Parent $ExtraConfig
  if ($dir -and -not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
  $configText | Set-Content -LiteralPath $ExtraConfig -Encoding UTF8
  $config_changed = $true
} else {
  $config_changed = $false
}

$junctions = @()
$modelDir = Join-Path $ComfyBase "models"
if (-not (Test-Path -LiteralPath $modelDir)) {
  New-Item -ItemType Directory -Force -Path $modelDir | Out-Null
}
foreach ($name in @("diffusion_models","text_encoders","vae","loras")) {
  $link = Join-Path $modelDir $name
  $target = Join-Path $ModelRoot $name
  if (-not (Test-Path -LiteralPath $target)) {
    New-Item -ItemType Directory -Force -Path $target | Out-Null
  }
  $action = "unchanged"
  if (Test-Path -LiteralPath $link) {
    $item = Get-Item -LiteralPath $link -Force
    if ($item.LinkType -eq "Junction" -and $item.Target -eq $target) {
      $action = "junction_already_correct"
    } else {
      $action = "existing_path_left_unchanged"
    }
  } else {
    New-Item -ItemType Junction -Path $link -Target $target | Out-Null
    $action = "junction_created"
  }
  $resolved = if (Test-Path -LiteralPath $link) { (Get-Item -LiteralPath $link -Force) } else { $null }
  $junctions += [ordered]@{
    name = $name
    link = $link
    target = $target
    action = $action
    exists = [bool](Test-Path -LiteralPath $link)
    link_type = if ($resolved) { $resolved.LinkType } else { $null }
    resolved_target = if ($resolved) { $resolved.Target } else { $null }
  }
}

$out = [ordered]@{
  ok = $true
  completed_at = (Get-Date).ToString("o")
  authority = "windows_comfy_model_path_repair"
  comfy_base = $ComfyBase
  model_root = $ModelRoot
  extra_config = $ExtraConfig
  backup = $backup
  config_changed = $config_changed
  junctions = $junctions
}

$outDir = Split-Path -Parent $JsonOut
if ($outDir -and -not (Test-Path -LiteralPath $outDir)) { New-Item -ItemType Directory -Force -Path $outDir | Out-Null }
$out | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $JsonOut -Encoding UTF8
$out | ConvertTo-Json -Depth 8
