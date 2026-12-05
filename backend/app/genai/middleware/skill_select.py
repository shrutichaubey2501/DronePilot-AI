from collections.abc import Callable

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse
from langchain.messages import SystemMessage

from app.genai.messages import message_text, tool_names, tool_text
from app.genai.middleware.skills import load_skill, select_skill


class SkillSelectMiddleware(AgentMiddleware):
    """Load one answer procedure after a tool has returned evidence."""

    def wrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], ModelResponse],
    ) -> ModelResponse:
        skill_name = select_skill(tool_names(request.messages), tool_text(request.messages))
        if skill_name is None:
            return handler(request)
        base = ""
        if request.system_message is not None:
            base = message_text(request.system_message)
        # The base prompt is the first block. Skills are appended fresh on each call.
        base = base.split("\n\n# Skill\n", 1)[0]
        system = SystemMessage(content=f"{base}\n\n# Skill\n{load_skill(skill_name)}")
        return handler(request.override(system_message=system))
