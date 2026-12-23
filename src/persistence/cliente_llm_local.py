"""Cliente HTTP de um LLM local com a API compatível com a da OpenAI (llama.cpp, Ollama)."""

import json
import urllib.request

from src.business.cliente_llm import TIMEOUT_LLM_SEGUNDOS

MAX_TOKENS = 200
MAX_BYTES_RESPOSTA = 100_000


class ClienteLLMLocal:
    def __init__(self, url_base: str, modelo: str, timeout: float = TIMEOUT_LLM_SEGUNDOS):
        # O urllib também abre file://: só se aceita o que é mesmo um servidor
        if not url_base.startswith(("http://", "https://")):
            raise ValueError("LLM_LOCAL_URL tem de começar por http:// ou https://")
        self._url = f"{url_base.rstrip('/')}/v1/chat/completions"
        self._modelo = modelo
        self._timeout = timeout

    def gerar(self, sistema: str, utilizador: str) -> str:
        pedido = urllib.request.Request(
            self._url,
            data=json.dumps(
                {
                    "model": self._modelo,
                    "messages": [
                        {"role": "system", "content": sistema},
                        {"role": "user", "content": utilizador},
                    ],
                    "temperature": 0,
                    "max_tokens": MAX_TOKENS,
                }
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(pedido, timeout=self._timeout) as resposta:
            corpo = json.loads(resposta.read(MAX_BYTES_RESPOSTA))
        return corpo["choices"][0]["message"]["content"]
