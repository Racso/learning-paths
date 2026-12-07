"""OpenAI adapter: structured output through the Responses API's JSON schema format.

Strict mode rejects some of what Pydantic emits (keywords next to a `$ref`), so the
schema goes through the SDK's own converter, the one its `parse` helpers use.
"""

import json
from collections.abc import Mapping
from http import HTTPStatus
from typing import Any

import openai
from openai import AsyncOpenAI
from openai.lib._pydantic import to_strict_json_schema
from pydantic import BaseModel, ValidationError

from learning_paths.core.ai import AIError, Prompt


def _body(model: str, prompt: Prompt, schema: type[BaseModel]) -> dict[str, Any]:
    return {
        "model": model,
        "instructions": prompt.system,
        "input": prompt.user,
        "text": {
            "format": {
                "type": "json_schema",
                "name": schema.__name__,
                "schema": to_strict_json_schema(schema),
                "strict": True,
            }
        },
    }


def _validate[T: BaseModel](raw_json: str, schema: type[T]) -> T:
    try:
        return schema.model_validate_json(raw_json)
    except ValidationError as error:
        raise AIError("The AI answer did not match the expected structure.") from error


def _output_text(response: Mapping[str, Any]) -> str:
    return "".join(
        part["text"]
        for item in response.get("output", [])
        if item.get("type") == "message"
        for part in item.get("content", [])
        if part.get("type") == "output_text"
    )


class GPTModel:
    def __init__(self, client: AsyncOpenAI, model: str) -> None:
        self._client = client
        self._model = model

    async def complete[T: BaseModel](self, prompt: Prompt, schema: type[T]) -> T:
        try:
            response = await self._client.responses.create(**_body(self._model, prompt, schema))
        except openai.OpenAIError as error:
            raise AIError(f"The AI service failed ({type(error).__name__}).") from error
        if response.status == "incomplete":
            raise AIError("The AI answer was cut off before it was complete.")
        return _validate(response.output_text, schema)


class GPTBatch:
    def __init__(self, client: AsyncOpenAI, model: str) -> None:
        self._client = client
        self._model = model

    async def submit(self, prompts: Mapping[str, Prompt], schema: type[BaseModel]) -> str:
        lines = (
            json.dumps(
                {
                    "custom_id": key,
                    "method": "POST",
                    "url": "/v1/responses",
                    "body": _body(self._model, prompt, schema),
                }
            )
            for key, prompt in prompts.items()
        )
        try:
            upload = await self._client.files.create(
                file=("batch.jsonl", "\n".join(lines).encode()), purpose="batch"
            )
            batch = await self._client.batches.create(
                input_file_id=upload.id, endpoint="/v1/responses", completion_window="24h"
            )
        except openai.OpenAIError as error:
            raise AIError(f"The batch could not be submitted ({type(error).__name__}).") from error
        return batch.id

    async def collect[T: BaseModel](self, batch_id: str, schema: type[T]) -> dict[str, T] | None:
        try:
            batch = await self._client.batches.retrieve(batch_id)
            if batch.status in {"validating", "in_progress", "finalizing"}:
                return None
            if batch.output_file_id is None:
                return {}
            content = await self._client.files.content(batch.output_file_id)
        except openai.OpenAIError as error:
            raise AIError(f"The batch could not be read ({type(error).__name__}).") from error
        results: dict[str, T] = {}
        for line in content.text.splitlines():
            entry = json.loads(line)
            response = entry.get("response") or {}
            if response.get("status_code") != HTTPStatus.OK:
                continue
            try:
                results[entry["custom_id"]] = _validate(_output_text(response["body"]), schema)
            except AIError:
                continue
        return results


class GPTTranscriber:
    def __init__(self, client: AsyncOpenAI, model: str) -> None:
        self._client = client
        self._model = model

    async def transcribe(self, audio: bytes, filename: str) -> str:
        try:
            transcription = await self._client.audio.transcriptions.create(
                model=self._model, file=(filename, audio)
            )
        except openai.OpenAIError as error:
            raise AIError(
                f"The voice answer could not be transcribed ({type(error).__name__})."
            ) from error
        return transcription.text
