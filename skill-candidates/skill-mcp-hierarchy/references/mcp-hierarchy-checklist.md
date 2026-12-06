# MCP Hierarchy Checklist

Use this checklist before touching MCP or app surfaces:

1. What single question am I trying to answer right now?
2. Can the repo, local files, tests, logs, or current thread answer it without MCP?
3. Did the user name an MCP, app, or connector explicitly?
4. If not, which one surface is authoritative for this task?
5. What is the exact stop condition after that surface answers?

Escalate to discovery only when:

- the task truly depends on a tool that is not already known
- the named or authoritative surface is missing or broken
- MCP configuration or connector availability is itself the task

Avoid:

- listing every MCP server before choosing a task lane
- opening unrelated apps because they happen to be available
- repeating the same evidence fetch across several connectors without a conflict to resolve
