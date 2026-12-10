"""Every tunable number lives here, so you can tweak the game without digging through code."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Window
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
WINDOW_TITLE = "Underground Facility"
VSYNC = True

# Camera / player
FOV_DEGREES = 70.0
NEAR_PLANE = 0.05
FAR_PLANE = 100.0
MOUSE_SENSITIVITY = 0.0022
WALK_SPEED = 3.0
SPRINT_MULTIPLIER = 1.6
EYE_HEIGHT = 1.6
PLAYER_RADIUS = 0.3

# Level geometry
CELL_SIZE = 2.0
WALL_HEIGHT = 3.0

# Doors / interaction
DOOR_THICKNESS = 0.2
DOOR_OPEN_TIME = 0.8         # seconds to slide fully open
INTERACT_DISTANCE = 2.6      # how close you must be to press E

# Lighting
AMBIENT = 0.04              # very dark, so the flashlight matters
FLASHLIGHT_INNER_DEG = 10.0  # full-brightness cone
FLASHLIGHT_OUTER_DEG = 22.0  # soft edge fades out here
FLASHLIGHT_COLOR = (1.0, 0.95, 0.8)
FOG_DENSITY = 0.09

# Gameplay (Stage 3)
HEALTH_MAX = 100
MEDKIT_HEAL = 40
BATTERY_MAX = 100.0
BATTERY_DRAIN = 0.6          # percent per second while the flashlight is on (~170 s per full charge)
BATTERY_PICKUP = 35.0
BATTERY_LOW = 20.0           # below this the flashlight dims and flickers
PICKUP_RADIUS = 0.9
AMBIENT_POWERED = 0.10       # a bit brighter once the generator is running

# Monster AI (Stage 4)
MONSTER_PATROL_SPEED = 1.6
MONSTER_SEARCH_SPEED = 2.2
MONSTER_CHASE_SPEED = 3.4        # faster than walking (3.0), slower than sprinting (4.8)
MONSTER_SIGHT_LIGHT = 14.0       # how far it sees you when your flashlight is ON
MONSTER_SIGHT_DARK = 6.0         # ...and when the flashlight is OFF (darkness = stealth)
MONSTER_HEAR_SPRINT = 7.0        # it hears you sprinting through walls
MONSTER_HEAR_WALK = 2.0
MONSTER_ATTACK_RANGE = 1.2
MONSTER_DAMAGE = 20
MONSTER_ATTACK_COOLDOWN = 1.0
MONSTER_LOSE_TIME = 3.0          # seconds without noticing you before it gives up the chase
MONSTER_SEARCH_TIME = 4.0        # how long it looks around at the last place it saw you
MONSTER_PATROL_WAIT = 1.5
MONSTER_REPATH_INTERVAL = 0.4
MONSTER_GRACE = 10.0             # seconds at the start before it can notice you

# Atmosphere (Stage 5)
LAMP_RANGE = 6.5            # ceiling lamps light up to this distance
LAMP_STRENGTH = 1.6
LAMP_COLOR = (1.0, 0.92, 0.75)
LAMP_SURGE_TIME = 1.6       # lamps strobe for this long when the generator starts
AUDIO_ENABLED = True        # set False to play without sound
MASTER_VOLUME = 0.8

# Hiding spots (lockers)
MONSTER_LOCKER_CHECK_RADIUS = 5.0   # when it loses you, it checks lockers this close to where it stands
LOCKER_LOOK_LIMIT_DEG = 50.0        # how far you can turn your head while hiding

# Levels (played in this order). monster_speed multiplies all of the monster's speeds.
LEVELS = [
    {"file": "level1.txt", "name": "THE FACILITY", "monster_speed": 1.0},
    {"file": "level2.txt", "name": "THE LABS",     "monster_speed": 1.1},
    {"file": "level3.txt", "name": "THE DEEP",     "monster_speed": 1.2},
]

# Textures
TEXTURES_ENABLED = True     # False = flat colours with procedural lines (no Pillow / images needed)
