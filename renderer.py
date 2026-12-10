"""All 3D drawing. Geometry is uploaded to the GPU once (VAO/VBO per mesh); every frame
it only sets uniforms and issues draw calls. The Renderer knows nothing about game rules:
give it a World and it draws it."""
import math
import os
import random
import glm
from OpenGL.GL import glClearColor, glClear, glEnable, glDisable, GL_DEPTH_TEST, GL_COLOR_BUFFER_BIT, \
    GL_DEPTH_BUFFER_BIT, GL_BLEND

import config
from engine.shader import Shader
from engine.mesh import Mesh
from engine.texture import TextureArray, load_layers
from game.geometry import TEXTURE_FILES
from game.level import Level
from game.items import KEYCARD, BATTERY, MEDKIT, build_pickup_geometry
from game.monster import CHASE, ATTACK
from game.monster_model import build_monster_body, build_monster_eyes
from game.lamps import build_lamp_fixture
from game.locker import build_locker_geometry

IDENTITY = glm.mat4(1.0)
MAX_LAMPS = 24                      # must match MAX_LAMPS in shaders/basic.frag


class LevelMeshes:
    """GPU meshes that belong to one level (built once, kept in a cache)."""
    def __init__(self, level):
        self.level_mesh = Mesh(level.build_geometry())
        glow = level.build_glow_geometry()
        self.glow_mesh = Mesh(glow) if len(glow) else None
        # one pair per door (locked = red, unlocked = blue), in the same order as level.doors
        self.door_meshes = [{True: Mesh(d.build_geometry(True)), False: Mesh(d.build_geometry(False))}
                            for d in level.doors]
        gen = level.generator
        if gen is not None:
            self.gen_body = Mesh(gen.build_body_geometry())
            self.gen_lamp = {False: Mesh(gen.build_lamp_geometry(False)), True: Mesh(gen.build_lamp_geometry(True))}


class Renderer:
    def __init__(self, vertex_path, fragment_path):
        self.shader = Shader(vertex_path, fragment_path)
        self._levels = {}                                    # level path -> LevelMeshes
        self.lamp_mesh = Mesh(build_lamp_fixture())
        self.locker_mesh = Mesh(build_locker_geometry())
        self.pickup_meshes = {k: Mesh(build_pickup_geometry(k)) for k in (KEYCARD, BATTERY, MEDKIT)}
        self.monster_body = Mesh(build_monster_body())
        self.monster_eyes = Mesh(build_monster_eyes())
        self.textures = self._load_textures()
        glEnable(GL_DEPTH_TEST)          # nearer surfaces hide farther ones
        glClearColor(0.0, 0.0, 0.0, 1.0)

    @staticmethod
    def _load_textures():
        """Returns a TextureArray, or None (then the game uses flat colours instead)."""
        if not config.TEXTURES_ENABLED:
            return None
        try:
            folder = os.path.join(config.BASE_DIR, "assets", "textures")
            return TextureArray(load_layers(TEXTURE_FILES, folder))
        except Exception as error:
            print(f"[textures] Not loaded ({error}). Using flat colours. Install Pillow: pip install Pillow")
            return None

    def draw(self, world, window, now):
        shader, level, player, camera, monster = self.shader, world.level, world.player, world.camera, world.monster
        lamps = level.lamps[:MAX_LAMPS]
        if world.level_path not in self._levels:
            self._levels[world.level_path] = LevelMeshes(level)
        meshes = self._levels[world.level_path]

        # camera shake when the monster is close or hits you
        shake = 0.02 * max(0.0, world.fear - 0.5) + 0.05 * player.hurt_amount
        jitter = glm.vec3(random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)) * shake

        glEnable(GL_DEPTH_TEST)
        glDisable(GL_BLEND)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        shader.use()
        shader.set_mat4("uView", camera.view_matrix(jitter))
        shader.set_mat4("uProjection", camera.projection_matrix(window.aspect))
        shader.set_vec3("uCamPos", camera.position)
        shader.set_vec3("uCamDir", camera.front)
        shader.set_float("uFlashlightPower", player.flashlight_power())
        shader.set_vec3("uFlashlightColor", config.FLASHLIGHT_COLOR)
        shader.set_float("uInnerCos", math.cos(math.radians(config.FLASHLIGHT_INNER_DEG)))
        shader.set_float("uOuterCos", math.cos(math.radians(config.FLASHLIGHT_OUTER_DEG)))
        shader.set_float("uAmbient", config.AMBIENT_POWERED if level.power_on else config.AMBIENT)
        shader.set_float("uFogDensity", config.FOG_DENSITY)
        shader.set_float("uCellSize", config.CELL_SIZE)
        shader.set_float("uHurt", player.hurt_amount)
        shader.set_float("uFear", world.fear)
        shader.set_float("uTime", now)
        shader.set_vec2("uResolution", (window.width, window.height))
        shader.set_int("uLampCount", len(lamps))
        if lamps:
            shader.set_vec3_array("uLampPos", [(l.x, l.y - 0.1, l.z) for l in lamps])
            shader.set_float_array("uLampLevel", [l.level for l in lamps])
        if self.textures is not None:
            self.textures.bind(0)
        shader.set_int("uTextures", 0)
        shader.set_float("uTexturesOn", 1.0 if self.textures is not None else 0.0)
        shader.set_float("uTexScale", 1.0 / config.CELL_SIZE)       # one texture repeat per map cell
        shader.set_vec3("uLampColor", config.LAMP_COLOR)
        shader.set_float("uLampRange", config.LAMP_RANGE)
        shader.set_float("uLampStrength", config.LAMP_STRENGTH)

        # static level: floor, ceiling, walls, furniture = ONE draw call
        shader.set_float("uEmissive", 0.0)
        shader.set_mat4("uModel", IDENTITY)
        meshes.level_mesh.draw()

        # lamp fixtures glow in step with their light level
        for lamp in lamps:
            shader.set_float("uEmissive", 1.4 * lamp.level)
            shader.set_mat4("uModel", glm.translate(IDENTITY, glm.vec3(lamp.x, lamp.y, lamp.z)))
            self.lamp_mesh.draw()
        shader.set_float("uEmissive", 0.0)

        # doors slide up by translating the model matrix
        for door, door_pair in zip(level.doors, meshes.door_meshes):
            shader.set_mat4("uModel", glm.translate(IDENTITY, glm.vec3(0, door.height_offset, 0)))
            door_pair[door.locked].draw()

        # lockers (the one we are hiding in is skipped so we can see out of it)
        for locker in level.lockers:
            if locker is player.hiding:
                continue
            shader.set_mat4("uModel", glm.translate(IDENTITY, glm.vec3(locker.cx, 0, locker.cz))
                            * glm.rotate(IDENTITY, -locker.yaw, glm.vec3(0, 1, 0)))
            self.locker_mesh.draw()

        # generator body + lamp (red = off, green = running)
        shader.set_mat4("uModel", IDENTITY)
        if level.generator is not None:
            meshes.gen_body.draw()
            shader.set_float("uEmissive", 1.0)
            meshes.gen_lamp[level.generator.active].draw()
        if meshes.glow_mesh is not None:                     # exit pad glows
            shader.set_float("uEmissive", 1.0)
            meshes.glow_mesh.draw()

        # pickups float, bob and spin; they glow so you can spot them in the dark
        shader.set_float("uEmissive", 0.7)
        for item in level.pickups:
            if item.collected:
                continue
            height = 0.95 + 0.08 * math.sin(now * 2.0 + item.phase)
            shader.set_mat4("uModel", glm.translate(IDENTITY, glm.vec3(item.x, height, item.z))
                            * glm.rotate(IDENTITY, now * 1.5 + item.phase, glm.vec3(0, 1, 0)))
            self.pickup_meshes[item.kind].draw()

        # the monster: dark body (only visible in your flashlight) + red eyes that pulse when hunting
        if monster is not None:
            bob = 0.05 * math.sin(now * 9.0) if monster.moving else 0.0
            shader.set_mat4("uModel", glm.translate(IDENTITY, glm.vec3(monster.x, bob, monster.z))
                            * glm.rotate(IDENTITY, -monster.heading, glm.vec3(0, 1, 0)))
            shader.set_float("uEmissive", 0.0)
            self.monster_body.draw()
            hunting = monster.state in (CHASE, ATTACK)
            shader.set_float("uEmissive", 1.6 + (0.9 * math.sin(now * 12.0) if hunting else 0.0))
            self.monster_eyes.draw()
