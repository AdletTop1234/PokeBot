import pytest

from pokebot.models import EvolutionStage, Pokemon


@pytest.fixture
def basic_data():
    return {
        "id": 25,
        "name": "pikachu",
        "sprites": {
            "other": {"official-artwork": {"front_default": "https://img/pikachu.png"}}
        },
        "species": {
            "name": "pikachu",
            "url": "https://pokeapi.test/api/v2/pokemon-species/25",
        },
        "types": [{"type": {"name": "electric"}}],
        "height": 4,
        "weight": 60,
        "base_experience": 112,
        "abilities": [
            {"ability": {"name": "static"}, "is_hidden": False},
            {"ability": {"name": "lightning-rod"}, "is_hidden": True},
        ],
        "stats": [
            {"stat": {"name": "special-attack"}, "base_stat": 50},
            {"stat": {"name": "speed"}, "base_stat": 90},
        ],
        "cries": {"latest": "https://audio/pikachu.ogg"},
    }


@pytest.fixture
def species_data():
    return {
        "is_legendary": False,
        "habitat": {"name": "forest"},
        "flavor_text_entries": [
            {
                "language": {"name": "ja"},
                "flavor_text": "Japanese description",
            },
            {
                "language": {"name": "en"},
                "flavor_text": "Stores\nenergy\f in its cheeks.",
            },
        ],
        "evolution_chain": {"url": "https://pokeapi.test/api/v2/evolution-chain/10"},
    }


@pytest.fixture
def pokemon(basic_data, species_data):
    return Pokemon.from_api_data(
        basic_data, species_data, [EvolutionStage("Pichu", ["electric"])]
    )
