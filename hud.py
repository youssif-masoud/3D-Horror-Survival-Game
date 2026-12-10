"""All 2D screens: the in-game HUD, the menus and the end screens.
Only uses ui.rect() / ui.text() / ui.text_width(), so it has no OpenGL of its own."""
import math
import config
from game.game import MENU, PLAYING, PAUSED, ENDED
from game.monster import CHASE, ATTACK

WHITE = (1.0, 1.0, 1.0, 1.0)
GREY = (0.62, 0.62, 0.62, 1.0)
RED = (0.9, 0.12, 0.10, 1.0)
GREEN = (0.25, 0.9, 0.35, 1.0)
GOLD = (0.95, 0.80, 0.20, 1.0)

CONTROLS = ["W A S D - MOVE", "MOUSE - LOOK AROUND", "SHIFT - SPRINT (LOUD!)", "F - FLASHLIGHT ON / OFF",
            "E - DOORS, GENERATOR, LOCKERS (HIDE!)", "ESC - PAUSE", "F3 - SHOW FPS"]
STORY = ["FIND 3 KEYCARDS.", "START THE EMERGENCY GENERATOR.", "AVOID THE CREATURE.",
         "UNLOCK THE EXIT AND ESCAPE.", "", "TIP: DARKNESS HIDES YOU. SPRINTING DOES NOT.", "HIDE IN A LOCKER AWAY FROM WHERE IT LOST YOU."]


def _scale(h, base):
    return max(1, round(base * h / 720))


def _fit(ui, text, scale, w, margin=0.94):
    """Largest scale <= `scale` at which `text` fits in the window width."""
    while scale > 1 and ui.text_width(text, scale) > w * margin:
        scale -= 1
    return scale


def _bar(ui, x, y, w, h, fraction, color, label, scale):
    fraction = max(0.0, min(1.0, fraction))
    ui.rect(x - 2, y - 2, w + 4, h + 4, (1, 1, 1, 0.35))        # border
    ui.rect(x, y, w, h, (0, 0, 0, 0.6))                          # background
    ui.rect(x, y, w * fraction, h, color)                        # fill
    ui.text(label, x + 6, y + (h - 7 * scale) / 2, scale, WHITE)


def draw_hud(ui, game, w, h, now):
    world = game.world
    u = h / 720
    px = _scale(h, 2)
    player, level, monster = world.player, world.level, world.monster
    m = 24 * u
    bar_w, bar_h = 260 * u, 22 * u

    # level name (top-right)
    ui.text(f"LEVEL {game.level_index + 1}: {world.level_name}", w - m, m, px, GREY, align="right")

    # health + battery bars (bottom-left)
    _bar(ui, m, h - m - bar_h, bar_w, bar_h, player.health / config.HEALTH_MAX, (0.75, 0.08, 0.08, 0.95),
         f"HEALTH {int(player.health)}", px)
    low = player.battery < config.BATTERY_LOW
    battery_color = (0.9, 0.15, 0.1, 0.95) if low and int(now * 4) % 2 == 0 else (0.95, 0.8, 0.2, 0.95)
    label = f"BATTERY {int(player.battery)}%" + ("" if player.flashlight_on else " - OFF")
    _bar(ui, m, h - m - 2 * bar_h - 12 * u, bar_w, bar_h, player.battery / config.BATTERY_MAX, battery_color, label, px)

    # keycards + power (top-left)
    ui.text("KEYCARDS", m, m, px, WHITE)
    for i in range(level.keycards_total):
        x, y = m + i * 34 * u, m + 7 * px + 8 * u
        if i < player.keycards:
            ui.rect(x, y, 28 * u, 18 * u, GOLD)
            ui.rect(x, y + 11 * u, 28 * u, 3 * u, (0.1, 0.1, 0.1, 1))
        else:
            ui.rect(x, y, 28 * u, 18 * u, (1, 1, 1, 0.18))
    ui.text("POWER: ON" if level.power_on else "POWER: OFF", m, m + 7 * px + 38 * u, px,
            GREEN if level.power_on else RED)

    # objective (top-centre)
    total = level.keycards_total
    if player.keycards < total:
        objective = f"FIND THE KEYCARDS ({player.keycards}/{total})"
    elif not level.power_on:
        objective = "START THE GENERATOR (BOTTOM-LEFT CORRIDOR)"
    else:
        objective = "ESCAPE THROUGH THE EXIT (GREEN GLOW)"
    ui.text("OBJECTIVE: " + objective, w / 2, m, px, GOLD, align="center")

    # inside a locker: you peek through the vent slits
    if player.hiding is not None:
        slats = 22
        step = w / slats
        for i in range(slats):
            ui.rect(i * step, 0, step * 0.62, h, (0.02, 0.02, 0.03, 0.94))
        ui.rect(0, 0, w, h * 0.12, (0, 0, 0, 0.8))
        ui.rect(0, h * 0.88, w, h * 0.12, (0, 0, 0, 0.8))

    # hint / message (bottom-centre) and crosshair
    text = player.message or player.hint()
    if text:
        ui.text(text, w / 2, h - 120 * u, px + 1, WHITE, align="center")
    ui.rect(w / 2 - 2 * u, h / 2 - 2 * u, 4 * u, 4 * u, (1, 1, 1, 0.55))

    # monster alert
    if monster is not None and monster.state in (CHASE, ATTACK) and int(now * 5) % 2 == 0:
        ui.text("RUN!" if monster.state == CHASE else "IT IS ATTACKING!", w / 2, h * 0.2,
                _scale(h, 5), RED, align="center")


def draw_menu(ui, w, h, now, title, subtitle, items, index, title_color, lines=(), footer=""):
    u = h / 720
    px = _scale(h, 2)
    ui.rect(0, 0, w, h, (0, 0, 0, 0.68))                          # dim the 3D scene behind
    ts = _scale(h, 6)
    while ui.text_width(title, ts) > 0.92 * w and ts > 1:
        ts -= 1
    flicker = 1.0 if math.sin(now * 23.0) * math.sin(now * 7.3) > -0.8 else 0.35   # failing-light flicker
    ui.text(title, w / 2, h * 0.14, ts, (title_color[0] * flicker, title_color[1] * flicker,
                                          title_color[2] * flicker, 1.0), align="center")
    y = h * 0.14 + 7 * ts + 14 * u
    if subtitle:
        ui.text(subtitle, w / 2, y, _fit(ui, subtitle, px + 1, w), GREY, align="center")
    y = h * 0.14 + 7 * ts + 70 * u
    for line in lines:
        ui.text(line, w / 2, y, _fit(ui, line, px + 1, w), WHITE, align="center")
        y += (7 * (px + 1) + 10 * u)
    isz = _scale(h, 3)
    y = max(y + 20 * u, h * 0.52)
    for i, item in enumerate(items):
        selected = i == index
        label = f"> {item} <" if selected else item
        ui.text(label, w / 2, y, _fit(ui, f"> {item} <", isz, w), WHITE if selected else GREY, align="center")
        y += 7 * isz + 16 * u
    if footer:
        ui.text(footer, w / 2, h - 40 * u, _fit(ui, footer, px, w), GREY, align="center")


def _clock(seconds):
    return f"{int(seconds) // 60:02d}:{int(seconds) % 60:02d}"


def draw_screen(ui, game, w, h, now, fps=None):
    """Draw whatever 2D layer belongs to the current game state."""
    state, world = game.state, game.world
    nav = "UP / DOWN + ENTER"
    if state == PLAYING:
        draw_hud(ui, game, w, h, now)
    elif state == MENU:
        if game.screen == "controls":
            draw_menu(ui, w, h, now, "CONTROLS", "", [], 0, WHITE, CONTROLS + [""] + STORY, "ENTER OR ESC - BACK")
        else:
            draw_menu(ui, w, h, now, "UNDERGROUND FACILITY", "ESCAPE THE CREATURE", game.items(), game.index,
                      (0.85, 0.12, 0.10), (), nav)
    elif state == PAUSED:
        draw_menu(ui, w, h, now, "PAUSED", "", game.items(), game.index, WHITE, (), nav + "   ESC - RESUME")
    elif state == ENDED:
        if game.won:
            subtitle = "NEXT: " + game.levels[game.level_index + 1]["name"] if game.has_next_level \
                else "YOU ESCAPED EVERY LEVEL - THE END"
            draw_menu(ui, w, h, now, "YOU ESCAPED", subtitle, game.items(), game.index, GREEN,
                      [f"{world.level_name} - TIME: {_clock(world.time_played)}"], nav)
        else:
            draw_menu(ui, w, h, now, "YOU DIED", "THE CREATURE GOT YOU", game.items(), game.index, RED,
                      [f"{world.level_name} - SURVIVED: {_clock(world.time_played)}",
                       f"KEYCARDS: {world.player.keycards}/{world.level.keycards_total}"], nav)
    if fps is not None:
        ui.text(f"FPS {int(fps)}", w - 16, 8, _scale(h, 2), GREEN, align="right")
