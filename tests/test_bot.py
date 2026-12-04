import asyncio
from unittest.mock import patch

from aiogram import Bot

from pokebot.bot.app import main as app_main
from pokebot.bot.handlers import create_router
from pokebot.bot.keyboards import main_menu, pokemon_keyboard
from pokebot.bot.presentation import build_pokemon_caption
from pokebot.config import Settings
from pokebot.models import SpecialFormsCatalog


class UnusedService:
    pass


class FakeSession:
    def __init__(self):
        self.closed = False

    async def close(self):
        self.closed = True


class FakeBot:
    def __init__(self):
        self.session = FakeSession()


class FakeApi:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        return None


class FakeDispatcher:
    def __init__(self):
        self.router = None
        self.polled_with = None

    def include_router(self, router):
        self.router = router

    async def start_polling(self, bot):
        self.polled_with = bot


def test_navigation_keyboard_wraps_at_pokedex_boundaries():
    first = pokemon_keyboard(1, has_audio=True, max_pokemon_id=1025)
    last = pokemon_keyboard(1025, has_audio=False, max_pokemon_id=1025)

    assert first.inline_keyboard[0][0].callback_data == "cry:1"
    assert [button.callback_data for button in first.inline_keyboard[1]] == [
        "poke:1025",
        "poke:2",
    ]
    assert [button.callback_data for button in last.inline_keyboard[0]] == [
        "poke:1024",
        "poke:1",
    ]


def test_main_menu_and_pokemon_caption(pokemon):
    menu = main_menu()
    caption = build_pokemon_caption(pokemon)

    assert menu.keyboard[0][0].text == "🎲 Random Pokémon"
    assert menu.keyboard[2][0].text == "✨ Mega Evolution"
    assert menu.keyboard[3][0].text == "🌀 Gigantamax"
    assert "PIKACHU" in caption
    assert "Electric" in caption
    assert "Height" in caption and "Weight" in caption
    assert "Pichu (Electric)" in caption


def test_router_registers_message_and_callback_handlers():
    bot = Bot(token="123456:TEST_TOKEN")
    try:
        router = create_router(UnusedService(), bot, max_pokemon_id=1025)
        assert len(router.message.handlers) == 7
        assert len(router.callback_query.handlers) == 3
    finally:
        import asyncio

        asyncio.run(bot.session.close())


def test_application_wires_components_and_closes_bot_session():
    settings = Settings(telegram_bot_token="123456:TEST_TOKEN")
    bot = FakeBot()
    api = FakeApi()
    dispatcher = FakeDispatcher()

    with (
        patch("pokebot.bot.app.Settings.load", return_value=settings),
        patch(
            "pokebot.bot.app.SpecialFormsCatalog.from_json",
            return_value=SpecialFormsCatalog(),
        ),
        patch("pokebot.bot.app.Bot", return_value=bot),
        patch("pokebot.bot.app.PokeApiClient", return_value=api),
        patch("pokebot.bot.app.Dispatcher", return_value=dispatcher),
    ):
        asyncio.run(app_main())

    assert dispatcher.router is not None
    assert dispatcher.polled_with is bot
    assert bot.session.closed
