# Engine AI Agent and MCP Reference Snapshot

Last researched: 2026-05-05.

## Unity

Primary sources checked:

- Unity AI docs: https://docs.unity.com/en-us/ai
- Unity AI feature page: https://unity.com/features/ai
- Unity Support open beta guide: https://support.unity.com/hc/en-us/articles/48060149523476-Getting-started-with-Unity-AI-open-beta-user-guide

Evidence snapshot:

- Unity has a current first-party Unity AI suite with an Editor-integrated Agentic Assistant, AI Gateway, and Unity Official MCP Server.
- Unity describes the assistant as project-aware and able to help with answers, code, actions, asset generation, and workflow automation.
- Access is version/subscription gated. Current support guidance says Unity Editor 6.3+, linked Unity Cloud project, accepted AI terms, `com.unity.ai.assistant`, and provisioned credits. Unity's feature page also says Unity 6.0+ for Unity AI Beta/MCP, so verify the exact editor/package requirement live before install.
- AI Gateway can connect a preferred third-party agent; Unity says Gateway usage with third-party agents does not consume Unity credits, while the Unity agent/MCP access is subscription/credit gated.

Operational guidance:

- Treat Unity AI/MCP as a current first-party lane, but verify requirements live before installing.
- Do not assume it is available in an arbitrary Unity install; check editor version, package availability, Unity Cloud link, AI terms, organization feature enablement, and credits.
- For Eddie's private stack, isolate Unity project data and do not send private assets/code to cloud services unless explicitly scoped.

## Unreal / Epic

Primary and related sources checked:

- Epic/Fortnite AI-powered conversations news: https://www.fortnite.com/news/bring-npcs-to-life-with-ai-powered-conversations
- Epic UEFN AI/NPC docs: https://dev.epicgames.com/documentation/en-us/uefn/ai-and-npcs-in-unreal-editor-for-fortnite
- Epic UEFN NPC behavior docs: https://dev.epicgames.com/documentation/en-us/uefn/understanding-npc-behavior-in-unreal-editor-for-fortnite
- Epic UEFN custom NPC behavior docs: https://dev.epicgames.com/documentation/en-us/uefn/create-custom-npc-behavior-in-unreal-editor-for-fortnite
- Epic UEFN conversation docs: https://dev.epicgames.com/documentation/en-us/uefn/conversations-in-unreal-editor-for-fortnite
- UE-MCP third-party/open-source Unreal MCP bridge: https://ue-mcp.com/

Evidence snapshot:

- Epic's official UEFN docs show AI/NPC, custom NPC behavior, Verse, NPC spawner, animation, and conversation tooling.
- Epic's April 16, 2026 Fortnite/UEFN announcement says the new conversations system is Experimental and can create AI-powered characters with personalities and voices that talk, react, respond to player actions, and drive gameplay; publishing with conversations is not available until a later beta.
- Epic's public UEFN conversation stack uses cloud model/TTS services and rule-gated personas, so it is not a private/local free-for-all runtime.
- The searched public Epic docs did not prove a Unity-style first-party general Unreal Editor MCP/agent product for regular UE projects at this time. There are signs and rumors, but do not treat rumors as installed capability.
- Third-party Unreal MCP/editor-agent bridges exist. UE-MCP advertises an MCP server plus C++ bridge plugin, UE 5.4-5.7 compatibility, and hundreds of editor actions.

Operational guidance:

- Treat Epic UEFN AI/NPC/conversation docs as first-party current engine guidance, especially for NPC chatter, behavior, and reactive systems.
- Treat regular Unreal Engine editor-agent/MCP bridges as third-party unless Epic has an official page for the exact product. Require white-hat review, repo/source inspection, license check, and Eddie approval before local installation.
- Do not install a third-party MCP/editor bridge into Unreal projects without a candidate-first plan, backups, and a private-data boundary review.
- If the requested work is Oblivion Remastered modding, remember that UE tooling is only indirectly useful: the shipped game is not a full editable UE project, so mod loader contracts, cooked asset formats, plugins, and logs are more authoritative than general Unreal editor workflows.
