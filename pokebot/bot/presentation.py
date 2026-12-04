from pokebot.models import Pokemon


def build_pokemon_caption(pokemon: Pokemon) -> str:
    stats_lines = []
    for stat_name, value in pokemon.stats.items():
        bar_length = min(int((value / 255) * 10), 10)
        bar = "🟩" * bar_length + "⬜" * (10 - bar_length)
        stats_lines.append(f"`{stat_name:<7}: {value:<3}` {bar}")
    stats_text = "\n".join(stats_lines)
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
        f"🌟 **Базовый опыт:** {pokemon.base_exp}\n"
        f"🏠 **Обитание:** {pokemon.habitat}\n\n"
        f"💪 **Способности:** {abilities_text}\n\n"
        f"📊 **Характеристики:**\n{stats_text}\n\n"
        f"🧬 **Цепочка эволюции:**\n{evolution_text}\n\n"
        f"📖 _{description}_"
    )
