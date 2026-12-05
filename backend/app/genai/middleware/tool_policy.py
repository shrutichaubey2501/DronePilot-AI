from collections.abc import Callable

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse

WEB_TOOL = "search_web"


def allowed_tools(tools: list, web_search_enabled: bool) -> list:
    if web_search_enabled:
        return list(tools)
    return [tool for tool in tools if _name(tool) != WEB_TOOL]


def _name(tool: object) -> str:
    if isinstance(tool, dict):
        return str(tool.get("name", ""))
    return str(getattr(tool, "name", ""))


class ToolPolicyMiddleware(AgentMiddleware):
    """Remove open web search unless this request turned it on."""

    def wrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], ModelResponse],
    ) -> ModelResponse:
        enabled = bool(getattr(request.runtime.context, "web_search_enabled", False))
        return handler(request.override(tools=allowed_tools(list(request.tools), enabled)))
