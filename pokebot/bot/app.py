import logging
from pathlib import Path

from aiogram import Bot, Dispatcher

from pokebot.api import PokeApiClient
from pokebot.bot.handlers import create_router
from pokebot.config import Settings
from pokebot.models import SpecialFormsCatalog
from pokebot.services import PokemonService


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    settings = Settings.load()
    catalog_path = Path(__file__).resolve().parents[1] / "data" / "special_forms.json"
    catalog = SpecialFormsCatalog.from_json(catalog_path)
    bot = Bot(token=settings.telegram_bot_token)
    dispatcher = Dispatcher()

    async with PokeApiClient(
        base_url=settings.pokeapi_base_url,
        timeout=settings.http_timeout,
    ) as api:
        service = PokemonService(
            api,
            max_pokemon_id=settings.max_pokemon_id,
            catalog=catalog,
        )
        dispatcher.include_router(
            create_router(service, bot, settings.max_pokemon_id)
        )
        try:
            await dispatcher.start_polling(bot)
        finally:
            await bot.session.close()
