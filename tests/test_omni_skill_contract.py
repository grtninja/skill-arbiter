from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skill-candidates" / "omni-skill" / "SKILL.md"
RESEARCH = ROOT / "skill-candidates" / "omni-skill" / "references" / "research-table.md"
AGENT = ROOT / "skill-candidates" / "omni-skill" / "references" / "research-agent-contract.md"
ROUTER = ROOT / "skill-candidates" / "000-starframe-skill-router" / "SKILL.md"


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_omni_skill_exists_and_is_discoverable():
    text = _text(SKILL)
    assert 'name: "omni-skill"' in text
    assert "Use when" in text.split("---", 2)[1]
    assert "capability" in text.lower()
    assert "skill" in text.lower()
    assert "plugin" in text.lower()
    assert "mcp" in text.lower()
    assert "tool" in text.lower()


def test_omni_routes_before_researching():
    text = _text(SKILL)
    inventory = text.index("Inventory")
    score = text.index("Score")
    research = text.index("Research sub-agent")
    assert inventory < score < research
    assert "skill-hub" in text
    assert "skill-mcp-hierarchy" in text


def test_omni_spawns_dedicated_research_subagent_for_capability_gaps():
    text = _text(SKILL)
    assert "OMNI_RESEARCH_REQUIRED" in text
    assert "CAPABILITY_UNRESOLVED" in text
    assert "dedicated research sub-agent" in text.lower()
    assert "self-contained" in text.lower()
    assert "independent" in text.lower()


def test_research_table_is_broad_typed_and_tiered():
    text = _text(RESEARCH)
    for domain in [
        "OpenAI / ChatGPT / Codex",
        "Windows / native",
        "NVIDIA / GPU",
        "AMD",
        "3D / VRM",
        "Blender / asset creation",
        "Voice",
        "UI / frontend",
        "Security",
        "Academic / research",
        "Community evidence",
        "Local project history",
    ]:
        assert domain in text
    for tier in ["Tier A", "Tier B", "Tier C", "Tier D"]:
        assert tier in text
    assert "Research stopping rule" in text


def test_research_agent_returns_adopt_adapt_create_or_unresolved():
    text = _text(AGENT)
    for outcome in ["ADOPT", "ADAPT", "CREATE", "CAPABILITY_UNRESOLVED"]:
        assert outcome in text
    for field in [
        "missing_capability",
        "sources_consulted",
        "recommended_capability_stack",
        "validation_recipe",
        "licensing_provenance",
        "return_to_parent",
    ]:
        assert field in text


def test_skill_creation_is_followed_by_validation_and_retry():
    text = _text(SKILL)
    create_index = text.index("Create or adapt")
    validate_index = text.index("Validate capability")
    retry_index = text.index("Retry original task")
    assert create_index < validate_index < retry_index
    assert "skill-creator-openclaw" in text
    assert "skill-auditor" in text
    assert "skill-arbiter-lockdown-admission" in text


def test_omni_prevents_unbounded_catalog_loading():
    text = _text(SKILL)
    assert "deep-load only" in text.lower()
    assert "task-relevant" in text.lower()
    assert "do not deep-load the entire catalog" in text.lower()


def test_starframe_router_invokes_omni_without_user_skill_command():
    text = _text(ROUTER)
    assert "omni-skill" in text
    assert "before declaring any tool or skill missing" in text.lower()
    assert "without requiring" in text.lower()
