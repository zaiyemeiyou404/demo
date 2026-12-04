from xunji.adapters.mock_model import MockChatModel
from xunji.adapters.openai_compatible import OpenAICompatibleChatModel
from xunji.contracts.errors import ModelError
from xunji.contracts.model import ChatModel
from xunji.settings import Settings


def build_model(
    *,
    provider: str,
    settings: Settings,
    base_url: str | None = None,
    api_key: str | None = None,
    model: str | None = None,
) -> ChatModel:
    """Choose a ChatModel. This is the only place that knows provider names."""

    if provider == "mock":
        return MockChatModel()
    if provider == "openai_compatible":
        resolved_url = (base_url or settings.openai_base_url).strip()
        resolved_model = (model or settings.openai_model).strip()
        if not resolved_url:
            raise ModelError("缺少 OpenAI 兼容接口的 base_url。")
        if not resolved_model:
            raise ModelError("缺少模型名称。")
        return OpenAICompatibleChatModel(
            base_url=resolved_url,
            api_key=api_key or settings.openai_api_key,
            model=resolved_model,
            timeout=settings.model_timeout_seconds,
        )
    raise ModelError(f"未知模型提供方：{provider}")
