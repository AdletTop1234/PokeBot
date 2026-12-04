import random

from pokebot.api import PokeApiClient, PokeApiError
from pokebot.models import Pokemon


class PokemonServiceError(Exception):
    """Raised when a Pokémon use case cannot complete."""


class PokemonService:
    def __init__(
        self,
        api: PokeApiClient,
        max_pokemon_id: int = 1025,
        rng: random.Random | None = None,
    ) -> None:
        if max_pokemon_id < 1:
            raise ValueError("max_pokemon_id must be greater than zero.")
        self._api = api
        self._max_pokemon_id = max_pokemon_id
        self._rng = rng or random.SystemRandom()

    async def find_pokemon(self, name_or_id: str | int) -> Pokemon | None:
        try:
            return await self._api.get_pokemon(name_or_id)
        except PokeApiError as exc:
            raise PokemonServiceError("Could not retrieve Pokémon data.") from exc

    async def random_pokemon(self) -> Pokemon | None:
        pokemon_id = self._rng.randint(1, self._max_pokemon_id)
        return await self.find_pokemon(pokemon_id)

    async def download_cry(self, pokemon: Pokemon) -> bytes | None:
        if not pokemon.audio_url:
            return None
        try:
            return await self._api.download_cry(pokemon.audio_url)
        except PokeApiError as exc:
            raise PokemonServiceError("Could not retrieve the Pokémon cry.") from exc
