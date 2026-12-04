import json
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    telegram_bot_token: str
    pokeapi_base_url: str = "https://pokeapi.co/api/v2/"
    max_pokemon_id: int = 1025
    http_timeout: float = 15.0

    @classmethod
    def load(
        cls,
        *,
        load_env_file: bool = True,
        settings_path: Path | None = None,
    ) -> "Settings":
        if load_env_file:
            load_dotenv()

        config_path = settings_path if settings_path is not None else Path("settings.json")
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise ValueError(f"Required config file {config_path} was not found.") from exc
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"Could not read {config_path}.") from exc

        if not isinstance(config, dict):
            raise ValueError(f"{config_path} must contain a JSON object.")
        token_value = config.get("token")
        if not isinstance(token_value, str) or not token_value.strip():
            raise ValueError(
                f'{config_path} must contain a non-empty "token" string.'
            )
        token = token_value.strip()

        try:
            max_pokemon_id = int(os.getenv("MAX_POKEMON_ID", "1025"))
            http_timeout = float(os.getenv("HTTP_TIMEOUT", "15"))
        except ValueError as exc:
            raise ValueError("MAX_POKEMON_ID and HTTP_TIMEOUT must be numbers.") from exc

        if max_pokemon_id < 1:
            raise ValueError("MAX_POKEMON_ID must be greater than zero.")
        if http_timeout <= 0:
            raise ValueError("HTTP_TIMEOUT must be greater than zero.")

        return cls(
            telegram_bot_token=token,
            pokeapi_base_url=os.getenv(
                "POKEAPI_BASE_URL", "https://pokeapi.co/api/v2/"
            ).rstrip("/")
            + "/",
            max_pokemon_id=max_pokemon_id,
            http_timeout=http_timeout,
        )
