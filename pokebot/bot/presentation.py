from collections.abc import Sequence

from pokebot.models import Pokemon, PokemonSpecialForm
from pokebot.services import SpeciesPage


def build_pokemon_caption(pokemon: Pokemon) -> str:
    types_text = ", ".join(pokemon.types)
    abilities_text = ", ".join(pokemon.abilities)

    evolution_lines = [
        f"• {stage.name} ({', '.join(stage.types).title()})"
        for stage in pokemon.evolution_chain
    ]
    evolution_text = "\n⬇️\n".join(evolution_lines) or "No evolution chain available"
    description = (
        pokemon.display_description
        if pokemon.is_legendary
        else pokemon.description
    )
    display_name = (
        pokemon.special_form.display_name
        if pokemon.special_form
        else pokemon.name
    )
    description_label = (
        "Species description" if pokemon.special_form else "Description"
    )
    mega_text = _format_forms(pokemon.mega_forms)
    gigantamax_text = _format_forms(pokemon.gigantamax_forms)

    return (
        f"👾 **{display_name}** (ID: {pokemon.id})\n"
        f"🌪 **Type:** {types_text}\n"
        f"📏 **Height:** {pokemon.height} m | ⚖️ **Weight:** {pokemon.weight} kg\n"
        f"🏠 **Habitat:** {pokemon.habitat}\n\n"
        f"💪 **Abilities:** {abilities_text}\n\n"
        f"✨ **Mega Evolution**\n{mega_text}\n\n"
        f"🌀 **Gigantamax**\n{gigantamax_text}\n\n"
        f"🧬 **Evolution Chain:**\n{evolution_text}\n\n"
        f"📖 **{description_label}:** _{description}_"
    )


def _format_forms(forms: Sequence[PokemonSpecialForm]) -> str:
    if not forms:
        return "Not available"
    return "Available\n" + "\n".join(f"• {form.display_name}" for form in forms)


def build_special_species_page(category: str, page: SpeciesPage) -> str:
    title = "Mega Evolution" if category == "mega" else "Gigantamax"
    if page.species:
        lines = []
        for species in page.species:
            lines.append(f"• {species.name} — search: {species.identifier}")
            lines.extend(
                f"  ↳ {form.display_name} — search: {form.pokemon_identifier}"
                for form in page.forms
                if form.species_identifier == species.identifier
            )
        names = "\n".join(lines)
    else:
        names = "No Pokémon species found."
    return (
        f"{title} Pokémon — page {page.page + 1}/{page.page_count}\n"
        "Search using the English Pokémon name (or the shown API name):\n\n"
        f"{names}"
    )
