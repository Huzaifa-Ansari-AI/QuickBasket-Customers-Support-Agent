"""Offline fake chat model for deterministic unit and integration tests."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import Runnable, RunnableLambda
from langchain_core.utils.function_calling import convert_to_openai_tool
from pydantic import BaseModel, Field


class FakeChatModel(BaseChatModel):
    """Scripted offline chat model supporting tool calls and structured output."""

    responses: list[AIMessage | str | BaseModel | dict[str, Any]] = Field(default_factory=list)
    received_messages: list[list[BaseMessage]] = Field(default_factory=list)
    call_index: int = 0

    @property
    def _llm_type(self) -> str:
        return "fake-quickbasket"

    def _next_response(self) -> AIMessage | str | BaseModel | dict[str, Any]:
        if self.call_index >= len(self.responses):
            raise RuntimeError(
                f"FakeChatModel ran out of scripted responses after {self.call_index} call(s)."
            )
        item = self.responses[self.call_index]
        self.call_index += 1
        return item

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        self.received_messages.append(list(messages))
        item = self._next_response()
        if isinstance(item, AIMessage):
            ai_msg = item
        elif isinstance(item, str):
            ai_msg = AIMessage(content=item)
        else:
            ai_msg = AIMessage(content=str(item))
        return ChatResult(generations=[ChatGeneration(message=ai_msg)])

    def bind_tools(
        self,
        tools: Sequence[dict[str, Any] | type | Any],
        *,
        tool_choice: str | None = None,
        **kwargs: Any,
    ) -> Runnable[Any, BaseMessage]:
        """Accept tool bindings for LangChain create_agent while sharing call history."""
        for t in tools:
            convert_to_openai_tool(t)
        return self

    def with_structured_output(
        self,
        schema: type[BaseModel] | dict[str, Any],
        **kwargs: Any,
    ) -> Runnable[Any, Any]:
        """Return a runnable yielding the next scripted structured output object."""

        def _invoke(input_value: Any) -> Any:
            if isinstance(input_value, list):
                msgs = list(input_value)
            elif isinstance(input_value, str):
                msgs = [HumanMessage(content=input_value)]
            elif hasattr(input_value, "to_messages"):
                msgs = list(input_value.to_messages())
            else:
                msgs = [HumanMessage(content=str(input_value))]

            self.received_messages.append(msgs)
            item = self._next_response()

            if isinstance(schema, type) and issubclass(schema, BaseModel):
                if isinstance(item, schema):
                    return item
                if isinstance(item, dict):
                    return schema.model_validate(item)
                raise TypeError(
                    f"Scripted structured response must be {schema.__name__} or dict, got {type(item).__name__}."
                )
            return item

        return RunnableLambda(_invoke)
