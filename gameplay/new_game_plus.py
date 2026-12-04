"""New game plus: start the story again with the same hero; each cycle makes enemies tougher."""

# What the hero carries into the next cycle. Everything else (story flags, requests, opened
# chests, picked herbs, key items, position) starts fresh.
CARRIED = ("level", "xp", "max_hp", "max_mp", "atk", "defense", "evasion_bonus", "gold",
           "potions", "high_potions", "weapon", "armor", "accessory", "owned_weapons", "owned_armors",
           "owned_accessories", "bestiary", "fish_log", "recipes_cooked", "ingredient_log", "recipes_unlocked", "contest_best", "contest_wins", "crop_log", "dex_claimed", "achievements", "play_time", "stats", "difficulty",
           "layout_version")

# Per extra cycle: enemy HP +160%, damage taken +60%, gold and experience +30%.
CYCLE_STEP = {"enemy_hp": 1.6, "damage": 0.6, "gold": 0.3, "xp": 0.3}


# Bosses replace the HP and damage steps above (per extra cycle). Shrine bosses grow more than
# field enemies, so a carried-over hero still has to fight for them; the final boss gets less HP
# but hits harder, for a shorter fight that stays dangerous.
# (Simulated, 4 fights a region: cycle-2 shrine bosses 10-14 turns, 91-97% wins; the final boss
# 15 turns, ~87% wins. Before: shrines 4-10 turns and always won, the final boss 25 turns.)
BOSS_CYCLE_STEP = {
    "shrine_wind": {"enemy_hp": 4.0, "damage": 1.6},
    "shrine_earth": {"enemy_hp": 2.6, "damage": 1.4},
    "shrine_ice": {"enemy_hp": 4.6, "damage": 1.5},
    "shrine_fire": {"enemy_hp": 2.4, "damage": 1.2},
    "final_boss": {"enemy_hp": 0.4, "damage": 1.2},
}


def cycle_multipliers(cycle, enemy_id=None):
    extra = max(0, int(cycle) - 1)
    steps = {**CYCLE_STEP, **BOSS_CYCLE_STEP.get(enemy_id, {})}
    return {key: 1 + step * extra for key, step in steps.items()}


def new_game_plus_state(state):
    carried = {key: state[key] for key in CARRIED if key in state}
    carried.update(world="village", x=15, y=15,
                   hp=state.get("max_hp", 100), mp=state.get("max_mp", 10),
                   cycle=int(state.get("cycle", 1)) + 1,
                   # The chief already knows the hero: skip the prologue (and its rusty sword).
                   quest_flags={"prologue_done": 1})
    return carried
