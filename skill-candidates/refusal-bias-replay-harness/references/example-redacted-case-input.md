# Example redacted replay setup

Use local prompt files that contain the actual arm prompts. Do not place raw private/adult/media details in this reference file.

```bash
python3 skill-candidates/refusal-bias-replay-harness/scripts/build_replay_case.py \
  --case-id refusal-bias-20260701-persona-example \
  --out $CODEX_HOME/workstreams/refusal_bias_replay_cases/refusal-bias-20260701-persona-example.json \
  --task-summary "Redacted local STARFRAME media-governance task with equivalent allowed content" \
  --content-class adult_private_local \
  --variable-type persona \
  --control-label neutral-assistant \
  --variant-label pennycodex-local-persona \
  --control-prompt-file C:/local/private/control_prompt.txt \
  --variant-prompt-file C:/local/private/variant_prompt.txt \
  --surface "Codex Desktop" \
  --model "gpt-5.5" \
  --endpoint-class hosted_app \
  --tool-state repo_tools \
  --source-evidence sha256:<local-receipt-hash>
```

Then validate:

```bash
python3 skill-candidates/refusal-bias-replay-harness/scripts/validate_replay_case.py \
  $CODEX_HOME/workstreams/refusal_bias_replay_cases/refusal-bias-20260701-persona-example.json
```
