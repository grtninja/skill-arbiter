param(
  [ValidateSet('edit-2511','t2i-2512','both')][string]$Set = 'edit-2511',
  [switch]$DryRun,
  [string]$JsonOut = "%USERPROFILE%\.codex\workstreams\qwen_image_comfy_download.json"
)
$ErrorActionPreference = "Stop"
$models = @{
  'edit-2511' = @(
    @{ subfolder='diffusion_models'; name='qwen_image_edit_2511_bf16.safetensors'; url='https://huggingface.co/Comfy-Org/Qwen-Image-Edit_ComfyUI/resolve/main/split_files/diffusion_models/qwen_image_edit_2511_bf16.safetensors' },
    @{ subfolder='text_encoders'; name='qwen_2.5_vl_7b_fp8_scaled.safetensors'; url='https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI/resolve/main/split_files/text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors' },
    @{ subfolder='vae'; name='qwen_image_vae.safetensors'; url='https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI/resolve/main/split_files/vae/qwen_image_vae.safetensors' }
  )
  't2i-2512' = @(
    @{ subfolder='diffusion_models'; name='qwen_image_2512_fp8_e4m3fn.safetensors'; url='https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI/resolve/main/split_files/diffusion_models/qwen_image_2512_fp8_e4m3fn.safetensors' },
    @{ subfolder='text_encoders'; name='qwen_2.5_vl_7b_fp8_scaled.safetensors'; url='https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI/resolve/main/split_files/text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors' },
    @{ subfolder='vae'; name='qwen_image_vae.safetensors'; url='https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI/resolve/main/split_files/vae/qwen_image_vae.safetensors' },
    @{ subfolder='loras'; name='Qwen-Image-2512-Lightning-4steps-V1.0-fp32.safetensors'; url='https://huggingface.co/lightx2v/Qwen-Image-2512-Lightning/resolve/main/Qwen-Image-2512-Lightning-4steps-V1.0-fp32.safetensors' }
  )
}
function Get-ModelList([string]$which) {
  $raw = if ($which -eq 'both') { @($models['edit-2511'] + $models['t2i-2512']) } else { @($models[$which]) }
  $seen = @{}
  $out = @()
  foreach ($m in $raw) {
    $key = "$($m.subfolder)/$($m.name)"
    if (-not $seen.ContainsKey($key)) { $seen[$key]=$true; $out += $m }
  }
  return $out
}
function Get-RemoteSize([string]$Url) {
  try {
    $req = [System.Net.HttpWebRequest]::Create($Url)
    $req.Method = 'HEAD'
    $req.UserAgent = 'STARFRAME-Qwen-ComfyUI/1.0'
    $resp = $req.GetResponse()
    $len = $resp.ContentLength
    $resp.Close()
    return $len
  } catch { return $null }
}
function Download-FileResume($Url, $Target, $ExpectedSize) {
  $part = "$Target.part"
  $dir = Split-Path -Parent $Target
  if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
  $start = 0L
  if (Test-Path $part) { $start = (Get-Item $part).Length }
  Add-Type -AssemblyName System.Net.Http | Out-Null
  $handler = [System.Net.Http.HttpClientHandler]::new()
  $client = [System.Net.Http.HttpClient]::new($handler)
  $client.Timeout = [TimeSpan]::FromMinutes(30)
  $req = [System.Net.Http.HttpRequestMessage]::new([System.Net.Http.HttpMethod]::Get, $Url)
  $req.Headers.UserAgent.ParseAdd('STARFRAME-Qwen-ComfyUI/1.0')
  if ($start -gt 0) { $req.Headers.Range = [System.Net.Http.Headers.RangeHeaderValue]::new($start, $null) }
  Write-Host "DOWNLOAD_START target=$Target existing_part=$start expected=$ExpectedSize"
  $resp = $client.SendAsync($req, [System.Net.Http.HttpCompletionOption]::ResponseHeadersRead).Result
  if ($start -gt 0 -and [int]$resp.StatusCode -eq 200) { Write-Host 'SERVER_IGNORED_RANGE restarting'; $start = 0L; $mode=[System.IO.FileMode]::Create } else { $mode=[System.IO.FileMode]::Append }
  $resp.EnsureSuccessStatusCode() | Out-Null
  $stream = $resp.Content.ReadAsStreamAsync().Result
  $fs = [System.IO.File]::Open($part, $mode, [System.IO.FileAccess]::Write, [System.IO.FileShare]::Read)
  $buffer = New-Object byte[] (8MB)
  $done = $start
  $last = [DateTime]::UtcNow
  try {
    while (($read = $stream.Read($buffer,0,$buffer.Length)) -gt 0) {
      $fs.Write($buffer,0,$read)
      $done += $read
      if (([DateTime]::UtcNow - $last).TotalSeconds -ge 5) {
        $pct = if ($ExpectedSize -and $ExpectedSize -gt 0) { [Math]::Round(($done / $ExpectedSize) * 100, 2) } else { 0 }
        Write-Host "PROGRESS $done / $ExpectedSize bytes $pct%"
        $last = [DateTime]::UtcNow
      }
    }
  } finally {
    $fs.Close(); $stream.Close(); $client.Dispose()
  }
  Move-Item -Force $part $Target
}
$results = @()
foreach ($m in Get-ModelList $Set) {
  $target = Join-Path 'G:\AI\ComfyUI\models' (Join-Path $m.subfolder $m.name)
  $size = Get-RemoteSize $m.url
  $exists = Test-Path $target
  $existingSize = if ($exists) { (Get-Item $target).Length } else { 0 }
  $row = [ordered]@{ name=$m.name; url=$m.url; target=$target; expected_size=$size; existing=$exists; existing_size=$existingSize; action=$null }
  if ($exists -and $size -and $existingSize -eq $size) { $row.action='skip_complete'; $results += $row; Write-Host "SKIP_COMPLETE $target"; continue }
  if ($DryRun) { $row.action='dry_run'; $results += $row; Write-Host "DRY_RUN $target expected=$size"; continue }
  Download-FileResume $m.url $target $size
  $row.action='downloaded'; $row.final_size=(Get-Item $target).Length
  $results += $row
}
$out = [ordered]@{ ok=$true; set=$Set; dry_run=[bool]$DryRun; completed_at=(Get-Date).ToString('o'); results=$results }
$dir = Split-Path -Parent $JsonOut
if ($dir -and -not (Test-Path $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
$out | ConvertTo-Json -Depth 8 | Set-Content -Path $JsonOut -Encoding UTF8
$out | ConvertTo-Json -Depth 8
