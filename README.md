# PokéBot

A Telegram Pokédex bot built with Python, aiogram and PokéAPI. Users can search
for Pokémon by English name or Pokédex ID, browse previous/next entries, see
stats, types and evolution chains, request a random Pokémon, and listen to
available Pokémon cries.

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

## Project structure

```text
.
├── main.py                    # Application entry point
├── pokebot/
│   ├── config.py              # Token from settings.json; optional env settings
│   ├── api/pokeapi.py         # PokéAPI and cry HTTP requests
│   ├── models/pokemon.py      # Pokémon and evolution data models
│   ├── services/
│   │   └── pokemon_service.py # Search, random selection and cry use cases
│   └── bot/
│       ├── app.py             # Dependency wiring and polling lifecycle
│       ├── handlers.py        # Telegram commands, messages and callbacks
│       ├── keyboards.py       # Reply and inline keyboards
│       └── presentation.py    # Telegram Pokémon caption formatting
├── tests/                     # Offline unit tests
├── .env.example               # Optional non-secret settings template
├── settings.json              # Local-only token configuration (not committed)
└── pyproject.toml             # Dependencies and pytest configuration
```

The bot layer depends on services, services use the API client and models, and
the API layer contains all external HTTP communication. Services and models do
not depend on Telegram.
