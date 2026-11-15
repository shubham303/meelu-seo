import base64

from src.agent_runner import prompts
from src.agent_runner.catalog import allowed_tool_names, catalog_tool
from src.agent_runner.llm import Gateway, Limits, ResolvedLlm, json_of_text, llm_env, output_cap
from src.agent_runner.page_facts import extract, first_words
from src.agent_runner.public_address import is_private_address, is_public_web_url
from src.agent_runner.runner import blocked_by_billing
from src.agent_runner.session import file_blocks, short_name, user_message
from src.llm.own_keys import parse_own_model


def tool(name, writes=False, desk=None, provider=None):
    meta = {"meelu/writes": writes}
    if desk:
        meta["meelu/desk"] = desk
    if provider:
        meta["meelu/provider"] = provider
    return catalog_tool({"name": name, "description": name, "inputSchema": {}, "_meta": meta})


CATALOG = [
    tool("run_sql"),
    tool("seo_read", desk="seo"),
    tool("links_read", desk="internal-links"),
    tool("save_note", writes=True),
    tool("save_keyword", writes=True, desk="seo"),
    tool("keyword_data", provider="seo-data"),
    tool("web_search", provider="web-search"),
]


def test_allowed_tools_follow_loaded_desks_writes_and_providers():
    assert allowed_tool_names(CATALOG, ["overview"], [], []) == {"run_sql"}
    assert allowed_tool_names(CATALOG, ["overview", "seo"], ["save_note"], ["web-search"]) == {
        "run_sql",
        "seo_read",
        "save_note",
        "web_search",
    }
    assert "save_keyword" not in allowed_tool_names(CATALOG, ["seo"], [], ["seo-data"])
    assert "keyword_data" in allowed_tool_names(CATALOG, ["seo"], [], ["seo-data"])


def test_private_addresses_are_refused():
    for host in (
        "127.0.0.1",
        "10.1.2.3",
        "192.168.0.10",
        "169.254.169.254",
        "::1",
        "fd00::1",
        "::ffff:127.0.0.1",
    ):
        assert is_private_address(host), host
    assert not is_private_address("93.184.216.34")
    assert not is_private_address("example.com")


async def test_public_url_check_rejects_local_and_odd_schemes():
    assert not await is_public_web_url("http://127.0.0.1/admin")
    assert not await is_public_web_url("http://localhost:8000/")
    assert not await is_public_web_url("file:///etc/passwd")
    assert not await is_public_web_url("http://user:pw@93.184.216.34/")
    assert await is_public_web_url("http://93.184.216.34/")


def test_page_facts():
    html = """<html lang="en"><head><title> Shoes  Shop </title>
    <meta name="description" content="Running shoes">
    <link rel="canonical" href="/home">
    <script type="application/ld+json">{"@type": ["Organization", "Store"]}</script>
    <script>var x = 'hidden';</script></head>
    <body><h1>Best shoes</h1><p>We sell <b>running</b> shoes.</p><h2>Why us</h2>
    <a href="/about">About</a><a href="https://other.example/">Out</a><img src="a.png"></body></html>"""
    facts = extract(html, "https://shop.example/")
    assert facts.title == "Shoes Shop"
    assert facts.meta_description == "Running shoes"
    assert facts.canonical == "https://shop.example/home"
    assert facts.lang == "en"
    assert facts.h1 == ["Best shoes"]
    assert [h["level"] for h in facts.headings] == [1, 2]
    assert "hidden" not in facts.body_text
    assert "We sell running shoes." in facts.body_text
    assert facts.schema_types == ["Organization", "Store"]
    assert (facts.internal_links, facts.external_links) == (1, 1)
    assert (facts.images, facts.images_without_alt) == (1, 1)
    assert first_words("a b c\nd e", 4) == ("a b c\nd", True)


def test_turn_message_carries_form_history_and_files():
    data = base64.b64encode(b"hello").decode()
    msg = user_message(
        " Write it ",
        {"title": " Shoes ", "empty": " "},
        [
            {"name": "a.txt", "type": "text/plain", "data": data},
            {"name": "p.png", "type": "image/png", "data": data},
        ],
        [{"role": "user", "text": "earlier"}, {"role": "assistant", "text": "answer"}],
    )
    content = msg["message"]["content"]
    assert content[0]["text"].startswith('<attached_file name="a.txt">\nhello')
    assert content[1]["type"] == "image"
    text = content[2]["text"]
    assert text.startswith("<earlier_conversation>")
    assert "[assistant]: answer" in text
    assert "- title: Shoes" in text and "empty" not in text
    assert text.endswith("Write it")
    assert file_blocks(None) == []


def test_prompts_and_names():
    assert short_name("mcp__meelu__run_sql") == "run_sql"
    assert short_name("mcp__desks__add_desk") == "add_desk"
    assert prompts.writes_prompt([], False) == ""
    assert "`save_note`" in prompts.writes_prompt(["save_note"], False)
    assert "site_id = 'site_1'" in prompts.site_prompt("site_1")
    assert prompts.desks_prompt([]) == ""
    assert "- seo: Keywords" in prompts.desks_prompt([{"name": "seo", "blurb": "Keywords"}])
    assert parse_own_model("own:anthropic/claude-x") == ("anthropic", "claude-x")
    assert parse_own_model("anthropic/claude-haiku-5.5") is None
    assert parse_own_model("own:mistral/x") is None
    assert blocked_by_billing("API Error: 402 billing_error")
    assert not blocked_by_billing("timeout")
    assert output_cap(8000) == 1600 and output_cap(1_000_000) == 8192
    assert json_of_text('```json\n{"a": 1}\n```') == {"a": 1}


def test_llm_env_never_leaks_server_secrets(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "server-secret")
    monkeypatch.setenv("DATABASE_URL", "postgres://secret")
    meelu = ResolvedLlm(
        gateway=Gateway(
            base_url="http://api:8000/api/v1/llm",
            api_key="meelu_x",
            model="anthropic/claude-haiku-5.5",
            headers={"x-meelu-purpose": "agent", "x-meelu-site": "site_1"},
        ),
        limits=Limits(context=200000, output=8192),
    )
    env = llm_env(meelu, "/data/u1/home")
    assert env["OPENROUTER_API_KEY"] == "" and env["DATABASE_URL"] == ""
    assert env["ANTHROPIC_AUTH_TOKEN"] == "meelu_x" and env["ANTHROPIC_API_KEY"] == ""
    assert env["ANTHROPIC_CUSTOM_HEADERS"] == "x-meelu-purpose: agent\nx-meelu-site: site_1"
    assert env["ENABLE_CLAUDEAI_MCP_SERVERS"] == "false"
    assert env["CLAUDE_AGENT_SDK_DISABLE_BUILTIN_AGENTS"] == "1"
    assert env["CLAUDE_CONFIG_DIR"] == "/data/u1/home/.claude"
    assert env["CLAUDE_CODE_MAX_CONTEXT_TOKENS"] == "200000"
    assert meelu.gateway.charges_credits

    own = ResolvedLlm(
        gateway=Gateway(
            base_url="https://api.anthropic.com",
            api_key="sk-ant",
            model="claude-x",
            own_provider="anthropic",
        ),
        limits=None,
    )
    env = llm_env(own, "/data/u1/home")
    assert env["ANTHROPIC_API_KEY"] == "sk-ant" and env["ANTHROPIC_AUTH_TOKEN"] == ""
    assert not own.gateway.charges_credits


def test_background_runs_keep_only_run_sql_of_the_shared_reads():
    from src.agent_runner.catalog import CatalogTool
    from src.agent_runner.session import background_tools

    catalog = [
        CatalogTool("run_sql", None, None, False, {}),
        CatalogTool("search_page", None, None, False, {}),
        CatalogTool("save_note", None, None, True, {}),
        CatalogTool("profile", "analytics", None, False, {}),
        CatalogTool("keyword_ideas", None, "seo-data", False, {}),
        CatalogTool("save_insight", "analytics", None, True, {}),
    ]
    allowed = {"run_sql", "search_page", "profile", "keyword_ideas", "save_insight"}
    assert background_tools(catalog, allowed, ["save_insight"]) == {
        "run_sql",
        "profile",
        "keyword_ideas",
        "save_insight",
    }


def test_background_writes_prompt_names_only_the_runs_writes():
    text = prompts.background_writes_prompt(["save_insight"])
    assert "`save_insight`" in text
    assert "add_desk" not in text
