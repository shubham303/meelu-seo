from src.agent_scope.content.ask_content import scope as ask_content
from src.agent_scope.content.content_draft import scope as content_draft

ACTIONS = {
    "content-draft": content_draft,
    "ask-content": ask_content,
}
