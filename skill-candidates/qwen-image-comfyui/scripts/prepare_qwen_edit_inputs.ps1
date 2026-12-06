param(
  [string]$PacketPath = "D:\Eddie\Pictures\Penny\AI Penny\CODEX WORKSPACE\_image_app_drafts\20260502_085601_image_app_drafts_new_candidate\qwen_comfy_generation_packet.json",
  [string]$ComfyInputRoot = (Join-Path $env:USERPROFILE "Documents\ComfyUI\input")
)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing

function Read-JsonFile([string]$Path) {
  if (-not (Test-Path -LiteralPath $Path)) {
    throw "Missing JSON file: $Path"
  }
  return Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json
}

function Get-ExistingFullBasePath([string]$Path) {
  if ($Path -match "_CLOSEUP(\.[^.]+)$") {
    $candidate = $Path -replace "_CLOSEUP(\.[^.]+)$", '$1'
    if (Test-Path -LiteralPath $candidate) {
      return $candidate
    }
  }
  return $Path
}

function Draw-CoverImage($Graphics, [string]$Path, [int]$X, [int]$Y, [int]$W, [int]$H) {
  $img = [System.Drawing.Image]::FromFile($Path)
  try {
    $scale = [Math]::Max($W / $img.Width, $H / $img.Height)
    $drawW = [int][Math]::Ceiling($img.Width * $scale)
    $drawH = [int][Math]::Ceiling($img.Height * $scale)
    $drawX = $X + [int](($W - $drawW) / 2)
    $drawY = $Y + [int](($H - $drawH) / 2)
    $Graphics.DrawImage($img, $drawX, $drawY, $drawW, $drawH)
  } finally {
    $img.Dispose()
  }
}

function Write-ContactSheet([object[]]$Refs, [string]$OutPath, [int]$Cols, [int]$Rows, [string]$Title) {
  $cellW = 512
  $cellH = 704
  $headerH = 72
  $w = $Cols * $cellW
  $h = $headerH + ($Rows * $cellH)
  $bmp = [System.Drawing.Bitmap]::new($w, $h)
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  try {
    $g.Clear([System.Drawing.Color]::FromArgb(16,16,20))
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $font = [System.Drawing.Font]::new("Arial", 22, [System.Drawing.FontStyle]::Bold)
    $brush = [System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(230,245,240))
    $g.DrawString($Title, $font, $brush, 20, 18)
    $font.Dispose(); $brush.Dispose()
    for ($i = 0; $i -lt [Math]::Min($Refs.Count, $Cols * $Rows); $i++) {
      $ref = $Refs[$i]
      $x = ($i % $Cols) * $cellW
      $y = $headerH + ([int]($i / $Cols) * $cellH)
      $g.FillRectangle([System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(25,25,32)), $x, $y, $cellW, $cellH)
      Draw-CoverImage $g ([string]$ref.path) ($x + 8) ($y + 8) ($cellW - 16) ($cellH - 16)
    }
    $dir = Split-Path -Parent $OutPath
    if ($dir -and -not (Test-Path -LiteralPath $dir)) {
      New-Item -ItemType Directory -Force -Path $dir | Out-Null
    }
    $bmp.Save($OutPath, [System.Drawing.Imaging.ImageFormat]::Png)
  } finally {
    $g.Dispose()
    $bmp.Dispose()
  }
}

$packet = Read-JsonFile $PacketPath
$requestFolder = [string]$packet.request_folder
if (-not $requestFolder) { throw "Packet missing request_folder: $PacketPath" }

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$inputSubdirName = "starframe_qwen_$stamp"
$inputSubdir = Join-Path $ComfyInputRoot $inputSubdirName
New-Item -ItemType Directory -Force -Path $inputSubdir | Out-Null

$identityRefs = @($packet.references | Where-Object { $_.authority -eq "identity_anchor" -and $_.exists })
$styleRefs = @($packet.references | Where-Object { $_.authority -eq "outfit_or_style_only" -and $_.exists })
if ($identityRefs.Count -lt 1) { throw "No identity refs available in packet: $PacketPath" }
if ($styleRefs.Count -lt 1) { throw "No style/outfit refs available in packet: $PacketPath" }

$baseSource = Get-ExistingFullBasePath ([string]$styleRefs[0].path)
if (-not (Test-Path -LiteralPath $baseSource)) { throw "Base source missing: $baseSource" }

$image1 = Join-Path $inputSubdir "penny_qwen_image1_base.png"
$image2 = Join-Path $inputSubdir "penny_qwen_image2_face_sheet.png"
$image3 = Join-Path $inputSubdir "penny_qwen_image3_style_sheet.png"

Copy-Item -LiteralPath $baseSource -Destination $image1 -Force
Write-ContactSheet -Refs $identityRefs -OutPath $image2 -Cols 2 -Rows 2 -Title "Penny identity anchors only - use this face"
Write-ContactSheet -Refs $styleRefs -OutPath $image3 -Cols 4 -Rows 2 -Title "Outfit/style/mood only - do not borrow face"

$manifest = [ordered]@{
  ok = $true
  created_at = (Get-Date).ToString("o")
  authority = "windows_comfy_input_directory"
  packet_path = $PacketPath
  request_folder = $requestFolder
  comfy_input_root = $ComfyInputRoot
  comfy_input_subdir = $inputSubdir
  image1_base = [ordered]@{ source=$baseSource; path=$image1; comfy_name="$inputSubdirName/penny_qwen_image1_base.png" }
  image2_face_sheet = [ordered]@{ path=$image2; comfy_name="$inputSubdirName/penny_qwen_image2_face_sheet.png"; source_count=$identityRefs.Count }
  image3_style_sheet = [ordered]@{ path=$image3; comfy_name="$inputSubdirName/penny_qwen_image3_style_sheet.png"; source_count=$styleRefs.Count }
}

$out = Join-Path $requestFolder "qwen_comfy_inputs.json"
$manifest | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $out -Encoding UTF8
$manifest | ConvertTo-Json -Depth 8
