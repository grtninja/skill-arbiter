# Web Intel Source Rights Admission Matrix

Use this matrix when a source or packet might influence STARFRAME routing.

## Candidate-only by default

- official blog posts
- public benchmark pages
- archive/tag indexes
- public OCR/model indexes
- third-party owner packets
- local fold-in packets derived from those sources

## Extra caution classes

- anything that mixes public source text with private local prompts
- crawled data whose rights or robots posture is unclear
- provenance/C2PA claims presented as truth rather than support evidence
- benchmark/eval claims used as runtime-readiness proof
- prompt-cache or memory-cache behavior involving private/adult/local-only material

## Promotion blockers

- missing `rights_context`
- missing `crawler_policy_segmentation`
- missing `prompt_cache_privacy`
- `candidate_only=false` without owner proof
- `runtime_adoption_allowed=true` without a separate owner lane
