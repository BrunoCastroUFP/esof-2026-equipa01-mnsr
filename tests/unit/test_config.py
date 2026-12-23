"""Testes unitários para o módulo único de configuração."""

from src.config import carregar_configuracao


def test_carregar_configuracao_valores_por_omissao(monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("LLM_LOCAL_URL", raising=False)

    cfg = carregar_configuracao()
    assert cfg.app_env == "development"
    assert cfg.llm_api_key is None
    assert cfg.llm_local_url == "http://localhost:8080"


def test_carregar_configuracao_le_variaveis_ambiente(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("LLM_API_KEY", "chave-teste-123")
    monkeypatch.setenv("LLM_LOCAL_URL", "http://127.0.0.1:8080")

    cfg = carregar_configuracao()
    assert cfg.app_env == "production"
    assert cfg.llm_api_key == "chave-teste-123"
    assert cfg.llm_local_url == "http://127.0.0.1:8080"


def test_app_env_ignora_maiusculas_e_espacos(monkeypatch):
    monkeypatch.setenv("APP_ENV", " Production ")

    assert carregar_configuracao().app_env == "production"
