from dataclasses import dataclass, field
from typing import Any

from pokebot.models.special_forms import (
    GigantamaxPokemon,
    MegaPokemon,
    PokemonSpecialForm,
)


@dataclass(frozen=True)
class EvolutionStage:
    name: str
    types: list[str] = field(default_factory=list)


@dataclass
class Pokemon:
    id: int
    name: str
    species_identifier: str
    image_url: str | None
    is_legendary: bool
    habitat: str
    evolution_chain: list[EvolutionStage]
    description: str
    types: list[str]
    height: float
    weight: float
    abilities: list[str]
    audio_url: str | None
    mega_forms: list[MegaPokemon] = field(default_factory=list)
    gigantamax_forms: list[GigantamaxPokemon] = field(default_factory=list)
    special_form: PokemonSpecialForm | None = None

    @classmethod
    def from_api_data(
        cls,
        basic_data: dict[str, Any],
        species_data: dict[str, Any],
        evolution_chain: list[EvolutionStage],
    ) -> "Pokemon":
        habitat = species_data.get("habitat")
        pokemon_species = basic_data.get("species")
        species_identifier = (
            pokemon_species.get("name")
            if isinstance(pokemon_species, dict)
            else None
        ) or basic_data["name"]
        description = next(
            (
                " ".join(
                    entry["flavor_text"].replace("\n", " ").replace("\f", " ").split()
                )
                for entry in species_data.get("flavor_text_entries", [])
                if entry.get("language", {}).get("name") == "en"
            ),
            "Description is not found",
        )

        abilities = []
        for ability_info in basic_data.get("abilities", []):
            ability = ability_info["ability"]["name"].replace("-", " ").title()
            if ability_info.get("is_hidden"):
                ability += " (Скрытая)"
            abilities.append(ability)

        pokemon_type = LegendaryPokemon if species_data.get("is_legendary", False) else cls
        pokemon = pokemon_type(
            id=basic_data["id"],
            name=basic_data["name"].upper(),
            species_identifier=species_identifier,
            image_url=(
                basic_data.get("sprites", {})
                .get("other", {})
                .get("official-artwork", {})
                .get("front_default")
            ),
            is_legendary=species_data.get("is_legendary", False),
            habitat=habitat["name"].capitalize() if habitat else "Unknown",
            evolution_chain=evolution_chain,
            description=description,
            types=[
                item["type"]["name"].capitalize()
                for item in basic_data.get("types", [])
            ],
            height=basic_data.get("height", 0) / 10,
            weight=basic_data.get("weight", 0) / 10,
            abilities=abilities,
            audio_url=basic_data.get("cries", {}).get("latest")
            or basic_data.get("cries", {}).get("legacy"),
        )
        if isinstance(pokemon, LegendaryPokemon):
            pokemon.description = f"👑 **LEGENDARY** 👑\n{pokemon.description}"
        return pokemon


class LegendaryPokemon(Pokemon):
    @property
    def display_description(self) -> str:
        return self.description
