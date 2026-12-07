"""Anthropic adapter: structured output through `output_config` and a JSON schema."""

from collections.abc import Mapping
from typing import Any

import anthropic
from anthropic import AsyncAnthropic, transform_schema
from anthropic.types import Message
from pydantic import BaseModel, ValidationError

from learning_paths.core.ai import AIError, Prompt


def _params(
    model: str, max_tokens: int, prompt: Prompt, schema: type[BaseModel], effort: str | None
) -> dict[str, Any]:
    output_config: dict[str, Any] = {
        "format": {"type": "json_schema", "schema": transform_schema(schema.model_json_schema())}
    }
    if effort is not None:
        output_config["effort"] = effort
    return {
        "model": model,
        "max_tokens": max_tokens,
        "system": prompt.system,
        "messages": [{"role": "user", "content": prompt.user}],
        "output_config": output_config,
    }


def _parse[T: BaseModel](message: Message, schema: type[T]) -> T:
    if message.stop_reason == "max_tokens":
        raise AIError("The AI answer was cut off before it was complete.")
    text = "".join(block.text for block in message.content if block.type == "text")
    try:
        return schema.model_validate_json(text)
    except ValidationError as error:
        raise AIError("The AI answer did not match the expected structure.") from error


class ClaudeModel:
    def __init__(
        self,
        client: AsyncAnthropic,
        model: str,
        *,
        effort: str | None = None,
        max_tokens: int = 16_000,
    ) -> None:
        self._client = client
        self._model = model
        self._effort = effort
        self._max_tokens = max_tokens

    async def complete[T: BaseModel](self, prompt: Prompt, schema: type[T]) -> T:
        try:
            message = await self._client.messages.create(
                **_params(self._model, self._max_tokens, prompt, schema, self._effort)
            )
        except anthropic.APIError as error:
            raise AIError(f"The AI service failed ({type(error).__name__}).") from error
        return _parse(message, schema)


class ClaudeBatch:
    def __init__(
        self,
        client: AsyncAnthropic,
        model: str,
        *,
        effort: str | None = None,
        max_tokens: int = 16_000,
    ) -> None:
        self._client = client
        self._model = model
        self._effort = effort
        self._max_tokens = max_tokens

    async def submit(self, prompts: Mapping[str, Prompt], schema: type[BaseModel]) -> str:
        requests: list[Any] = [
            {
                "custom_id": key,
                "params": _params(self._model, self._max_tokens, prompt, schema, self._effort),
            }
            for key, prompt in prompts.items()
        ]
        try:
            batch = await self._client.messages.batches.create(requests=requests)
        except anthropic.APIError as error:
            raise AIError(f"The batch could not be submitted ({type(error).__name__}).") from error
        return batch.id

    async def collect[T: BaseModel](self, batch_id: str, schema: type[T]) -> dict[str, T] | None:
        try:
            batch = await self._client.messages.batches.retrieve(batch_id)
            if batch.processing_status != "ended":
                return None
            results: dict[str, T] = {}
            async for entry in await self._client.messages.batches.results(batch_id):
                if entry.result.type != "succeeded":
                    continue
                try:
                    results[entry.custom_id] = _parse(entry.result.message, schema)
                except AIError:
                    continue
        except anthropic.APIError as error:
            raise AIError(f"The batch could not be read ({type(error).__name__}).") from error
        return results
