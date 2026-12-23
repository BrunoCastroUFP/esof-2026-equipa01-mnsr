"""Módulo de configuração da aplicação a partir de variáveis de ambiente"""

import os
from dataclasses import dataclass

@dataclass(frozen=True)
class ConfiguracaoApp:
    """Representa as configurações carregadas do ambiente."""
    app_env: str
    llm_api_key: str | None
    llm_local_url: str
    llm_local_modelo: str | None = None


def carregar_configuracao() -> ConfiguracaoApp:
    """Lê as variáveis de ambiente num único ponto da aplicação."""
    return ConfiguracaoApp(
        app_env=os.getenv("APP_ENV", "development").strip().lower(),
        llm_api_key=os.getenv("LLM_API_KEY") or None,
        llm_local_url=os.getenv("LLM_LOCAL_URL", "http://localhost:8080"),
        # Sem modelo indicado, o assistente funciona sem LLM
        llm_local_modelo=os.getenv("LLM_LOCAL_MODELO") or None,
    )
