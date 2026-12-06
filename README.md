# PokeBot

Copyright (c) 2026 Adilet Zhakubay. All rights reserved.

This project is proprietary software.
No permission is granted to copy, modify, distribute,
or use this software without prior written permission
from the author.

---

A Telegram Pokédex bot built with Python, aiogram and PokéAPI. Users can search
for Pokémon by English name or Pokédex ID, browse previous/next entries, see
height, weight, types and evolution chains, request a random Pokémon, listen to
available Pokémon cries, and check Mega Evolution and Gigantamax forms.

## Requirements

- Python 3.10 or newer
- A Telegram bot token from [@BotFather](https://t.me/BotFather)

## Installation

From the project directory, create and activate a virtual environment:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the application and test dependencies:

```powershell
py -3 -m pip install -e ".[dev]"
```

## Configuration

The Telegram bot token is read **only** from `settings.json` in the project
directory:

```json
{
  "token": "YOUR_TELEGRAM_BOT_TOKEN"
}
```

`settings.json` is ignored by Git and should not be committed. The
`TELEGRAM_BOT_TOKEN` environment variable and `.env` do not set or override
the bot token.

Optional settings (`POKEAPI_BASE_URL`, `MAX_POKEMON_ID`, and `HTTP_TIMEOUT`)
can be supplied through environment variables or `.env`; their defaults are
shown in `.env.example`.

## Run

Run from the project directory with a token configured as described above:

```powershell
py -3 main.py
```

The terminal should show `INFO:aiogram.dispatcher:Start polling` once the bot
connects. Press **Ctrl+C** to stop it; aiogram logs `Polling stopped` on a
graceful shutdown. If startup reports a configuration error, check that
`settings.json` exists in the project directory and has a non-empty `token`
string.

## Test

Run the complete offline test suite with:

```powershell
py -3 -m pytest
```

Tests use mocked HTTP transports and do not need a Telegram token or internet
access.

## Mega Evolution and Gigantamax catalog

The bot reads a bundled local snapshot of official PokéAPI form data. It does
not download catalog data on every launch. To refresh the snapshot when you
want, run:

```powershell
py -3 -m pokebot.update_special_forms
```

The command downloads the official CSV files, validates the English names and
species links, then atomically replaces `pokebot/data/special_forms.json`.
Commit the refreshed JSON with your code so a fresh clone can use the lists
without running the updater. Updating the catalog does not require a Telegram
token.

The lists show each special form's English name and PokéAPI identifier. Either
can be entered in chat (for example, `Gigantamax Charizard` or
`charizard-gmax`) to load that form's artwork, types and abilities. PokéAPI
provides the species description rather than a separate prose description for
each special form, so the card labels that text as the species description.

## Project structure

```text
.
├── main.py                    # Application entry point
├── pokebot/
│   ├── config.py              # Token from settings.json; optional env settings
│   ├── api/
│   │   ├── pokeapi.py         # Pokémon and cry HTTP requests
│   │   └── form_catalog.py    # Downloads and parses official PokéAPI CSV data
│   ├── models/
│   │   ├── pokemon.py         # Pokémon and evolution data models
│   │   └── special_forms.py   # Mega/Gigantamax models and catalog snapshot
│   ├── services/
│   │   └── pokemon_service.py # Search, forms, lists, pagination and cry use cases
│   ├── bot/
│       ├── app.py             # Dependency wiring and polling lifecycle
│       ├── handlers.py        # Telegram commands, messages and callbacks
│       ├── keyboards.py       # Reply and inline keyboards
│       └── presentation.py    # Telegram Pokémon caption formatting
│   ├── data/
│   │   └── special_forms.json # Bundled special-form catalog snapshot
│   └── update_special_forms.py # Manual catalog refresh command
├── tests/                     # Offline unit tests
├── .env.example               # Optional non-secret settings template
├── settings.json              # Local-only token configuration (not committed)
└── pyproject.toml             # Dependencies and pytest configuration
```

The bot layer depends on services, services use the API client and models, and
the API layer contains all external HTTP communication. Services and models do
not depend on Telegram.
