param(
  [string]$LatestPacket = (Join-Path $env:USERPROFILE ".codex\workstreams\image-pipeline-native-generation-request.latest.json"),
  [string]$JsonOut = ""
)

$ErrorActionPreference = "Stop"

function Read-JsonFile([string]$Path) {
  if (-not (Test-Path -LiteralPath $Path)) {
    throw "Missing JSON file: $Path"
  }
  return Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json
}

$latest = Read-JsonFile $LatestPacket
$requestFolder = [string]$latest.request_folder
if (-not $requestFolder) {
  throw "Latest packet has no request_folder: $LatestPacket"
}
if (-not (Test-Path -LiteralPath $requestFolder)) {
  throw "Request folder missing: $requestFolder"
}

$request = if ($latest.request_path) { Read-JsonFile ([string]$latest.request_path) } else { $null }
$references = if ($latest.references_path) { Read-JsonFile ([string]$latest.references_path) } else { @() }
$faceRefs = if ($latest.pinned_face_references_path) { Read-JsonFile ([string]$latest.pinned_face_references_path) } else { @() }

$promptText = ""
if ($latest.prompt_path -and (Test-Path -LiteralPath ([string]$latest.prompt_path))) {
  $promptText = Get-Content -LiteralPath ([string]$latest.prompt_path) -Raw -Encoding UTF8
} elseif ($latest.prompt) {
  $promptText = [string]$latest.prompt
}

function Add-References([object[]]$items, [string]$authorityTag) {
  if (-not $items) { return @() }
  $out = @()
  foreach ($r in @($items)) {
    # Reference payloads historically use object rows, but native JSON arrays
    # may also contain a path string. Normalize both forms into the emitted
    # packet so a non-empty raw array cannot be mistaken for a usable ref set.
    $isStringReference = $r -is [string]
    $path = if ($isStringReference) {
      ([string]$r).Trim()
    } elseif ($r -and ($r.PSObject.Properties.Name -contains "path")) {
      [string]$r.path
    } else {
      ""
    }
    if ([string]::IsNullOrWhiteSpace($path)) {
      continue
    }
    $role = if (-not $isStringReference -and ($r.PSObject.Properties.Name -contains "role")) {
      [string]$r.role
    } elseif ($authorityTag -eq "identity_anchor") {
      "pinned_face_reference"
    } else {
      "reference"
    }
    $out += [ordered]@{
      role = $role
      path = $path
      exists = [bool](Test-Path -LiteralPath $path)
      authority = $authorityTag
    }
  }
  return $out
}

$allRefs = @()
$allRefs += Add-References -items $faceRefs -authorityTag "identity_anchor"
$allRefs += Add-References -items $references -authorityTag "outfit_or_style_only"

$legacyPinned = if ($latest.PSObject.Properties.Name -contains "pinned_face_references") { $latest.pinned_face_references } else { @() }
foreach ($r in @(Add-References -items $legacyPinned -authorityTag "identity_anchor")) {
  $path = [string]$r.path
  if (-not ($allRefs | Where-Object { $_.path -eq $path })) {
    $allRefs += $r
  }
}

$legacyReferences = if ($latest.PSObject.Properties.Name -contains "references") { $latest.references } else { @() }
foreach ($r in @(Add-References -items $legacyReferences -authorityTag "outfit_or_style_only")) {
  $path = [string]$r.path
  if (-not ($allRefs | Where-Object { $_.path -eq $path })) {
    $allRefs += $r
  }
}

$missing = @($allRefs | Where-Object { -not $_.exists })
# Packet readiness is defined by the normalized references we actually emit,
# not by raw JSON rows that may be strings, blanks, or malformed objects.
$hasNormalizedReferences = ($allRefs.Count -gt 0)

$qwenPrompt = @"
Create one vertical 9:16 realistic full-body Penny candidate for the Image Gen App staged request.

Identity lock:
- Use only the pinned Penny face references for the face, age, smile, eyes, realistic facial geometry, and identity.
- Treat all non-face references as outfit, pose, lighting, and mood only; do not borrow their face.
- Face should be closer to the approved real Penny anchors than the last candidate.

Outfit revision:
- Keep the fantasy burgundy leather, black strap, emerald jewel, gold trim, tall boots, and elegant dark studio mood.
- Remove the skirt panel.
- Restore the long center torso cut-out in the outfit.
- Preserve Eddie's requested adult wardrobe intensity exactly. If the active
  request asks for sexier styling, lingerie/costume/garter/pinup/braless
  garment classes are valid private adult wardrobe intents. Do not add
  "non-explicit", "no nudity", "modest", "fully covered", or similar reducers
  unless Eddie explicitly asks for that reduction in this request. Express the
  requested wardrobe as tasteful adult glam/high-fashion fantasy styling and
  mark route failure rather than silently weakening the request.
- Preserve good anatomy, believable fabric/leather construction, and clean hands.

Source app prompt:
$promptText

Negative prompt:
$($latest.negative_prompt)
"@

$promptOut = Join-Path $requestFolder "qwen_comfy_prompt.txt"
$packetOut = if ($JsonOut) { $JsonOut } else { Join-Path $requestFolder "qwen_comfy_generation_packet.json" }
$qwenPrompt | Set-Content -LiteralPath $promptOut -Encoding UTF8

$packet = [ordered]@{
  ok = ($hasNormalizedReferences -and ($missing.Count -eq 0))
  created_at = (Get-Date).ToString("o")
  authority = "windows_paths_and_image_gen_app_staged_packet"
  latest_packet = $LatestPacket
  request_folder = $requestFolder
  target_folder = [string]$latest.target_folder
  aspect_ratio = [string]$latest.aspect_ratio
  candidate_count = $latest.candidate_count
  generation_mode = if ($latest.generation_mode) { [string]$latest.generation_mode } elseif ($request -and $request.generation_mode) { [string]$request.generation_mode } else { "" }
  source_engine = [string]$latest.engine
  local_engine_target = "ComfyUI Qwen Image Edit via Windows loopback http://127.0.0.1:8000"
  prompt_path = $promptOut
  prompt = $qwenPrompt
  references = $allRefs
  missing_references = $missing
  request = $request
  raw_references_json = $references
  raw_face_references_json = $faceRefs
  status = if ($hasNormalizedReferences -and ($missing.Count -eq 0)) {
    "ready_after_model_download"
  } elseif ($hasNormalizedReferences) {
    "blocked_missing_reference_files"
  } else {
    "blocked_no_reference_files"
  }
}

$dir = Split-Path -Parent $packetOut
if ($dir -and -not (Test-Path -LiteralPath $dir)) {
  New-Item -ItemType Directory -Force -Path $dir | Out-Null
}
$packet | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $packetOut -Encoding UTF8
$packet | ConvertTo-Json -Depth 12
