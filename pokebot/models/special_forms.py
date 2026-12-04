import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, TypeVar


@dataclass(frozen=True)
class PokemonSpecies:
    identifier: str
    name: str


@dataclass(frozen=True)
class PokemonSpecialForm:
    species_identifier: str
    species_name: str
    pokemon_identifier: str
    display_name: str


@dataclass(frozen=True)
class MegaPokemon(PokemonSpecialForm):
    pass


@dataclass(frozen=True)
class GigantamaxPokemon(PokemonSpecialForm):
    pass


FormT = TypeVar("FormT", bound=PokemonSpecialForm)


@dataclass(frozen=True)
class SpecialFormsCatalog:
    mega_forms: tuple[MegaPokemon, ...] = ()
    gigantamax_forms: tuple[GigantamaxPokemon, ...] = ()
    generated_at: str = ""
    source: str = "PokeAPI official dataset"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SpecialFormsCatalog":
        if data.get("schema_version") != 1:
            raise ValueError("Unsupported special forms catalog version.")
        generated_at = data.get("generated_at", "")
        source = data.get("source", "PokeAPI official dataset")
        if not isinstance(generated_at, str) or not isinstance(source, str):
            raise ValueError("Catalog metadata fields must be strings.")

        return cls(
            mega_forms=cls._parse_forms(data.get("mega_forms"), MegaPokemon),
            gigantamax_forms=cls._parse_forms(
                data.get("gigantamax_forms"), GigantamaxPokemon
            ),
            generated_at=generated_at,
            source=source,
        )

    @classmethod
    def from_json(cls, path: Path) -> "SpecialFormsCatalog":
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise FileNotFoundError(
                f"Special forms catalog is missing: {path}. "
                "Run `py -3 -m pokebot.update_special_forms` to create it."
            ) from exc
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"Could not read special forms catalog: {path}.") from exc

        if not isinstance(payload, dict):
            raise ValueError("Special forms catalog must be a JSON object.")
        return cls.from_dict(payload)

    @staticmethod
    def _parse_forms(
        values: Any, form_type: type[FormT]
    ) -> tuple[FormT, ...]:
        if not isinstance(values, list):
            raise ValueError("Special forms catalog entries must be lists.")

        parsed = []
        for value in values:
            if not isinstance(value, dict):
                raise ValueError("Special forms catalog entries must be objects.")
            try:
                fields = (
                    value["species_identifier"],
                    value["species_name"],
                    value["pokemon_identifier"],
                    value["display_name"],
                )
                if not all(isinstance(field, str) and field for field in fields):
                    raise ValueError(
                        "Special forms catalog fields must be non-empty strings."
                    )
                parsed.append(
                    form_type(
                        species_identifier=fields[0],
                        species_name=fields[1],
                        pokemon_identifier=fields[2],
                        display_name=fields[3],
                    )
                )
            except (KeyError, TypeError) as exc:
                raise ValueError(
                    "Special forms catalog entry is missing required fields."
                ) from exc
        return tuple(parsed)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": 1,
            "source": self.source,
            "generated_at": self.generated_at,
            "mega_forms": [asdict(form) for form in self.mega_forms],
            "gigantamax_forms": [
                asdict(form) for form in self.gigantamax_forms
            ],
        }

    def species_for_mega(self) -> tuple[PokemonSpecies, ...]:
        return self._species_for(self.mega_forms)

    def species_for_gigantamax(self) -> tuple[PokemonSpecies, ...]:
        return self._species_for(self.gigantamax_forms)

    def forms_for_species(
        self, species_identifier: str
    ) -> tuple[tuple[MegaPokemon, ...], tuple[GigantamaxPokemon, ...]]:
        return (
            tuple(
                form
                for form in self.mega_forms
                if form.species_identifier == species_identifier
            ),
            tuple(
                form
                for form in self.gigantamax_forms
                if form.species_identifier == species_identifier
            ),
        )

    def find_special_form(self, name_or_identifier: str) -> PokemonSpecialForm | None:
        query = " ".join(name_or_identifier.casefold().split())
        return next(
            (
                form
                for form in (*self.mega_forms, *self.gigantamax_forms)
                if query
                in {
                    " ".join(form.display_name.casefold().split()),
                    " ".join(form.pokemon_identifier.casefold().split()),
                }
            ),
            None,
        )

    @staticmethod
    def _species_for(
        forms: tuple[PokemonSpecialForm, ...],
    ) -> tuple[PokemonSpecies, ...]:
        species_by_identifier = {
            form.species_identifier: PokemonSpecies(
                identifier=form.species_identifier,
                name=form.species_name,
            )
            for form in forms
        }
        return tuple(
            sorted(species_by_identifier.values(), key=lambda species: species.name.casefold())
        )
