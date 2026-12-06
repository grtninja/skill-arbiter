# MetaRanker consensus packet template

```json
{
  "decision": "one sentence decision under review",
  "owner_lane": "owning expert or skill",
  "lanes": [
    {
      "lane_id": "lane-a",
      "role": "scan | probe | compare | validate | adjudicate | support",
      "tool_surface": "script/local-agent/model/reference-repo/security-lane",
      "route_locality": "local path, loopback, queue id, device id, or repo command",
      "evidence_class": "confirmed | supporting | degraded | conflicted | stale",
      "artifact": "path or run id",
      "finding": "short finding"
    }
  ],
  "agreements": [],
  "conflicts": [],
  "consensus_status": "consensus | conflict | degraded_basis | insufficient_evidence",
  "guardiantrace_required": true,
  "recommendation": "admit | guarded | review | block | next validation step",
  "artifact": "durable packet path"
}
```
