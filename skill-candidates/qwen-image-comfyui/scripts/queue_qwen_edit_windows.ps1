param(
  [string]$PacketPath = "D:\Eddie\Pictures\Penny\AI Penny\CODEX WORKSPACE\_image_app_drafts\20260502_085601_image_app_drafts_new_candidate\qwen_comfy_generation_packet.json",
  [string]$InputsPath = "D:\Eddie\Pictures\Penny\AI Penny\CODEX WORKSPACE\_image_app_drafts\20260502_085601_image_app_drafts_new_candidate\qwen_comfy_inputs.json",
  [string]$BaseUrl = "http://127.0.0.1:8000",
  [int]$WaitSeconds = 7200,
  [switch]$SubmitOnly
)

$ErrorActionPreference = "Stop"

function Read-JsonFile([string]$Path) {
  if (-not (Test-Path -LiteralPath $Path)) {
    throw "Missing JSON file: $Path"
  }
  return Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json
}

function Require-File([string]$Path) {
  if (-not (Test-Path -LiteralPath $Path)) {
    throw "Required file missing: $Path"
  }
}

$packet = Read-JsonFile $PacketPath
$inputs = Read-JsonFile $InputsPath
$requestFolder = [string]$packet.request_folder
if (-not $requestFolder) { throw "Packet missing request_folder: $PacketPath" }

$requiredModels = @(
  "G:\AI\ComfyUI\models\diffusion_models\qwen_image_edit_2511_bf16.safetensors",
  "G:\AI\ComfyUI\models\text_encoders\qwen_2.5_vl_7b_fp8_scaled.safetensors",
  "G:\AI\ComfyUI\models\vae\qwen_image_vae.safetensors"
)
foreach ($m in $requiredModels) { Require-File $m }

Require-File ([string]$inputs.image1_base.path)
Require-File ([string]$inputs.image2_face_sheet.path)
Require-File ([string]$inputs.image3_style_sheet.path)

$promptText = if ($packet.prompt) { [string]$packet.prompt } else { Get-Content -LiteralPath ([string]$packet.prompt_path) -Raw -Encoding UTF8 }
$seed = [int64]([DateTimeOffset]::UtcNow.ToUnixTimeSeconds())
$prefixStamp = Get-Date -Format "yyyyMMdd_HHmmss"
$savePrefix = "starframe_qwen_penny_$prefixStamp"

$prompt = [ordered]@{
  "1" = [ordered]@{ class_type="LoadImage"; inputs=[ordered]@{ image=[string]$inputs.image1_base.comfy_name } }
  "2" = [ordered]@{ class_type="LoadImage"; inputs=[ordered]@{ image=[string]$inputs.image2_face_sheet.comfy_name } }
  "3" = [ordered]@{ class_type="LoadImage"; inputs=[ordered]@{ image=[string]$inputs.image3_style_sheet.comfy_name } }
  "4" = [ordered]@{ class_type="CLIPLoader"; inputs=[ordered]@{ clip_name="qwen_2.5_vl_7b_fp8_scaled.safetensors"; type="qwen_image"; device="default" } }
  "5" = [ordered]@{ class_type="VAELoader"; inputs=[ordered]@{ vae_name="qwen_image_vae.safetensors" } }
  "6" = [ordered]@{ class_type="UNETLoader"; inputs=[ordered]@{ unet_name="qwen_image_edit_2511_bf16.safetensors"; weight_dtype="default" } }
  "7" = [ordered]@{ class_type="ModelSamplingAuraFlow"; inputs=[ordered]@{ model=@("6",0); shift=3.1 } }
  "8" = [ordered]@{ class_type="CFGNorm"; inputs=[ordered]@{ model=@("7",0); strength=1.0 } }
  "9" = [ordered]@{ class_type="FluxKontextImageScale"; inputs=[ordered]@{ image=@("1",0) } }
  "10" = [ordered]@{ class_type="TextEncodeQwenImageEditPlus"; inputs=[ordered]@{ clip=@("4",0); vae=@("5",0); image1=@("9",0); image2=@("2",0); image3=@("3",0); prompt=$promptText } }
  "11" = [ordered]@{ class_type="TextEncodeQwenImageEditPlus"; inputs=[ordered]@{ clip=@("4",0); vae=@("5",0); image1=@("9",0); image2=@("2",0); image3=@("3",0); prompt="" } }
  "12" = [ordered]@{ class_type="FluxKontextMultiReferenceLatentMethod"; inputs=[ordered]@{ conditioning=@("10",0); reference_latents_method="index_timestep_zero" } }
  "13" = [ordered]@{ class_type="FluxKontextMultiReferenceLatentMethod"; inputs=[ordered]@{ conditioning=@("11",0); reference_latents_method="index_timestep_zero" } }
  "14" = [ordered]@{ class_type="VAEEncode"; inputs=[ordered]@{ pixels=@("9",0); vae=@("5",0) } }
  "15" = [ordered]@{ class_type="KSampler"; inputs=[ordered]@{ model=@("8",0); seed=$seed; steps=40; cfg=4.0; sampler_name="euler"; scheduler="simple"; positive=@("12",0); negative=@("13",0); latent_image=@("14",0); denoise=1.0 } }
  "16" = [ordered]@{ class_type="VAEDecode"; inputs=[ordered]@{ samples=@("15",0); vae=@("5",0) } }
  "17" = [ordered]@{ class_type="SaveImage"; inputs=[ordered]@{ images=@("16",0); filename_prefix=$savePrefix } }
}

$clientId = [guid]::NewGuid().ToString()
$bodyObj = [ordered]@{ prompt=$prompt; client_id=$clientId }
$body = $bodyObj | ConvertTo-Json -Depth 30
$submitUrl = $BaseUrl.TrimEnd("/") + "/prompt"
$submit = Invoke-RestMethod -Method Post -ContentType "application/json" -Body $body -Uri $submitUrl -TimeoutSec 60
$promptId = [string]$submit.prompt_id
if (-not $promptId) {
  throw "ComfyUI did not return prompt_id. Response: $($submit | ConvertTo-Json -Depth 8)"
}

$run = [ordered]@{
  ok = $true
  submitted_at = (Get-Date).ToString("o")
  authority = "windows_loopback_comfy_api"
  base_url = $BaseUrl
  prompt_id = $promptId
  client_id = $clientId
  seed = $seed
  save_prefix = $savePrefix
  packet_path = $PacketPath
  inputs_path = $InputsPath
  request_folder = $requestFolder
  workflow = $prompt
  status = "submitted"
}
$runPath = Join-Path $requestFolder "qwen_comfy_run.json"
$run | ConvertTo-Json -Depth 30 | Set-Content -LiteralPath $runPath -Encoding UTF8
Write-Host "SUBMITTED prompt_id=$promptId seed=$seed prefix=$savePrefix"

if ($SubmitOnly) {
  $run | ConvertTo-Json -Depth 12
  exit 0
}

$historyUrl = $BaseUrl.TrimEnd("/") + "/history/$promptId"
$deadline = (Get-Date).AddSeconds($WaitSeconds)
$entry = $null
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Seconds 10
  try {
    $history = Invoke-RestMethod -Method Get -Uri $historyUrl -TimeoutSec 30
    $prop = $history.PSObject.Properties[$promptId]
    if ($prop -and $prop.Value) {
      $entry = $prop.Value
      break
    }
  } catch {
    Write-Host "POLL_WAIT $($_.Exception.Message)"
  }
  Write-Host "POLL_WAIT prompt_id=$promptId"
}
if (-not $entry) {
  $run.status = "timeout_waiting_for_history"
  $run | ConvertTo-Json -Depth 30 | Set-Content -LiteralPath $runPath -Encoding UTF8
  throw "Timed out waiting for ComfyUI history for prompt_id=$promptId"
}

$outputRoot = Join-Path $env:USERPROFILE "Documents\ComfyUI\output"
$copied = @()
foreach ($nodeProp in $entry.outputs.PSObject.Properties) {
  $nodeOut = $nodeProp.Value
  foreach ($img in @($nodeOut.images)) {
    $subfolder = [string]$img.subfolder
    $filename = [string]$img.filename
    $type = [string]$img.type
    if (-not $filename) { continue }
    $sourceDir = if ($subfolder) { Join-Path $outputRoot $subfolder } else { $outputRoot }
    $source = Join-Path $sourceDir $filename
    if (-not (Test-Path -LiteralPath $source)) { continue }
    $destName = "qwen_comfy_$prefixStamp`_$filename"
    $dest = Join-Path $requestFolder $destName
    Copy-Item -LiteralPath $source -Destination $dest -Force
    $copied += [ordered]@{ source=$source; dest=$dest; filename=$filename; type=$type; node=$nodeProp.Name }
  }
}

$run.completed_at = (Get-Date).ToString("o")
$run.status = if ($copied.Count -gt 0) { "outputs_copied_to_request_folder" } else { "history_found_no_copied_outputs" }
$run.history = $entry
$run.copied_outputs = $copied
$run | ConvertTo-Json -Depth 30 | Set-Content -LiteralPath $runPath -Encoding UTF8
$run | ConvertTo-Json -Depth 12
