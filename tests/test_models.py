from pokebot.models import EvolutionStage, LegendaryPokemon, Pokemon


def test_pokemon_parses_api_fields(pokemon):
    assert pokemon.id == 25
    assert pokemon.name == "PIKACHU"
    assert pokemon.image_url == "https://img/pikachu.png"
    assert pokemon.types == ["Electric"]
    assert pokemon.height == 0.4
    assert pokemon.weight == 6.0
    assert pokemon.abilities == ["Static", "Lightning Rod (Скрытая)"]
    assert pokemon.stats == {"Sp.Atk": 50, "Speed": 90}
    assert pokemon.description == "Stores energy in its cheeks."
    assert pokemon.audio_url == "https://audio/pikachu.ogg"
    assert pokemon.evolution_chain == [EvolutionStage("Pichu", ["electric"])]


def test_missing_optional_api_fields_have_safe_defaults(basic_data, species_data):
    basic_data.pop("sprites")
    basic_data.pop("cries")
    basic_data.pop("base_experience")
    species_data["habitat"] = None
    species_data["flavor_text_entries"] = []

    pokemon = Pokemon.from_api_data(basic_data, species_data, [])

    assert pokemon.image_url is None
    assert pokemon.audio_url is None
    assert pokemon.base_exp == "Unknown"
    assert pokemon.habitat == "Unknown"
    assert pokemon.description == "Description is not found"


def test_legendary_pokemon_keeps_legendary_highlight(basic_data, species_data):
    species_data["is_legendary"] = True

    pokemon = Pokemon.from_api_data(basic_data, species_data, [])

    assert isinstance(pokemon, LegendaryPokemon)
    assert "LEGENDARY" in pokemon.display_description
