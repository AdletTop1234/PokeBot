import asyncio

import pytest

from pokebot.api import PokeApiError
from pokebot.services import PokemonService
from pokebot.services import PokemonServiceError


class FakeApi:
    def __init__(self, result):
        self.result = result
        self.requested = []
        self.downloaded = []

    async def get_pokemon(self, name_or_id):
        self.requested.append(name_or_id)
        return self.result

    async def download_cry(self, url):
        self.downloaded.append(url)
        return b"cry"


class FixedRandom:
    def __init__(self, value):
        self.value = value
        self.bounds = None

    def randint(self, start, end):
        self.bounds = (start, end)
        return self.value


def test_random_selection_uses_configured_id_range(pokemon):
    api = FakeApi(pokemon)
    rng = FixedRandom(42)
    service = PokemonService(api, max_pokemon_id=151, rng=rng)

    result = asyncio.run(service.random_pokemon())

    assert result is pokemon
    assert api.requested == [42]
    assert rng.bounds == (1, 151)


def test_search_can_return_not_found():
    api = FakeApi(None)
    service = PokemonService(api)

    result = asyncio.run(service.find_pokemon("missingno"))

    assert result is None
    assert api.requested == ["missingno"]


def test_api_failure_is_exposed_as_service_error():
    class FailingApi(FakeApi):
        async def get_pokemon(self, name_or_id):
            raise PokeApiError("offline")

    service = PokemonService(FailingApi(None))

    with pytest.raises(PokemonServiceError):
        asyncio.run(service.find_pokemon("pikachu"))


def test_cry_download_is_skipped_when_pokemon_has_no_audio(pokemon):
    api = FakeApi(pokemon)
    service = PokemonService(api)
    pokemon.audio_url = None

    result = asyncio.run(service.download_cry(pokemon))

    assert result is None
    assert api.downloaded == []


def test_cry_download_uses_model_audio_url(pokemon):
    api = FakeApi(pokemon)
    service = PokemonService(api)

    result = asyncio.run(service.download_cry(pokemon))

    assert result == b"cry"
    assert api.downloaded == ["https://audio/pikachu.ogg"]
