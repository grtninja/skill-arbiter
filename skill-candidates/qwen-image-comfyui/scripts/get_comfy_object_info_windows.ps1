param(
  [string]$BaseUrl = "http://127.0.0.1:8000",
  [string]$JsonOut = "%USERPROFILE%\.codex\workstreams\qwen_image_comfy_object_info.json"
)

$ErrorActionPreference = "Stop"
$target = $BaseUrl.TrimEnd("/") + "/object_info"
$response = Invoke-WebRequest -UseBasicParsing -TimeoutSec 30 -Uri $target
$dir = Split-Path -Parent $JsonOut
if ($dir -and -not (Test-Path -LiteralPath $dir)) {
  New-Item -ItemType Directory -Force -Path $dir | Out-Null
}
$response.Content | Set-Content -LiteralPath $JsonOut -Encoding UTF8
$parsed = $response.Content | ConvertFrom-Json
$summary = [ordered]@{
  ok = $true
  checked_at = (Get-Date).ToString("o")
  authority = "windows_loopback"
  base_url = $BaseUrl
  object_info_path = $JsonOut
  has_qwen_edit_encoder = [bool]($parsed.PSObject.Properties.Name -contains "TextEncodeQwenImageEditPlus")
  has_flux_kontext_scale = [bool]($parsed.PSObject.Properties.Name -contains "FluxKontextImageScale")
  has_multi_reference_method = [bool]($parsed.PSObject.Properties.Name -contains "FluxKontextMultiReferenceLatentMethod")
  has_unet_loader = [bool]($parsed.PSObject.Properties.Name -contains "UNETLoader")
  has_clip_loader = [bool]($parsed.PSObject.Properties.Name -contains "CLIPLoader")
  has_vae_loader = [bool]($parsed.PSObject.Properties.Name -contains "VAELoader")
  node_count = $parsed.PSObject.Properties.Name.Count
}
$summary | ConvertTo-Json -Depth 6
