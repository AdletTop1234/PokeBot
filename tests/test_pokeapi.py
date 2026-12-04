import asyncio

import httpx
import pytest

from pokebot.api import PokeApiClient, PokeApiError


BASE_URL = "https://pokeapi.test/api/v2/"


def make_client(handler):
    transport = httpx.MockTransport(handler)
    http_client = httpx.AsyncClient(transport=transport)
    return PokeApiClient(base_url=BASE_URL, client=http_client), http_client


def test_get_pokemon_and_flatten_evolution_chain(basic_data, species_data):
    requests = []
    chain = {
        "chain": {
            "species": {"name": "pichu"},
            "evolves_to": [
                {"species": {"name": "pikachu"}, "evolves_to": []},
                {"species": {"name": "raichu"}, "evolves_to": []},
            ],
        }
    }
    payloads = {
        f"{BASE_URL}pokemon/pikachu": basic_data,
        basic_data["species"]["url"]: species_data,
        f"{BASE_URL}evolution-chain/10": chain,
        f"{BASE_URL}pokemon/pichu": {
            "types": [{"type": {"name": "electric"}}]
        },
        f"{BASE_URL}pokemon/raichu": {
            "types": [{"type": {"name": "electric"}}]
        },
    }

    def handler(request):
        requests.append(str(request.url))
        payload = payloads.get(str(request.url))
        if payload is None:
            return httpx.Response(404, request=request)
        return httpx.Response(200, json=payload, request=request)

    api, http_client = make_client(handler)

    async def run():
        try:
            pokemon = await api.get_pokemon("Pikachu")
            return pokemon
        finally:
            await http_client.aclose()

    pokemon = asyncio.run(run())

    assert pokemon.name == "PIKACHU"
    assert [(stage.name, stage.types) for stage in pokemon.evolution_chain] == [
        ("Pichu", ["electric"]),
        ("Pikachu", ["electric"]),
        ("Raichu", ["electric"]),
    ]
    assert len(requests) == 6


def test_unknown_pokemon_returns_none():
    def handler(request):
        return httpx.Response(404, request=request)

    api, http_client = make_client(handler)

    async def run():
        try:
            return await api.get_pokemon("not-a-pokemon")
        finally:
            await http_client.aclose()

    assert asyncio.run(run()) is None


def test_pokemon_without_species_relation_uses_basic_data(basic_data):
    basic_data.pop("species")
    requests = []

    def handler(request):
        requests.append(str(request.url))
        return httpx.Response(200, json=basic_data, request=request)

    api, http_client = make_client(handler)

    async def run():
        try:
            return await api.get_pokemon("pikachu")
        finally:
            await http_client.aclose()

    pokemon = asyncio.run(run())

    assert pokemon.species_identifier == "pikachu"
    assert pokemon.description == "Description is not found"
    assert pokemon.habitat == "Unknown"
    assert pokemon.evolution_chain == []
    assert requests == [f"{BASE_URL}pokemon/pikachu"]


def test_missing_species_resource_uses_basic_data(basic_data):
    requests = []

    def handler(request):
        requests.append(str(request.url))
        if str(request.url) == f"{BASE_URL}pokemon/pikachu":
            return httpx.Response(200, json=basic_data, request=request)
        return httpx.Response(404, request=request)

    api, http_client = make_client(handler)

    async def run():
        try:
            return await api.get_pokemon("pikachu")
        finally:
            await http_client.aclose()

    pokemon = asyncio.run(run())

    assert pokemon.species_identifier == "pikachu"
    assert pokemon.description == "Description is not found"
    assert pokemon.evolution_chain == []
    assert len(requests) == 2


@pytest.mark.parametrize(
    "handler",
    [
        lambda request: httpx.Response(503, request=request),
        lambda request: (_ for _ in ()).throw(
            httpx.ConnectError("offline", request=request)
        ),
    ],
)
def test_api_network_and_server_errors_are_reported(handler):
    api, http_client = make_client(handler)

    async def run():
        try:
            with pytest.raises(PokeApiError):
                await api.get_pokemon("pikachu")
        finally:
            await http_client.aclose()

    asyncio.run(run())


def test_cry_download_errors_are_reported():
    def handler(request):
        return httpx.Response(404, request=request)

    api, http_client = make_client(handler)

    async def run():
        try:
            with pytest.raises(PokeApiError):
                await api.download_cry("https://audio/pikachu.ogg")
        finally:
            await http_client.aclose()

    asyncio.run(run())
