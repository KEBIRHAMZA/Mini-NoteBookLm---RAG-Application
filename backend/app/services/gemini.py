import httpx
from google import genai
from google.genai import types
from google.genai.errors import APIError

from app.core.config import get_settings


class GeminiServiceError(Exception):
    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class GeminiService:
    def __init__(self) -> None:
        settings = get_settings()
        if not settings.gemini_api_key:
            raise GeminiServiceError(
                "GEMINI_API_KEY is not configured. Set it in backend/.env."
            )

        self._client = genai.Client(api_key=settings.gemini_api_key)
        self._generation_model = settings.gemini_generation_model
        self._embedding_model = settings.gemini_embedding_model

    def generate_text(
        self,
        prompt: str,
        system_instruction: str | None = None,
    ) -> str:
        try:
            if system_instruction:
                response = self._client.models.generate_content(
                    model=self._generation_model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction
                    ),
                )
            else:
                response = self._client.models.generate_content(
                    model=self._generation_model,
                    contents=prompt,
                )
        except APIError as error:
            raise GeminiServiceError(
                f"Gemini generation failed: {error.message}",
                status_code=error.code,
            ) from error
        except httpx.TransportError as error:
            raise GeminiServiceError(
                "Unable to reach Gemini for text generation. "
                "Check the internet connection, DNS, proxy, and firewall."
            ) from error

        if not response.text:
            raise GeminiServiceError("Gemini returned an empty response.")
        return response.text

    def embed_text(self, text: str) -> list[float]:
        return self.embed_query(text)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        embeddings: list[list[float]] = []
        batch_size = 32
        for offset in range(0, len(texts), batch_size):
            embeddings.extend(
                self._embed_batch(
                    texts[offset : offset + batch_size],
                    task_type="RETRIEVAL_DOCUMENT",
                )
            )
        return embeddings

    def embed_query(self, text: str) -> list[float]:
        return self._embed_batch([text], task_type="RETRIEVAL_QUERY")[0]

    def _embed_batch(
        self,
        texts: list[str],
        task_type: str,
    ) -> list[list[float]]:
        try:
            response = self._client.models.embed_content(
                model=self._embedding_model,
                contents=texts,
                config=types.EmbedContentConfig(task_type=task_type),
            )
        except APIError as error:
            raise GeminiServiceError(
                f"Gemini embedding failed: {error.message}",
                status_code=error.code,
            ) from error
        except httpx.TransportError as error:
            raise GeminiServiceError(
                "Unable to reach Gemini for embeddings. "
                "Check the internet connection, DNS, proxy, and firewall."
            ) from error

        if not response.embeddings or any(
            not embedding.values for embedding in response.embeddings
        ):
            raise GeminiServiceError("Gemini returned an empty embedding.")
        if len(response.embeddings) != len(texts):
            raise GeminiServiceError(
                "Gemini returned a different number of embeddings than inputs."
            )
        return [list(embedding.values) for embedding in response.embeddings]
