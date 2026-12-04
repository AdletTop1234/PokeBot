import asyncio
import json
from pathlib import Path

import httpx

from pokebot.api import PokeApiFormCatalogSource


CATALOG_PATH = Path(__file__).parent / "data" / "special_forms.json"


async def update_catalog() -> None:
    async with httpx.AsyncClient(timeout=30.0) as client:
        catalog = await PokeApiFormCatalogSource(client).fetch()

    CATALOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = CATALOG_PATH.with_suffix(".json.tmp")
    temporary_path.write_text(
        json.dumps(catalog.to_dict(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary_path.replace(CATALOG_PATH)
    print(
        "Updated special-form catalog: "
        f"{len(catalog.mega_forms)} Mega forms, "
        f"{len(catalog.gigantamax_forms)} Gigantamax forms."
    )


if __name__ == "__main__":
    asyncio.run(update_catalog())
