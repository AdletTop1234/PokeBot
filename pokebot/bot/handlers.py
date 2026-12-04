import logging
from typing import Literal

from aiogram import Bot, F, Router, types
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command
from aiogram.types import BufferedInputFile, InputMediaPhoto

from pokebot.bot.keyboards import (
    main_menu,
    pokemon_keyboard,
    special_species_keyboard,
)
from pokebot.bot.presentation import (
    build_pokemon_caption,
    build_special_species_page,
)
from pokebot.models import Pokemon
from pokebot.services import PokemonService, PokemonServiceError, SpeciesPage

logger = logging.getLogger(__name__)


def create_router(service: PokemonService, bot: Bot, max_pokemon_id: int) -> Router:
    router = Router()

    async def send_pokemon(message: types.Message, pokemon: Pokemon | None) -> None:
        if pokemon is None:
            await message.answer("❌ Pokémon not found.")
            return
        if not pokemon.image_url:
            await message.answer("❌ No image available for this Pokémon.")
            return

        await bot.send_chat_action(message.chat.id, "upload_photo")
        keyboard = (
            pokemon_keyboard(
                pokemon.id, bool(pokemon.audio_url), max_pokemon_id
            )
            if pokemon.special_form is None
            else None
        )
        await message.answer_photo(
            photo=pokemon.image_url,
            caption=build_pokemon_caption(pokemon),
            parse_mode="Markdown",
            reply_markup=keyboard,
        )

    def get_species_page(category: Literal["mega", "gmax"], page: int) -> SpeciesPage:
        if category == "mega":
            return service.list_mega_species(page)
        return service.list_gigantamax_species(page)

    async def send_special_species_page(
        message: types.Message, category: str, page_number: int = 0
    ) -> None:
        page = get_species_page(category, page_number)
        await message.answer(
            build_special_species_page(category, page),
            reply_markup=special_species_keyboard(
                category, page.page, page.page_count
            ),
        )

    @router.message(Command("start"))
    async def start(message: types.Message) -> None:
        await message.answer(
            "Hello! I'm PokéBot ⚡\n\n"
            "Just send me the name of any Pokémon in English "
            "(e.g., *Pikachu*, *Charizard*, *Mewtwo*), "
            "and I'll find all the information about it!\n\n"
            "Or press the button below to test your luck.",
            reply_markup=main_menu(),
            parse_mode="Markdown",
        )

    @router.message(F.text == "🎲 Random Pokémon")
    @router.message(Command("random"))
    async def random_pokemon(message: types.Message) -> None:
        try:
            pokemon = await service.random_pokemon()
            await send_pokemon(message, pokemon)
        except PokemonServiceError:
            logger.exception("Could not load a random Pokémon.")
            await message.answer("❌ Error occurred while fetching data.")

    @router.message(F.text == "🔍 How to use the bot?")
    async def help_message(message: types.Message) -> None:
        await message.answer(
            "📖 **Help**\n\n"
            "1️⃣ **Search by name:** Send the name of a Pokémon (e.g., `Eevee`).\n"
            "2️⃣ **Search by ID:** Send the Pokédex number (e.g., `133`).\n"
            "3️⃣ **Navigation:** Use the ⬅️ and ➡️ buttons under the image "
            "to browse the Pokédex!\n\n"
            "⚠️ _Names must be entered in English._",
            parse_mode="Markdown",
        )

    @router.message(F.text == "✨ Mega Evolution")
    async def mega_evolution_list(message: types.Message) -> None:
        await send_special_species_page(message, "mega")

    @router.message(F.text == "🌀 Gigantamax")
    async def gigantamax_list(message: types.Message) -> None:
        await send_special_species_page(message, "gmax")

    @router.message(F.text)
    async def search_pokemon(message: types.Message) -> None:
        try:
            pokemon = await service.find_pokemon(message.text)
            await send_pokemon(message, pokemon)
        except PokemonServiceError:
            logger.exception("Could not search for Pokémon.")
            await message.answer("❌ Error occurred while fetching data.")

    @router.callback_query(F.data.regexp(r"^poke:\d+$"))
    async def navigate_pokemon(callback: types.CallbackQuery) -> None:
        target_id = int(callback.data.split(":", maxsplit=1)[1])
        try:
            pokemon = await service.find_pokemon(target_id)
            if pokemon is None:
                await callback.answer("❌ Error.", show_alert=True)
                return
            if not pokemon.image_url:
                await callback.answer("❌ No image available.", show_alert=True)
                return
            await callback.message.edit_media(
                media=InputMediaPhoto(
                    media=pokemon.image_url,
                    caption=build_pokemon_caption(pokemon),
                    parse_mode="Markdown",
                ),
                reply_markup=pokemon_keyboard(
                    pokemon.id, bool(pokemon.audio_url), max_pokemon_id
                ),
            )
            await callback.answer()
        except PokemonServiceError:
            logger.exception("Could not navigate to Pokémon %s.", target_id)
            await callback.answer("❌ Error occurred while fetching data.", show_alert=True)

    @router.callback_query(F.data.regexp(r"^forms:(mega|gmax):\d+$"))
    async def navigate_special_species(callback: types.CallbackQuery) -> None:
        _, category, page_value = callback.data.split(":", maxsplit=2)
        page = get_species_page(category, int(page_value))
        await callback.message.edit_text(
            build_special_species_page(category, page),
            reply_markup=special_species_keyboard(
                category, page.page, page.page_count
            ),
        )
        await callback.answer()

    @router.callback_query(F.data.regexp(r"^cry:\d+$"))
    async def send_pokemon_cry(callback: types.CallbackQuery) -> None:
        target_id = int(callback.data.split(":", maxsplit=1)[1])
        try:
            pokemon = await service.find_pokemon(target_id)
            if pokemon is None:
                await callback.answer("❌ Pokémon not found.", show_alert=True)
                return
            audio_bytes = await service.download_cry(pokemon)
            if audio_bytes is None:
                await callback.answer("❌ Sound not found.", show_alert=True)
                return
            await callback.answer("🎙 Loading voice...")
            await bot.send_voice(
                chat_id=callback.message.chat.id,
                voice=BufferedInputFile(audio_bytes, filename="voice.ogg"),
                caption=f"🗣 Voice of **{pokemon.name}**",
                parse_mode="Markdown",
            )
        except (PokemonServiceError, TelegramAPIError):
            logger.exception("Could not send Pokémon cry for ID %s.", target_id)
            await callback.message.answer(
                "❌ Failed to send Pokémon cry."
            )

    return router
