"""Ollama HTTP adapter for the provider-independent model boundary."""

import asyncio
import json
from dataclasses import dataclass, field
from typing import Protocol, cast
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from openscholar.llm.errors import (
    InvalidModelOutputError,
    ModelTimeoutError,
    ModelUnavailableError,
)
from openscholar.llm.protocol import OutputT
from openscholar.llm.types import ModelMetadata, ModelRequest, StructuredModelResponse

type JsonObject = dict[str, object]


class _JsonTransport(Protocol):
    """Small synchronous HTTP seam used inside the Ollama adapter."""

    def request_json(
        self,
        method: str,
        url: str,
        payload: JsonObject | None,
        timeout_seconds: float,
    ) -> JsonObject:
        """Send one JSON request and return a decoded JSON object."""

        ...


@dataclass(frozen=True, slots=True)
class _UrllibJsonTransport:
    """Standard-library JSON transport, run in a worker thread by the adapter."""

    def request_json(
        self,
        method: str,
        url: str,
        payload: JsonObject | None,
        timeout_seconds: float,
    ) -> JsonObject:
        encoded_payload = (
            json.dumps(payload, separators=(",", ":")).encode() if payload else None
        )
        request = Request(
            url,
            data=encoded_payload,
            headers={"Content-Type": "application/json"},
            method=method,
        )

        try:
            with urlopen(request, timeout=timeout_seconds) as response:
                response_body = response.read()
        except HTTPError as exc:
            error_body = exc.read().decode(errors="replace")
            msg = f"Ollama returned HTTP {exc.code}: {error_body}"
            raise ConnectionError(msg) from exc
        except URLError as exc:
            if isinstance(exc.reason, TimeoutError):
                msg = f"Ollama did not respond within {timeout_seconds:g} seconds"
                raise TimeoutError(msg) from exc
            msg = f"Could not connect to Ollama: {exc.reason}"
            raise ConnectionError(msg) from exc
        except TimeoutError as exc:
            msg = f"Ollama did not respond within {timeout_seconds:g} seconds"
            raise TimeoutError(msg) from exc

        decoded = json.loads(response_body)
        if not isinstance(decoded, dict):
            msg = "Ollama response was not a JSON object"
            raise ValueError(msg)
        return cast(JsonObject, decoded)


class _OllamaMessage(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)

    content: str


class _OllamaChatResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)

    model: str = Field(min_length=1)
    message: _OllamaMessage
    total_duration: int | None = Field(default=None, ge=0)
    load_duration: int | None = Field(default=None, ge=0)
    prompt_eval_count: int | None = Field(default=None, ge=0)
    eval_count: int | None = Field(default=None, ge=0)
    eval_duration: int | None = Field(default=None, ge=0)


@dataclass(slots=True)
class OllamaLanguageModel:
    """Generate validated structured output through Ollama's local HTTP API."""

    base_url: str
    model: str
    context_window: int
    max_output_tokens: int = 2_048
    thinking: bool = False
    timeout_seconds: float = 180.0
    transport: _JsonTransport = field(default_factory=_UrllibJsonTransport)

    def __post_init__(self) -> None:
        self.base_url = self.base_url.rstrip("/")
        if not self.base_url:
            msg = "Ollama base URL must not be empty"
            raise ValueError(msg)
        if not self.model:
            msg = "Ollama model must not be empty"
            raise ValueError(msg)
        if self.context_window < 2_048:
            msg = "Ollama context window must be at least 2048"
            raise ValueError(msg)
        if self.max_output_tokens <= 0:
            msg = "Ollama maximum output tokens must be greater than zero"
            raise ValueError(msg)
        if self.timeout_seconds <= 0:
            msg = "Ollama timeout must be greater than zero"
            raise ValueError(msg)

    async def _request_json(
        self,
        method: str,
        path: str,
        payload: JsonObject | None = None,
    ) -> JsonObject:
        try:
            return await asyncio.wait_for(
                asyncio.to_thread(
                    self.transport.request_json,
                    method,
                    f"{self.base_url}{path}",
                    payload,
                    self.timeout_seconds,
                ),
                timeout=self.timeout_seconds,
            )
        except TimeoutError as exc:
            msg = f"Ollama call exceeded the {self.timeout_seconds:g}-second timeout"
            raise ModelTimeoutError(msg) from exc
        except (ConnectionError, OSError) as exc:
            msg = f"Ollama or model {self.model!r} is unavailable"
            raise ModelUnavailableError(msg) from exc
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
            msg = "Ollama returned an invalid JSON response"
            raise InvalidModelOutputError(msg) from exc

    async def _model_digest(self) -> str:
        tags_response = await self._request_json("GET", "/api/tags")
        models = tags_response.get("models")
        if not isinstance(models, list):
            msg = "Ollama model list did not contain a models array"
            raise InvalidModelOutputError(msg)

        for candidate in models:
            if not isinstance(candidate, dict):
                continue
            candidate_name = candidate.get("name") or candidate.get("model")
            digest = candidate.get("digest")
            if candidate_name == self.model and isinstance(digest, str) and digest:
                return digest

        msg = (
            f"Ollama is reachable, but model {self.model!r} is not installed. "
            f"Run: ollama pull {self.model}"
        )
        raise ModelUnavailableError(msg)

    async def generate_structured(
        self,
        request: ModelRequest,
        output_schema: type[OutputT],
    ) -> StructuredModelResponse[OutputT]:
        """Ask Ollama for schema-constrained JSON and validate it locally."""

        digest = await self._model_digest()
        payload: JsonObject = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": request.system_prompt},
                {"role": "user", "content": request.user_prompt},
            ],
            "stream": False,
            "think": self.thinking,
            "format": output_schema.model_json_schema(),
            "options": {
                "num_ctx": self.context_window,
                "num_predict": self.max_output_tokens,
                "temperature": 0,
            },
        }
        raw_response = await self._request_json("POST", "/api/chat", payload)

        try:
            response = _OllamaChatResponse.model_validate(raw_response)
            output = output_schema.model_validate_json(response.message.content)
        except ValidationError as exc:
            msg = "Ollama output did not match the requested schema"
            raise InvalidModelOutputError(msg) from exc

        return StructuredModelResponse[OutputT](
            output=output,
            metadata=ModelMetadata(
                provider="ollama",
                model=response.model,
                digest=digest,
                context_window=self.context_window,
                max_output_tokens=self.max_output_tokens,
                thinking_enabled=self.thinking,
                temperature=0,
                timeout_seconds=self.timeout_seconds,
                total_duration_ns=response.total_duration,
                load_duration_ns=response.load_duration,
                prompt_tokens=response.prompt_eval_count,
                completion_tokens=response.eval_count,
                completion_duration_ns=response.eval_duration,
            ),
        )
