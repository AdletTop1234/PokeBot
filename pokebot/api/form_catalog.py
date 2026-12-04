import asyncio
import csv
import io
from datetime import datetime, timezone
from typing import Any

import httpx

from pokebot.models import GigantamaxPokemon, MegaPokemon, SpecialFormsCatalog


POKEAPI_DATA_URL = (
    "https://raw.githubusercontent.com/PokeAPI/pokeapi/master/data/v2/csv"
)
ENGLISH_LANGUAGE_ID = "9"
CSV_FILES = (
    "pokemon_forms.csv",
    "pokemon_form_names.csv",
    "pokemon.csv",
    "pokemon_species_names.csv",
)


class FormCatalogUpdateError(Exception):
    """Raised when the official PokéAPI form catalog cannot be built."""


class PokeApiFormCatalogSource:
    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def fetch(self) -> SpecialFormsCatalog:
        try:
            responses = await asyncio.gather(
                *(
                    self._client.get(f"{POKEAPI_DATA_URL}/{filename}")
                    for filename in CSV_FILES
                )
            )
            for response in responses:
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise FormCatalogUpdateError(
                "Could not download the official PokeAPI CSV data."
            ) from exc

        tables = {
            filename: self._read_csv(response.text)
            for filename, response in zip(CSV_FILES, responses)
        }
        return self._build_catalog(tables)

    @staticmethod
    def _read_csv(content: str) -> list[dict[str, str]]:
        reader = csv.DictReader(io.StringIO(content))
        if not reader.fieldnames:
            raise FormCatalogUpdateError("A PokéAPI CSV table is empty.")
        rows = list(reader)
        if not rows:
            raise FormCatalogUpdateError("A PokéAPI CSV table has no data rows.")
        return rows

    @staticmethod
    def _build_catalog(
        tables: dict[str, list[dict[str, str]]]
    ) -> SpecialFormsCatalog:
        required_columns = {
            "pokemon_forms.csv": {
                "id",
                "identifier",
                "form_identifier",
                "pokemon_id",
                "is_mega",
            },
            "pokemon.csv": {"id", "identifier", "species_id", "is_default"},
            "pokemon_species_names.csv": {
                "pokemon_species_id",
                "local_language_id",
                "name",
            },
            "pokemon_form_names.csv": {
                "pokemon_form_id",
                "local_language_id",
                "pokemon_name",
            },
        }
        for filename, columns in required_columns.items():
            rows = tables.get(filename)
            if rows is None:
                raise FormCatalogUpdateError(f"Missing PokéAPI table: {filename}.")
            if rows and not columns.issubset(rows[0]):
                raise FormCatalogUpdateError(
                    f"PokéAPI table {filename} is missing required columns."
                )

        forms_by_id = {
            row["id"]: row
            for row in tables["pokemon_forms.csv"]
        }
        pokemon_by_id = {
            row["id"]: row for row in tables["pokemon.csv"]
        }
        default_pokemon_by_species = {
            row["species_id"]: row
            for row in tables["pokemon.csv"]
            if row["is_default"] == "1"
        }
        species_names = {
            row["pokemon_species_id"]: row["name"]
            for row in tables["pokemon_species_names.csv"]
            if row["local_language_id"] == ENGLISH_LANGUAGE_ID and row["name"]
        }
        english_form_names = {
            row["pokemon_form_id"]: row["pokemon_name"]
            for row in tables["pokemon_form_names.csv"]
            if row["local_language_id"] == ENGLISH_LANGUAGE_ID
            and row["pokemon_name"]
        }

        mega_forms = []
        gigantamax_forms = []
        for form in forms_by_id.values():
            if form["is_mega"] == "1":
                form_type = MegaPokemon
                destination = mega_forms
            elif form["form_identifier"] == "gmax":
                form_type = GigantamaxPokemon
                destination = gigantamax_forms
            else:
                continue

            pokemon = pokemon_by_id.get(form["pokemon_id"])
            if pokemon is None:
                raise FormCatalogUpdateError(
                    f"PokéAPI form {form['identifier']} has no Pokémon record."
                )

            species_id = pokemon["species_id"]
            default_pokemon = default_pokemon_by_species.get(species_id)
            species_name = species_names.get(species_id)
            display_name = english_form_names.get(form["id"])
            if default_pokemon is None or species_name is None or display_name is None:
                raise FormCatalogUpdateError(
                    f"PokéAPI form {form['identifier']} is missing its "
                    "default species or English name; catalog was not written."
                )

            destination.append(
                form_type(
                    species_identifier=default_pokemon["identifier"],
                    species_name=species_name,
                    pokemon_identifier=pokemon["identifier"],
                    display_name=display_name,
                )
            )

        mega_forms.sort(
            key=lambda form: (
                form.species_name.casefold(),
                form.display_name.casefold(),
            )
        )
        gigantamax_forms.sort(
            key=lambda form: (form.species_name.casefold(), form.display_name.casefold())
        )
        return SpecialFormsCatalog(
            mega_forms=tuple(mega_forms),
            gigantamax_forms=tuple(gigantamax_forms),
            generated_at=datetime.now(timezone.utc).isoformat(),
            source=f"{POKEAPI_DATA_URL}/",
        )
