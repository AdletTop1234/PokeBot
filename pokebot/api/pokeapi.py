from typing import Any
from urllib.parse import quote

import httpx

from pokebot.models import EvolutionStage, Pokemon


class PokeApiError(Exception):
    """Raised when PokéAPI returns invalid data or cannot be reached."""


class PokeApiClient:
    def __init__(
        self,
        base_url: str = "https://pokeapi.co/api/v2/",
        timeout: float = 15.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/") + "/"
        self._client = client or httpx.AsyncClient(timeout=timeout)
        self._owns_client = client is None

    async def __aenter__(self) -> "PokeApiClient":
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def get_pokemon(self, name_or_id: str | int) -> Pokemon | None:
        identifier = quote(str(name_or_id).strip().lower(), safe="")
        if not identifier:
            return None

        basic_data = await self._get_json(
            f"{self._base_url}pokemon/{identifier}", allow_not_found=True
        )
        if basic_data is None:
            return None

        try:
            species_data: dict[str, Any] = {}
            evolution_chain: list[EvolutionStage] = []
            species_reference = basic_data.get("species")
            species_url = (
                species_reference.get("url")
                if isinstance(species_reference, dict)
                else None
            )
            if isinstance(species_url, str) and species_url:
                loaded_species = await self._get_json(
                    species_url, allow_not_found=True
                )
                if loaded_species is not None:
                    species_data = loaded_species
                    evolution_reference = species_data.get("evolution_chain")
                    evolution_url = (
                        evolution_reference.get("url")
                        if isinstance(evolution_reference, dict)
                        else None
                    )
                    if isinstance(evolution_url, str) and evolution_url:
                        evolution_data = await self._get_json(
                            evolution_url, allow_not_found=True
                        )
                        if (
                            evolution_data is not None
                            and isinstance(evolution_data.get("chain"), dict)
                        ):
                            evolution_chain = await self._load_evolution_chain(
                                evolution_data["chain"]
                            )
            return Pokemon.from_api_data(basic_data, species_data, evolution_chain)
        except (KeyError, TypeError, ValueError) as exc:
            raise PokeApiError("PokéAPI returned an invalid Pokémon response.") from exc

    async def download_cry(self, url: str) -> bytes:
        try:
            response = await self._client.get(url)
            response.raise_for_status()
            return response.content
        except httpx.HTTPError as exc:
            raise PokeApiError("Could not download the Pokémon cry.") from exc

    async def _load_evolution_chain(
        self, node: dict[str, Any]
    ) -> list[EvolutionStage]:
        try:
            name = node["species"]["name"]
            pokemon_data = await self._get_json(
                f"{self._base_url}pokemon/{quote(name, safe='')}"
            )
            stage = EvolutionStage(
                name=name.capitalize(),
                types=[
                    item["type"]["name"]
                    for item in pokemon_data.get("types", [])
                ],
            )
            stages = [stage]
            for next_node in node.get("evolves_to", []):
                stages.extend(await self._load_evolution_chain(next_node))
            return stages
        except (KeyError, TypeError, ValueError) as exc:
            raise PokeApiError("PokéAPI returned an invalid evolution chain.") from exc

    async def _get_json(
        self, url: str, *, allow_not_found: bool = False
    ) -> dict[str, Any] | None:
        try:
            response = await self._client.get(url)
            if allow_not_found and response.status_code == 404:
                return None
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                raise ValueError("Expected a JSON object.")
            return payload
        except httpx.HTTPError as exc:
            raise PokeApiError(f"PokéAPI request failed: {url}") from exc
        except ValueError as exc:
            raise PokeApiError(f"PokéAPI returned invalid JSON: {url}") from exc
