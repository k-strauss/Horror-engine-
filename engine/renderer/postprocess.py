"""Pipeline HDR de post-traitement : framebuffer, bloom et brouillard volumétrique."""
from __future__ import annotations

import ctypes
from array import array
import math

from OpenGL.GL import (
    GL_ARRAY_BUFFER, GL_STATIC_DRAW, GL_FLOAT, GL_FALSE,
    GL_VERTEX_SHADER, GL_FRAGMENT_SHADER, GL_COMPILE_STATUS, GL_LINK_STATUS,
    GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_DEPTH_ATTACHMENT, GL_FRAMEBUFFER_COMPLETE,
    GL_TEXTURE_2D, GL_TEXTURE0, GL_TEXTURE1, GL_TEXTURE2,
    GL_RGBA16F, GL_RGBA, GL_DEPTH_COMPONENT24, GL_DEPTH_COMPONENT,
    GL_LINEAR, GL_NEAREST, GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER,
    GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE,
    GL_COLOR_BUFFER_BIT, GL_DEPTH_BUFFER_BIT, GL_TRIANGLE_STRIP,
    GL_DEPTH_TEST, GL_BLEND, GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA,
    glCreateShader, glShaderSource, glCompileShader, glGetShaderiv, glGetShaderInfoLog, glDeleteShader,
    glCreateProgram, glAttachShader, glLinkProgram, glGetProgramiv, glGetProgramInfoLog, glDeleteProgram,
    glGetUniformLocation, glUseProgram, glUniform1i, glUniform1f, glUniform2f, glUniform3f, glUniformMatrix4fv,
    glGenFramebuffers, glBindFramebuffer, glFramebufferTexture2D, glCheckFramebufferStatus,
    glDeleteFramebuffers, glGenTextures, glBindTexture, glTexImage2D, glTexParameteri, glDeleteTextures,
    glGenVertexArrays, glBindVertexArray, glDeleteVertexArrays,
    glGenBuffers, glBindBuffer, glBufferData, glDeleteBuffers, glEnableVertexAttribArray,
    glVertexAttribPointer, glActiveTexture, glDrawArrays, glViewport, glClear,
    glClearColor, glEnable, glDisable, glDepthMask, glBlendFunc,
)

FULLSCREEN_VERTEX = """#version 330 core
layout(location=0) in vec2 a_position;
layout(location=1) in vec2 a_uv;
out vec2 v_uv;
void main() { v_uv = a_uv; gl_Position = vec4(a_position, 0.0, 1.0); }
"""

BLOOM_FRAGMENT = """#version 330 core
in vec2 v_uv;
uniform sampler2D u_source;
uniform vec2 u_texel_size;
uniform vec2 u_direction;
uniform float u_threshold;
uniform int u_extract;
out vec4 frag_color;
void main() {
    vec3 color = texture(u_source, v_uv).rgb;
    if (u_extract == 1) {
        float brightness = max(max(color.r, color.g), color.b);
        color *= max(brightness - u_threshold, 0.0) / max(brightness, 0.0001);
        frag_color = vec4(color, 1.0);
        return;
    }
    vec3 result = color * 0.227027;
    result += texture(u_source, v_uv + u_direction * u_texel_size * 1.384615).rgb * 0.316216;
    result += texture(u_source, v_uv - u_direction * u_texel_size * 1.384615).rgb * 0.316216;
    result += texture(u_source, v_uv + u_direction * u_texel_size * 3.230769).rgb * 0.070270;
    result += texture(u_source, v_uv - u_direction * u_texel_size * 3.230769).rgb * 0.070270;
    frag_color = vec4(result, 1.0);
}
"""

COMPOSITE_FRAGMENT = """#version 330 core
in vec2 v_uv;
uniform sampler2D u_scene;
uniform sampler2D u_bloom;
uniform sampler2D u_depth;
uniform mat4 u_inverse_view_projection;
uniform vec3 u_camera_position;
uniform vec3 u_fog_color;
uniform vec3 u_light_direction;
uniform float u_fog_density;
uniform float u_bloom_intensity;
uniform float u_time;
uniform int u_volumetric_enabled;
out vec4 frag_color;

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}
vec3 tone_map(vec3 x) {
    const float a=2.51, b=0.03, c=2.43, d=0.59, e=0.14;
    return clamp((x*(a*x+b))/(x*(c*x+d)+e), 0.0, 1.0);
}
void main() {
    vec3 scene_color = texture(u_scene, v_uv).rgb;
    vec3 bloom_color = texture(u_bloom, v_uv).rgb;
    vec3 color = scene_color + bloom_color * u_bloom_intensity;

    if (u_volumetric_enabled == 1) {
        float depth = texture(u_depth, v_uv).r;
        if (depth < 0.99999) {
            vec4 clip = vec4(v_uv * 2.0 - 1.0, depth * 2.0 - 1.0, 1.0);
            vec4 world_h = u_inverse_view_projection * clip;
            vec3 world_pos = world_h.xyz / max(abs(world_h.w), 0.00001) * sign(world_h.w);
            vec3 ray = world_pos - u_camera_position;
            float ray_length = length(ray);
            vec3 direction = ray / max(ray_length, 0.0001);
            float step_length = ray_length / 20.0;
            float optical_depth = 0.0;
            float illumination = 0.0;
            for (int i=0; i<20; ++i) {
                vec3 sample_pos = u_camera_position + direction * (float(i)+0.5) * step_length;
                float height_falloff = exp(-max(sample_pos.y, -8.0) * 0.055);
                float noise = 0.72 + 0.56 * hash31(floor(sample_pos * 1.7 + u_time * 0.035));
                float density = u_fog_density * height_falloff * noise;
                float attenuation = exp(-optical_depth);
                float phase = 0.35 + 0.65 * pow(max(dot(direction, normalize(-u_light_direction)), 0.0), 3.0);
                illumination += attenuation * density * phase * step_length;
                optical_depth += density * step_length;
            }
            float transmittance = exp(-optical_depth);
            vec3 scattering = u_fog_color * (1.0 - transmittance);
            scattering += vec3(1.0, 0.86, 0.68) * illumination * 0.055;
            color = color * transmittance + scattering;
        }
    }
    color = tone_map(max(color, vec3(0.0)));
    color = pow(color, vec3(1.0 / 2.2));
    frag_color = vec4(color, 1.0);
}
"""


class PostProcessPipeline:
    """Gère les cibles HDR et les passes bloom/volumétriques."""

    def __init__(self) -> None:
        self.initialized = False
        self.width = self.height = 0
        self.scene_fbo = self.scene_color = self.scene_depth = 0
        self.bloom_fbo_a = self.bloom_fbo_b = 0
        self.bloom_texture_a = self.bloom_texture_b = 0
        self.bloom_width = self.bloom_height = 0
        self.bloom_program = self.composite_program = 0
        self.vao = self.vbo = 0
        self._bloom_uniforms: dict[str, int] = {}
        self._composite_uniforms: dict[str, int] = {}

    @staticmethod
    def validate_settings(bloom_intensity: float, fog_density: float) -> tuple[float, float]:
        bloom, density = float(bloom_intensity), float(fog_density)
        if not math.isfinite(bloom) or not 0.0 <= bloom <= 5.0:
            raise ValueError("L'intensité du bloom doit être comprise entre 0 et 5.")
        if not math.isfinite(density) or not 0.0 <= density <= 2.0:
            raise ValueError("La densité volumétrique doit être comprise entre 0 et 2.")
        return bloom, density

    @staticmethod
    def _program(vertex_source: str, fragment_source: str) -> int:
        shaders = []
        program = 0
        try:
            for shader_type, source in ((GL_VERTEX_SHADER, vertex_source), (GL_FRAGMENT_SHADER, fragment_source)):
                shader = glCreateShader(shader_type)
                shaders.append(shader)
                glShaderSource(shader, source)
                glCompileShader(shader)
                if not glGetShaderiv(shader, GL_COMPILE_STATUS):
                    raise RuntimeError(f"Compilation du shader de post-traitement impossible : {glGetShaderInfoLog(shader)!r}")
            program = glCreateProgram()
            glAttachShader(program, shaders[0])
            glAttachShader(program, shaders[1])
            glLinkProgram(program)
            if not glGetProgramiv(program, GL_LINK_STATUS):
                raise RuntimeError(f"Liaison du shader de post-traitement impossible : {glGetProgramInfoLog(program)!r}")
            return program
        except Exception:
            if program:
                glDeleteProgram(program)
            raise
        finally:
            for shader in shaders:
                glDeleteShader(shader)

    def initialize(self) -> None:
        if self.initialized:
            return
        try:
            self.bloom_program = self._program(FULLSCREEN_VERTEX, BLOOM_FRAGMENT)
            self.composite_program = self._program(FULLSCREEN_VERTEX, COMPOSITE_FRAGMENT)
            self._bloom_uniforms = {name: glGetUniformLocation(self.bloom_program, name)
                                    for name in ("u_source", "u_texel_size", "u_direction", "u_threshold", "u_extract")}
            self._composite_uniforms = {name: glGetUniformLocation(self.composite_program, name)
                                        for name in ("u_scene", "u_bloom", "u_depth", "u_inverse_view_projection",
                                                     "u_camera_position", "u_fog_color", "u_light_direction",
                                                     "u_fog_density", "u_bloom_intensity", "u_time",
                                                     "u_volumetric_enabled")}
            vertices = array("f", (-1,-1,0,0, 1,-1,1,0, -1,1,0,1, 1,1,1,1))
            self.vao, self.vbo = glGenVertexArrays(1), glGenBuffers(1)
            glBindVertexArray(self.vao)
            glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
            glBufferData(GL_ARRAY_BUFFER, vertices, GL_STATIC_DRAW)
            glEnableVertexAttribArray(0)
            glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 16, None)
            glEnableVertexAttribArray(1)
            glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 16, ctypes.c_void_p(8))
            glBindVertexArray(0)
            self.initialized = True
        except Exception:
            self.shutdown()
            raise

    def _color_target(self, width: int, height: int) -> tuple[int, int]:
        texture = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, texture)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA16F, width, height, 0, GL_RGBA, GL_FLOAT, None)
        fbo = glGenFramebuffers(1)
        glBindFramebuffer(GL_FRAMEBUFFER, fbo)
        glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, texture, 0)
        if glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE:
            glDeleteFramebuffers(1, [fbo])
            glDeleteTextures(1, [texture])
            raise RuntimeError("Framebuffer HDR incomplet.")
        return fbo, texture

    def resize(self, width: int, height: int) -> None:
        if width <= 0 or height <= 0:
            raise ValueError("La taille du framebuffer doit être positive.")
        if (width, height) == (self.width, self.height):
            return
        self._delete_targets()
        self.width, self.height = width, height
        try:
            self.scene_fbo, self.scene_color = self._color_target(width, height)
            self.scene_depth = glGenTextures(1)
            glBindTexture(GL_TEXTURE_2D, self.scene_depth)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
            glTexImage2D(GL_TEXTURE_2D, 0, GL_DEPTH_COMPONENT24, width, height, 0,
                         GL_DEPTH_COMPONENT, GL_FLOAT, None)
            glBindFramebuffer(GL_FRAMEBUFFER, self.scene_fbo)
            glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D, self.scene_depth, 0)
            if glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE:
                raise RuntimeError("Framebuffer HDR avec profondeur incomplet.")
            self.bloom_width, self.bloom_height = max(1, width // 4), max(1, height // 4)
            self.bloom_fbo_a, self.bloom_texture_a = self._color_target(self.bloom_width, self.bloom_height)
            self.bloom_fbo_b, self.bloom_texture_b = self._color_target(self.bloom_width, self.bloom_height)
        except Exception:
            self._delete_targets()
            self.width = self.height = 0
            raise
        finally:
            glBindFramebuffer(GL_FRAMEBUFFER, 0)

    def begin_scene(self, width: int, height: int) -> None:
        if not self.initialized:
            self.initialize()
        self.resize(width, height)
        glBindFramebuffer(GL_FRAMEBUFFER, self.scene_fbo)
        glViewport(0, 0, width, height)
        glClearColor(0.008, 0.012, 0.02, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

    def _draw_bloom_pass(self, source: int, target_fbo: int, direction: tuple[float, float],
                         extract: bool) -> None:
        glBindFramebuffer(GL_FRAMEBUFFER, target_fbo)
        glViewport(0, 0, self.bloom_width, self.bloom_height)
        glDisable(GL_DEPTH_TEST)
        glUseProgram(self.bloom_program)
        glUniform1i(self._bloom_uniforms["u_source"], 0)
        glUniform2f(self._bloom_uniforms["u_texel_size"], 1.0/self.bloom_width, 1.0/self.bloom_height)
        glUniform2f(self._bloom_uniforms["u_direction"], *direction)
        glUniform1f(self._bloom_uniforms["u_threshold"], 1.0)
        glUniform1i(self._bloom_uniforms["u_extract"], int(extract))
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, source)
        glBindVertexArray(self.vao)
        glDrawArrays(GL_TRIANGLE_STRIP, 0, 4)

    def apply(self, width: int, height: int, elapsed_time: float, inverse_view_projection,
              camera_position, light_direction, fog_color, fog_density: float,
              bloom_intensity: float, volumetric_enabled: bool) -> None:
        bloom, density = self.validate_settings(bloom_intensity, fog_density)
        if not self.initialized or not self.scene_fbo:
            raise RuntimeError("Le framebuffer de scène n'est pas initialisé.")
        self._draw_bloom_pass(self.scene_color, self.bloom_fbo_a, (0.0, 0.0), True)
        self._draw_bloom_pass(self.bloom_texture_a, self.bloom_fbo_b, (1.0, 0.0), False)
        self._draw_bloom_pass(self.bloom_texture_b, self.bloom_fbo_a, (0.0, 1.0), False)
        glBindFramebuffer(GL_FRAMEBUFFER, 0)
        glViewport(0, 0, width, height)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glDisable(GL_DEPTH_TEST)
        glDisable(GL_BLEND)
        glDepthMask(False)
        glUseProgram(self.composite_program)
        for unit, name, texture in ((0, "u_scene", self.scene_color),
                                    (1, "u_bloom", self.bloom_texture_a),
                                    (2, "u_depth", self.scene_depth)):
            glActiveTexture(GL_TEXTURE0 + unit)
            glBindTexture(GL_TEXTURE_2D, texture)
            glUniform1i(self._composite_uniforms[name], unit)
        glUniformMatrix4fv(self._composite_uniforms["u_inverse_view_projection"], 1, GL_FALSE,
                           array("f", inverse_view_projection.to_opengl()))
        glUniform3f(self._composite_uniforms["u_camera_position"], *camera_position)
        glUniform3f(self._composite_uniforms["u_fog_color"], *fog_color)
        glUniform3f(self._composite_uniforms["u_light_direction"], *light_direction)
        glUniform1f(self._composite_uniforms["u_fog_density"], density)
        glUniform1f(self._composite_uniforms["u_bloom_intensity"], bloom)
        glUniform1f(self._composite_uniforms["u_time"], float(elapsed_time))
        glUniform1i(self._composite_uniforms["u_volumetric_enabled"], int(volumetric_enabled and density > 0.0))
        glBindVertexArray(self.vao)
        glDrawArrays(GL_TRIANGLE_STRIP, 0, 4)
        glBindVertexArray(0)
        glActiveTexture(GL_TEXTURE2)
        glBindTexture(GL_TEXTURE_2D, 0)
        glActiveTexture(GL_TEXTURE1)
        glBindTexture(GL_TEXTURE_2D, 0)
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, 0)
        glDepthMask(True)
        glEnable(GL_DEPTH_TEST)

    def _delete_targets(self) -> None:
        framebuffers = [value for value in (self.scene_fbo, self.bloom_fbo_a, self.bloom_fbo_b) if value]
        textures = [value for value in (self.scene_color, self.scene_depth, self.bloom_texture_a, self.bloom_texture_b) if value]
        if framebuffers:
            glDeleteFramebuffers(len(framebuffers), framebuffers)
        if textures:
            glDeleteTextures(len(textures), textures)
        self.scene_fbo = self.scene_color = self.scene_depth = 0
        self.bloom_fbo_a = self.bloom_fbo_b = 0
        self.bloom_texture_a = self.bloom_texture_b = 0
        self.width = self.height = self.bloom_width = self.bloom_height = 0

    def shutdown(self) -> None:
        self._delete_targets()
        for program in (self.bloom_program, self.composite_program):
            if program:
                glDeleteProgram(program)
        if self.vbo:
            glDeleteBuffers(1, [self.vbo])
        if self.vao:
            glDeleteVertexArrays(1, [self.vao])
        self.bloom_program = self.composite_program = self.vbo = self.vao = 0
        self._bloom_uniforms.clear()
        self._composite_uniforms.clear()
        self.initialized = False
