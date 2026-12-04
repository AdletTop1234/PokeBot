import random
from dataclasses import dataclass

from pokebot.api import PokeApiClient, PokeApiError
from pokebot.models import (
    Pokemon,
    PokemonSpecies,
    PokemonSpecialForm,
    SpecialFormsCatalog,
)


class PokemonServiceError(Exception):
    """Raised when a Pokémon use case cannot complete."""


@dataclass(frozen=True)
class SpeciesPage:
    species: tuple[PokemonSpecies, ...]
    page: int
    page_count: int
    forms: tuple[PokemonSpecialForm, ...] = ()


class PokemonService:
    def __init__(
        self,
        api: PokeApiClient,
        max_pokemon_id: int = 1025,
        rng: random.Random | None = None,
        catalog: SpecialFormsCatalog | None = None,
        page_size: int = 20,
    ) -> None:
        if max_pokemon_id < 1:
            raise ValueError("max_pokemon_id must be greater than zero.")
        if page_size < 1:
            raise ValueError("page_size must be greater than zero.")
        self._api = api
        self._max_pokemon_id = max_pokemon_id
        self._rng = rng or random.SystemRandom()
        self._catalog = catalog or SpecialFormsCatalog()
        self._page_size = page_size

    async def find_pokemon(self, name_or_id: str | int) -> Pokemon | None:
        special_form = self._catalog.find_special_form(str(name_or_id))
        api_identifier = (
            special_form.pokemon_identifier if special_form else name_or_id
        )
        try:
            pokemon = await self._api.get_pokemon(api_identifier)
        except PokeApiError as exc:
            raise PokemonServiceError("Could not retrieve Pokémon data.") from exc
        if pokemon is not None:
            mega_forms, gigantamax_forms = self._catalog.forms_for_species(
                pokemon.species_identifier
            )
            pokemon.mega_forms = list(mega_forms)
            pokemon.gigantamax_forms = list(gigantamax_forms)
            pokemon.special_form = special_form
        return pokemon

    async def random_pokemon(self) -> Pokemon | None:
        pokemon_id = self._rng.randint(1, self._max_pokemon_id)
        return await self.find_pokemon(pokemon_id)

    def list_mega_species(self, page: int = 0) -> SpeciesPage:
        return self._paginate(
            self._catalog.species_for_mega(), self._catalog.mega_forms, page
        )

    def list_gigantamax_species(self, page: int = 0) -> SpeciesPage:
        return self._paginate(
            self._catalog.species_for_gigantamax(),
            self._catalog.gigantamax_forms,
            page,
        )

    async def download_cry(self, pokemon: Pokemon) -> bytes | None:
        if not pokemon.audio_url:
            return None
        try:
            return await self._api.download_cry(pokemon.audio_url)
        except PokeApiError as exc:
            raise PokemonServiceError("Could not retrieve the Pokémon cry.") from exc

    def _paginate(
        self,
        species: tuple[PokemonSpecies, ...],
        forms: tuple[PokemonSpecialForm, ...],
        requested_page: int,
    ) -> SpeciesPage:
        page_count = max(1, (len(species) + self._page_size - 1) // self._page_size)
        page = min(max(requested_page, 0), page_count - 1)
        start = page * self._page_size
        page_species = species[start : start + self._page_size]
        species_identifiers = {item.identifier for item in page_species}
        return SpeciesPage(
            species=page_species,
            page=page,
            page_count=page_count,
            forms=tuple(
                form
                for form in forms
                if form.species_identifier in species_identifiers
            ),
        )
