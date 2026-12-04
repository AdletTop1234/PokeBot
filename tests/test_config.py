import pytest

from pokebot.config import Settings


def test_settings_loads_optional_values_from_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "must-not-be-used")
    monkeypatch.setenv("MAX_POKEMON_ID", "1200")
    monkeypatch.setenv("HTTP_TIMEOUT", "4.5")
    monkeypatch.setenv("POKEAPI_BASE_URL", "https://pokeapi.test/api/v2")
    config_path = tmp_path / "settings.json"
    config_path.write_text('{"token": "json-test-token"}', encoding="utf-8")

    settings = Settings.load(load_env_file=False, settings_path=config_path)

    assert settings.telegram_bot_token == "json-test-token"
    assert settings.max_pokemon_id == 1200
    assert settings.http_timeout == 4.5
    assert settings.pokeapi_base_url == "https://pokeapi.test/api/v2/"


def test_settings_file_supplies_token(
    monkeypatch, tmp_path
):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    config_path = tmp_path / "settings.json"
    config_path.write_text('{"token": "local-test-token"}', encoding="utf-8")

    settings = Settings.load(load_env_file=False, settings_path=config_path)

    assert settings.telegram_bot_token == "local-test-token"


def test_missing_token_is_an_explicit_configuration_error(monkeypatch, tmp_path):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)

    with pytest.raises(ValueError, match="settings.json"):
        Settings.load(
            load_env_file=False, settings_path=tmp_path / "missing-settings.json"
        )
