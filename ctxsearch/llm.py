"""Lightweight standard-library client for Ollama's chat API."""
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class OllamaClient:
    def __init__(self, base_url: str, model: str, timeout: float = 30.0):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.0,
        num_predict: int = 256,
    ) -> str:
        body = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": num_predict,
            },
        }
        request = Request(
            f"{self.base_url}/api/chat",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                status = getattr(response, "status", None)
                if status is None:
                    status = response.getcode()
                if status != 200:
                    raise RuntimeError(f"Ollama returned HTTP status {status}")
                data = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            raise RuntimeError(f"Ollama returned HTTP status {exc.code}") from exc
        except TimeoutError as exc:
            raise RuntimeError("Ollama request timed out") from exc
        except URLError as exc:
            if isinstance(exc.reason, TimeoutError):
                raise RuntimeError("Ollama request timed out") from exc
            raise RuntimeError(f"Ollama is unreachable: {exc.reason}") from exc
        except OSError as exc:
            raise RuntimeError(f"Ollama is unreachable: {exc}") from exc
        except json.JSONDecodeError as exc:
            raise RuntimeError("Ollama returned invalid JSON") from exc

        try:
            content = data["message"]["content"]
            if not isinstance(content, str):
                raise TypeError
            return content.strip()
        except (KeyError, TypeError):
            raise RuntimeError("Ollama returned an invalid chat response") from None

    def is_healthy(self) -> bool:
        request = Request(f"{self.base_url}/api/tags", method="GET")
        try:
            with urlopen(request, timeout=2.0) as response:
                status = getattr(response, "status", None)
                if status is None:
                    status = response.getcode()
                return status == 200
        except (HTTPError, URLError, TimeoutError, OSError, ValueError):
            return False
