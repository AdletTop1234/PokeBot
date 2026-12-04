from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)


def main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎲 Случайный покемон")],
            [KeyboardButton(text="🔍 Как пользоваться ботом?")],
            [KeyboardButton(text="✨ Mega Evolution")],
            [KeyboardButton(text="🌀 Gigantamax")],
        ],
        resize_keyboard=True,
        persistent=True,
    )


def pokemon_keyboard(
    current_id: int, has_audio: bool, max_pokemon_id: int = 1025
) -> InlineKeyboardMarkup:
    previous_id = current_id - 1 if current_id > 1 else max_pokemon_id
    next_id = current_id + 1 if current_id < max_pokemon_id else 1
    rows = []

    if has_audio:
        rows.append(
            [InlineKeyboardButton(
                text="🔊 Слушать голос", callback_data=f"cry:{current_id}"
            )]
        )
    rows.append(
        [
            InlineKeyboardButton(
                text="⬅️ Пред.", callback_data=f"poke:{previous_id}"
            ),
            InlineKeyboardButton(
                text="След. ➡️", callback_data=f"poke:{next_id}"
            ),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def special_species_keyboard(
    category: str, page: int, page_count: int
) -> InlineKeyboardMarkup | None:
    buttons = []
    if page > 0:
        buttons.append(
            InlineKeyboardButton(
                text="⬅️ Назад", callback_data=f"forms:{category}:{page - 1}"
            )
        )
    if page + 1 < page_count:
        buttons.append(
            InlineKeyboardButton(
                text="Вперёд ➡️", callback_data=f"forms:{category}:{page + 1}"
            )
        )
    if not buttons:
        return None
    return InlineKeyboardMarkup(inline_keyboard=[buttons])
