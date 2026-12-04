from pokebot.models import Pokemon


def build_pokemon_caption(pokemon: Pokemon) -> str:
    types_text = ", ".join(pokemon.types)
    abilities_text = ", ".join(pokemon.abilities)

    evolution_lines = [
        f"• {stage.name} ({', '.join(stage.types).title()})"
        for stage in pokemon.evolution_chain
    ]
    evolution_text = "\n⬇️\n".join(evolution_lines) or "Нет эволюции"
    description = (
        pokemon.display_description
        if pokemon.is_legendary
        else pokemon.description
    )

    return (
        f"👾 **{pokemon.name}** (ID: {pokemon.id})\n"
        f"🌪 **Тип:** {types_text}\n"
        f"📏 **Рост:** {pokemon.height} м | ⚖️ **Вес:** {pokemon.weight} кг\n"
        f"🏠 **Обитание:** {pokemon.habitat}\n\n"
        f"💪 **Способности:** {abilities_text}\n\n"
        f"🧬 **Цепочка эволюции:**\n{evolution_text}\n\n"
        f"📖 _{description}_"
    )
