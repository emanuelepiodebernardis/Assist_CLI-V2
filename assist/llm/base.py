from abc import ABC, abstractmethod


class LLMError(RuntimeError):
    """Il modello non ha dato una risposta utilizzabile."""


class MissingApiKeyError(ValueError):
    """La chiave API del provider scelto non e' configurata."""


class LLMClient(ABC):
    @abstractmethod
    def complete(
        self,
        prompt: str,
        system: str = "",
    ) -> str:
        raise NotImplementedError