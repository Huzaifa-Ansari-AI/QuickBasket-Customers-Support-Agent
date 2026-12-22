"""Offline fake chat model for deterministic unit and integration tests."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
from math import sqrt
from typing import Any

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import Runnable, RunnableLambda
from langchain_core.utils.function_calling import convert_to_openai_tool
from pydantic import BaseModel, Field


class FakeChatModel(BaseChatModel):
    """Scripted offline chat model supporting tool calls and structured output."""

    responses: list[Any] = Field(default_factory=list)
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


def fake_embeddings(size: int = 64) -> DeterministicFakeEmbedding:
    """Return offline deterministic embeddings (no network or API key required)."""
    return DeterministicFakeEmbedding(size=size)


def _cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = sqrt(sum(a * a for a in vec_a))
    norm_b = sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class FakeVectorIndex:
    """Offline in-memory Pinecone-like index adapter with namespace and dimension checks."""

    def __init__(self, dimension: int = 64) -> None:
        self.dimension = dimension
        self._namespaces: dict[str, dict[str, dict[str, Any]]] = {}

    def upsert(self, vectors: list[dict[str, Any]], namespace: str = "") -> dict[str, int]:
        bucket = self._namespaces.setdefault(namespace, {})
        for vec in vectors:
            values = list(vec["values"])
            if len(values) != self.dimension:
                raise ValueError(
                    f"Vector dimension mismatch: expected {self.dimension}, got {len(values)}."
                )
            bucket[str(vec["id"])] = {
                "id": str(vec["id"]),
                "values": values,
                "metadata": dict(vec.get("metadata", {})),
            }
        return {"upserted_count": len(vectors)}

    def delete(
        self,
        ids: list[str] | None = None,
        namespace: str = "",
        delete_all: bool = False,
    ) -> None:
        bucket = self._namespaces.setdefault(namespace, {})
        if delete_all:
            bucket.clear()
            return
        for item_id in ids or []:
            bucket.pop(str(item_id), None)

    def list_ids(self, namespace: str = "") -> list[str]:
        return sorted(self._namespaces.get(namespace, {}).keys())

    def query(
        self,
        vector: list[float],
        top_k: int = 3,
        namespace: str = "",
        include_metadata: bool = True,
    ) -> dict[str, Any]:
        values = list(vector)
        if len(values) != self.dimension:
            raise ValueError(
                f"Query vector dimension mismatch: expected {self.dimension}, got {len(values)}."
            )
        bucket = self._namespaces.get(namespace, {})
        scored = []
        for item in bucket.values():
            score = _cosine_similarity(values, item["values"])
            match: dict[str, Any] = {"id": item["id"], "score": score}
            if include_metadata:
                match["metadata"] = dict(item["metadata"])
            scored.append(match)
        scored.sort(key=lambda m: m["score"], reverse=True)
        return {"matches": scored[:top_k]}


class FakeClock:
    """Deterministic UTC clock helper for rate-limit, lockout, and SLA tests."""

    def __init__(self, start: datetime | None = None) -> None:
        self._now = start or datetime(2026, 12, 21, 9, 0, 0, tzinfo=timezone.utc)

    def now(self) -> datetime:
        return self._now

    def advance(self, **kwargs: Any) -> datetime:
        self._now = self._now + timedelta(**kwargs)
        return self._now
