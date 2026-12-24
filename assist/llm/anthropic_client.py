from __future__ import annotations

import os
import time
from typing import Any

import anthropic
from anthropic import Anthropic
from dotenv import load_dotenv

from assist.llm.base import LLMClient, LLMError, MissingApiKeyError

load_dotenv()

# Eccezioni del pacchetto ``anthropic`` sempre riconducibili a un problema
# transitorio (rate limit, sovraccarico, connessione): un retry ha senso
# a prescindere dallo status code. Definita a livello di modulo cosi' i
# test possono monkeypatchare direttamente questa tupla con eccezioni
# finte, senza dover costruire istanze reali di ``httpx.Response``.
RETRYABLE_EXCEPTIONS: tuple[type[BaseException], ...] = (
    anthropic.RateLimitError,
    anthropic.InternalServerError,
    anthropic.APIConnectionError,
)


# Motivi di stop per cui il testo ricevuto e' incompleto o assente.
_UNUSABLE_STOP_REASONS = {
    "max_tokens": "risposta troncata: limite di token raggiunto",
    "model_context_window_exceeded": "risposta troncata: contesto pieno",
    "refusal": "il modello ha rifiutato la richiesta",
}


def _is_retryable_error(exc: BaseException) -> bool:
    """Determina se un'eccezione giustifica un retry.

    Ritorna ``True`` per le eccezioni elencate in
    :data:`RETRYABLE_EXCEPTIONS` e per qualunque
    ``anthropic.APIStatusError`` (o sottoclasse, es. per errori 429/5xx/
    "overloaded" non gia' coperti sopra) con ``status_code >= 500``.
    Tutti gli altri errori (es. richieste malformate, 4xx diversi da
    429) non sono transitori e vanno propagati subito.
    """
    if isinstance(exc, RETRYABLE_EXCEPTIONS):
        return True

    status_code = getattr(exc, "status_code", None)

    if isinstance(exc, anthropic.APIStatusError) and status_code is not None:
        return status_code >= 500

    return False


class AnthropicClient(LLMClient):

    def __init__(
        self,
        model: str = "claude-sonnet-5-6",
        max_tokens: int = 16000,
        api_key: str | None = None,
        max_retries: int = 2,
    ) -> None:

        self.model = model
        self.max_tokens = max_tokens
        self.max_retries = max_retries

        self.api_key = (
            api_key
            or os.getenv("ANTHROPIC_API_KEY")
        )

        if not self.api_key:
            raise MissingApiKeyError(
                "ANTHROPIC_API_KEY is not set."
            )

        # I retry li gestisce questa classe: quelli dell'SDK si
        # sommerebbero, moltiplicando le attese.
        self.client = Anthropic(
            api_key=self.api_key,
            max_retries=0,
        )

    def complete(
        self,
        prompt: str,
        system: str = "",
    ) -> str:

        response = self._complete_with_retry(prompt, system.strip())

        problem = _UNUSABLE_STOP_REASONS.get(
            getattr(response, "stop_reason", None) or ""
        )

        if problem:
            raise LLMError(f"{self.model}: {problem}")

        return self._extract_text(
            response.content
        )

    def _complete_with_retry(
        self,
        prompt: str,
        system: str,
    ) -> Any:
        """Chiama il modello ritentando su errori transitori.

        Ritenta al massimo ``self.max_retries`` volte con attesa
        esponenziale (2s, poi 4s, ...) solo se l'errore e' riconducibile
        a rate limit, sovraccarico o problemi lato server (vedi
        :func:`_is_retryable_error`). Ogni altro errore viene propagato
        immediatamente senza attesa. Esaurito il budget di retry, viene
        propagata l'ultima eccezione incontrata.
        """
        request: dict[str, Any] = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }

        if system:
            request["system"] = system

        delay_seconds = 2.0
        attempt = 0

        while True:
            try:
                return self.client.messages.create(**request)
            except Exception as exc:
                if not _is_retryable_error(exc) or attempt >= self.max_retries:
                    raise

                time.sleep(delay_seconds)
                delay_seconds *= 2
                attempt += 1

    @staticmethod
    def _extract_text(
        content: list[Any],
    ) -> str:

        parts: list[str] = []

        for block in content:

            text = getattr(
                block,
                "text",
                None,
            )

            if text:
                parts.append(text)

        return "\n".join(parts).strip()
