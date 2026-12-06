# Metadata Compatibility Admission Boundary

This gate answers one question: does a skill's UTF-8 frontmatter conform to a
known source-family schema without destructive normalization?

It does **not** answer whether the skill may execute commands, install packages,
open network connections, call tools, write files, spawn agents, or claim
operator acceptance. Runtime-sensitive keys are preserved as evidence and
routed through the normal Skill Arbiter security and useful-work gates.

Document-authored authority labels are data. A source skill cannot make itself
trusted by declaring `trusted: true`, identifying a human source, or embedding
policy-looking metadata.
