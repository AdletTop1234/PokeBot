import asyncio
import csv
import io

import httpx
import pytest

from pokebot.api import FormCatalogUpdateError, PokeApiFormCatalogSource
from pokebot.bot.keyboards import special_species_keyboard
from pokebot.bot.presentation import (
    build_pokemon_caption,
    build_special_species_page,
)
from pokebot.models import (
    GigantamaxPokemon,
    MegaPokemon,
    PokemonSpecies,
    SpecialFormsCatalog,
)
from pokebot.services import PokemonService


def _form_catalog() -> SpecialFormsCatalog:
    return SpecialFormsCatalog(
        mega_forms=(
            MegaPokemon(
                "charizard", "Charizard", "charizard-mega-x", "Mega Charizard X"
            ),
            MegaPokemon(
                "charizard", "Charizard", "charizard-mega-y", "Mega Charizard Y"
            ),
            MegaPokemon("absol", "Absol", "absol-mega", "Mega Absol"),
        ),
        gigantamax_forms=(
            GigantamaxPokemon(
                "charizard", "Charizard", "charizard-gmax", "Gigantamax Charizard"
            ),
        ),
    )


def test_special_form_models_and_catalog_round_trip():
    catalog = _form_catalog()

    restored = SpecialFormsCatalog.from_dict(catalog.to_dict())

    assert restored.mega_forms == catalog.mega_forms
    assert restored.gigantamax_forms == catalog.gigantamax_forms
    assert isinstance(restored.mega_forms[0], MegaPokemon)
    assert isinstance(restored.gigantamax_forms[0], GigantamaxPokemon)
    assert [species.identifier for species in restored.species_for_mega()] == [
        "absol",
        "charizard",
    ]
    assert restored.forms_for_species("charizard") == (
        catalog.mega_forms[:2],
        catalog.gigantamax_forms,
    )
    assert restored.forms_for_species("pikachu") == ((), ())
    assert restored.find_special_form("  Gigantamax Charizard ") == (
        restored.gigantamax_forms[0]
    )
    assert restored.find_special_form("charizard-gmax") == (
        restored.gigantamax_forms[0]
    )
    assert restored.find_special_form("not a form") is None


def test_catalog_rejects_incomplete_form_entries():
    with pytest.raises(ValueError, match="missing required fields"):
        SpecialFormsCatalog.from_dict(
            {
                "schema_version": 1,
                "mega_forms": [{"species_identifier": "charizard"}],
                "gigantamax_forms": [],
            }
        )


def test_service_attaches_both_special_form_types_to_search_result(pokemon):
    class FakeApi:
        async def get_pokemon(self, name_or_id):
            return pokemon

    catalog = SpecialFormsCatalog(
        mega_forms=(
            MegaPokemon(
                "pikachu", "Pikachu", "pikachu-mega", "Mega Pikachu"
            ),
        ),
        gigantamax_forms=(
            GigantamaxPokemon(
                "pikachu", "Pikachu", "pikachu-gmax", "Gigantamax Pikachu"
            ),
        ),
    )

    result = asyncio.run(
        PokemonService(FakeApi(), catalog=catalog).find_pokemon("pikachu")
    )

    assert result is pokemon
    assert [form.display_name for form in result.mega_forms] == ["Mega Pikachu"]
    assert [form.display_name for form in result.gigantamax_forms] == [
        "Gigantamax Pikachu"
    ]


def test_service_resolves_special_form_name_to_its_api_record(pokemon):
    class FakeApi:
        def __init__(self):
            self.requested = []

        async def get_pokemon(self, name_or_id):
            self.requested.append(name_or_id)
            return pokemon

    pokemon.species_identifier = "charizard"
    pokemon.image_url = "https://img/charizard-gmax.png"
    pokemon.types = ["Fire", "Flying"]
    pokemon.abilities = ["Blaze", "Solar Power"]
    api = FakeApi()
    catalog = _form_catalog()
    service = PokemonService(api, catalog=catalog)

    result = asyncio.run(service.find_pokemon(" Gigantamax Charizard "))

    assert api.requested == ["charizard-gmax"]
    assert result is pokemon
    assert result.special_form == catalog.gigantamax_forms[0]
    assert result.image_url == "https://img/charizard-gmax.png"
    assert result.types == ["Fire", "Flying"]
    assert result.abilities == ["Blaze", "Solar Power"]
    assert [form.display_name for form in result.mega_forms] == [
        "Mega Charizard X",
        "Mega Charizard Y",
    ]


def test_service_lists_and_paginates_mega_and_gigantamax_species():
    class FakeApi:
        pass

    service = PokemonService(FakeApi(), catalog=_form_catalog(), page_size=1)

    first_mega_page = service.list_mega_species()
    second_mega_page = service.list_mega_species(1)
    last_mega_page = service.list_mega_species(100)
    gigantamax_page = service.list_gigantamax_species()

    assert first_mega_page.species == (PokemonSpecies("absol", "Absol"),)
    assert (first_mega_page.page, first_mega_page.page_count) == (0, 2)
    assert [form.display_name for form in first_mega_page.forms] == ["Mega Absol"]
    assert second_mega_page.species == (PokemonSpecies("charizard", "Charizard"),)
    assert [form.display_name for form in second_mega_page.forms] == [
        "Mega Charizard X",
        "Mega Charizard Y",
    ]
    assert last_mega_page.page == 1
    assert gigantamax_page.species == (PokemonSpecies("charizard", "Charizard"),)
    assert [form.display_name for form in gigantamax_page.forms] == [
        "Gigantamax Charizard"
    ]


def test_special_species_keyboard_has_correct_page_controls():
    first = special_species_keyboard("mega", page=0, page_count=3)
    middle = special_species_keyboard("mega", page=1, page_count=3)
    last = special_species_keyboard("mega", page=2, page_count=3)
    only_page = special_species_keyboard("gmax", page=0, page_count=1)

    assert [button.callback_data for button in first.inline_keyboard[0]] == [
        "forms:mega:1"
    ]
    assert [button.callback_data for button in middle.inline_keyboard[0]] == [
        "forms:mega:0",
        "forms:mega:2",
    ]
    assert [button.callback_data for button in last.inline_keyboard[0]] == [
        "forms:mega:1"
    ]
    assert only_page is None


def test_pokemon_caption_shows_both_available_forms_and_missing_forms(pokemon):
    caption = build_pokemon_caption(pokemon)
    assert caption.count("Not available") == 2

    pokemon.mega_forms = list(_form_catalog().mega_forms[:2])
    pokemon.gigantamax_forms = list(_form_catalog().gigantamax_forms)
    caption = build_pokemon_caption(pokemon)

    assert "Mega Evolution" in caption
    assert "Available\n• Mega Charizard X\n• Mega Charizard Y" in caption
    assert "Gigantamax Charizard" in caption


def test_special_form_caption_uses_form_name_and_identifies_species_description(
    pokemon,
):
    pokemon.special_form = _form_catalog().gigantamax_forms[0]

    caption = build_pokemon_caption(pokemon)

    assert "**Gigantamax Charizard**" in caption
    assert "**Species description:**" in caption


def test_special_species_page_shows_english_names_and_search_identifiers():
    page = PokemonService(api=object(), catalog=_form_catalog(), page_size=1).list_mega_species()

    text = build_special_species_page("mega", page)

    assert "Absol — search: absol" in text
    assert "Mega Absol — search: absol-mega" in text
    assert "page 1/2" in text


def test_gigantamax_list_includes_exact_search_identifier():
    page = PokemonService(api=object(), catalog=_form_catalog()).list_gigantamax_species()

    text = build_special_species_page("gmax", page)

    assert "Gigantamax Charizard — search: charizard-gmax" in text


def _make_csv(fieldnames, rows):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def _official_csv_fixture(include_gmax_name=True):
    return {
        "pokemon_forms.csv": _make_csv(
            ["id", "identifier", "form_identifier", "pokemon_id", "is_mega"],
            [
                {
                    "id": "10034",
                    "identifier": "charizard-mega-x",
                    "form_identifier": "mega-x",
                    "pokemon_id": "10034",
                    "is_mega": "1",
                },
                {
                    "id": "10035",
                    "identifier": "charizard-mega-y",
                    "form_identifier": "mega-y",
                    "pokemon_id": "10035",
                    "is_mega": "1",
                },
                {
                    "id": "10196",
                    "identifier": "charizard-gmax",
                    "form_identifier": "gmax",
                    "pokemon_id": "10196",
                    "is_mega": "0",
                },
                {
                    "id": "154",
                    "identifier": "meganium",
                    "form_identifier": "",
                    "pokemon_id": "154",
                    "is_mega": "0",
                },
                {
                    "id": "469",
                    "identifier": "yanmega",
                    "form_identifier": "",
                    "pokemon_id": "469",
                    "is_mega": "0",
                },
            ],
        ),
        "pokemon.csv": _make_csv(
            ["id", "identifier", "species_id", "is_default"],
            [
                {"id": "6", "identifier": "charizard", "species_id": "6", "is_default": "1"},
                {"id": "10034", "identifier": "charizard-mega-x", "species_id": "6", "is_default": "0"},
                {"id": "10035", "identifier": "charizard-mega-y", "species_id": "6", "is_default": "0"},
                {"id": "10196", "identifier": "charizard-gmax", "species_id": "6", "is_default": "0"},
                {"id": "154", "identifier": "meganium", "species_id": "154", "is_default": "1"},
                {"id": "469", "identifier": "yanmega", "species_id": "469", "is_default": "1"},
            ],
        ),
        "pokemon_species_names.csv": _make_csv(
            ["pokemon_species_id", "local_language_id", "name"],
            [
                {"pokemon_species_id": "6", "local_language_id": "9", "name": "Charizard"},
                {"pokemon_species_id": "154", "local_language_id": "9", "name": "Meganium"},
                {"pokemon_species_id": "469", "local_language_id": "9", "name": "Yanmega"},
            ],
        ),
        "pokemon_form_names.csv": _make_csv(
            ["pokemon_form_id", "local_language_id", "pokemon_name"],
            [
                {"pokemon_form_id": "10034", "local_language_id": "9", "pokemon_name": "Mega Charizard X"},
                {"pokemon_form_id": "10035", "local_language_id": "9", "pokemon_name": "Mega Charizard Y"},
                *(
                    [
                        {
                            "pokemon_form_id": "10196",
                            "local_language_id": "9",
                            "pokemon_name": "Gigantamax Charizard",
                        }
                    ]
                    if include_gmax_name
                    else []
                ),
            ],
        ),
    }


def test_official_csv_source_only_selects_real_mega_and_gigantamax_forms():
    files = _official_csv_fixture()

    def handle_request(request):
        filename = request.url.path.rsplit("/", 1)[-1]
        return httpx.Response(200, text=files[filename])

    async def fetch_catalog():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handle_request)) as client:
            return await PokeApiFormCatalogSource(client).fetch()

    catalog = asyncio.run(fetch_catalog())

    assert [form.display_name for form in catalog.mega_forms] == [
        "Mega Charizard X",
        "Mega Charizard Y",
    ]
    assert [form.display_name for form in catalog.gigantamax_forms] == [
        "Gigantamax Charizard"
    ]
    assert [species.identifier for species in catalog.species_for_mega()] == [
        "charizard"
    ]
    assert [species.identifier for species in catalog.species_for_gigantamax()] == [
        "charizard"
    ]


def test_official_csv_source_fails_when_a_special_form_is_missing_english_name():
    files = _official_csv_fixture(include_gmax_name=False)

    def handle_request(request):
        filename = request.url.path.rsplit("/", 1)[-1]
        return httpx.Response(200, text=files[filename])

    async def fetch_catalog():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handle_request)) as client:
            return await PokeApiFormCatalogSource(client).fetch()

    with pytest.raises(FormCatalogUpdateError, match="missing its default species"):
        asyncio.run(fetch_catalog())


def test_official_csv_source_reports_http_failures():
    def reject_request(request):
        return httpx.Response(503, request=request)

    async def fetch_catalog():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(reject_request)
        ) as client:
            return await PokeApiFormCatalogSource(client).fetch()

    with pytest.raises(FormCatalogUpdateError, match="Could not download"):
        asyncio.run(fetch_catalog())
