import logging

from aiogram import Bot, Dispatcher

from pokebot.api import PokeApiClient
from pokebot.bot.handlers import create_router
from pokebot.config import Settings
from pokebot.services import PokemonService


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    settings = Settings.load()
    bot = Bot(token=settings.telegram_bot_token)
    dispatcher = Dispatcher()

    async with PokeApiClient(
        base_url=settings.pokeapi_base_url,
        timeout=settings.http_timeout,
    ) as api:
        service = PokemonService(api, max_pokemon_id=settings.max_pokemon_id)
        dispatcher.include_router(
            create_router(service, bot, settings.max_pokemon_id)
        )
        try:
            await dispatcher.start_polling(bot)
        finally:
            await bot.session.close()
