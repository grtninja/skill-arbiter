# Stage coverage schema

Each coverage receipt should contain:

```json
{
  "project_root": "C:\\...",
  "generated_at": "ISO-8601",
  "model_family": "wan22_a14b_i2v|qwen_image|sdxl|voice|mixed",
  "source_assets": [{"path":"C:\\...", "sha256":"...", "class":"generated_anchor"}],
  "artifact_inventory": [{"path":"C:\\...", "sha256":"...", "type":"lora|adapter|controlnet|voice|workflow", "model_family":"..."}],
  "stages": {
    "stage6_i2v_motion_continuity": {
      "status": "executable_lora|executable_adapter|candidate_training_path|blocked_with_exact_reason",
      "artifact_paths": ["C:\\..."],
      "workflow_nodes": ["LoraLoader", "WanImageToVideo"],
      "candidate_manifest": "C:\\...",
      "qc_gate": "MX3 every-frame + visual review",
      "notes": "..."
    }
  }
}
```

Status rules:

- `executable_lora`: only when a local LoRA file exists and is wired or ready to wire into the target workflow.
- `executable_adapter`: when a local equivalent conditioning subsystem exists and is wired or ready to wire.
- `candidate_training_path`: when the next local command can create the missing artifact from an approved manifest.
- `blocked_with_exact_reason`: only with exact missing prerequisite and next repair command.
