"""Present permanent progression choices before submitting a core purchase."""

from src.core import companions
from src.core.classes import paladin
from src.core.progression import NodeKind, promotion_preview, purchase_node


def _vow_choice(menu):
    index = menu.choose("Choose Paladin vow", list(paladin.PATHS))
    if index is None:
        return None
    vow = paladin.PATHS[index]
    menu.message(f"Vow of {vow}", paladin.DESCRIPTIONS[vow])
    if menu.choose(f"Swear the Vow of {vow}?", ["Cancel", "Swear"]) != 1:
        return None
    return {"vow": vow}


def _familiar_choice(menu):
    candidates = [factory() for factory in companions.WARLOCK_FAMILIAR_TYPES]
    index = menu.choose("Choose a familiar", [f"{f.race}: {f.spec}" for f in candidates])
    if index is None:
        return None
    familiar = candidates[index]
    abilities = [*familiar.spellbook.get("Skills", {}), *familiar.spellbook.get("Spells", {})]
    menu.message(familiar.race, f"{familiar.inspect()}\nAbilities: {', '.join(abilities)}")
    if menu.choose(f"Bind {familiar.race}?", ["Cancel", "Bind"]) != 1:
        return None
    nickname = menu.text("Familiar name", default=familiar.race)
    if nickname is None:
        return None
    familiar.name = nickname or familiar.race
    return {"familiar": familiar}


def _promotion_choices(player, node, menu):
    preview = promotion_preview(player, node.id)
    lines = [
        f"{preview.source_class} -> {preview.target_class}",
        f"Level {preview.level_requirement} | Cost {node.cost} PP",
        "Requirements: " + ", ".join(f"{k}: {v}" for k, v in preview.requirements.items()),
        "Bonuses: " + ", ".join(f"{key}: +{value}" for key, value in preview.bonuses.items()),
        preview.warning,
    ]
    if preview.equipment_conflicts:
        lines.append("Equipment returned to inventory: " + ", ".join(preview.equipment_conflicts))
    menu.message("Promotion preview", "\n".join(lines))
    if menu.choose(f"Promote to {preview.target_class}?", ["Cancel", "Promote"]) != 1:
        return None
    if preview.target_class == "Paladin":
        return _vow_choice(menu)
    if preview.target_class == "Warlock":
        return _familiar_choice(menu)
    return {}


def purchase_with_choices(player, node, menu):
    """Commit one core purchase only after all mandatory choices are confirmed."""
    promotion = node.kind == NodeKind.PROMOTION
    promotion_choices = _promotion_choices(player, node, menu) if promotion else {}
    if promotion_choices is None:
        return None
    node_choices = {}
    category = node.payload.get("xenid_category")
    if category:
        options = tuple(node.payload.get("xenid_options", companions.XENID_PAIRS.get(category, ())))
        selected = menu.choose(f"Choose {category} Xenid", list(options))
        if selected is None:
            return None
        name = options[selected]
        if menu.choose(f"Permanently bind {name}?", ["Cancel", "Bind"]) != 1:
            return None
        node_choices["xenid"] = name
    return purchase_node(
        player,
        node.id,
        confirm_promotion=promotion,
        promotion_choices=promotion_choices,
        node_choices=node_choices,
    )
