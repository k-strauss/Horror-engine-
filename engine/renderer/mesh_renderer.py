"""Rendu OpenGL 3.3 des maillages et repères du viewport."""
from __future__ import annotations
import ctypes
from array import array
from dataclasses import dataclass
import logging
import math
from pathlib import Path
import pygame
from OpenGL.GL import (
    GL_ARRAY_BUFFER, GL_DYNAMIC_DRAW, GL_ELEMENT_ARRAY_BUFFER, GL_FLOAT, GL_FALSE,
    GL_LINES, GL_STATIC_DRAW, GL_TRIANGLES, GL_UNSIGNED_INT,
    GL_FRONT_AND_BACK, GL_LINE, GL_FILL, GL_POLYGON_OFFSET_LINE,
    glBindBuffer, glBindVertexArray, glBufferData, glDeleteBuffers, glDeleteProgram,
    glDeleteVertexArrays, glDrawArrays, glDrawElements, glEnableVertexAttribArray,
    glPolygonMode, glLineWidth, glEnable, glDisable, glPolygonOffset,
    glGenBuffers, glGenVertexArrays, glGetUniformLocation, glUniform3f,
    glUniformMatrix4fv, glUseProgram, glVertexAttribPointer, glCreateProgram,
    glCreateShader, glShaderSource, glCompileShader, glGetShaderiv, glGetShaderInfoLog,
    glAttachShader, glLinkProgram, glGetProgramiv, glGetProgramInfoLog, glDeleteShader,
    GL_VERTEX_SHADER, GL_FRAGMENT_SHADER, GL_COMPILE_STATUS, GL_LINK_STATUS,
    GL_TEXTURE_2D, GL_TEXTURE0, GL_RGBA, GL_UNSIGNED_BYTE, GL_TEXTURE_MIN_FILTER,
    GL_TEXTURE_CUBE_MAP, GL_TEXTURE_CUBE_MAP_POSITIVE_X, GL_TEXTURE_CUBE_MAP_NEGATIVE_X,
    GL_TEXTURE_CUBE_MAP_POSITIVE_Y, GL_TEXTURE_CUBE_MAP_NEGATIVE_Y,
    GL_TEXTURE_CUBE_MAP_POSITIVE_Z, GL_TEXTURE_CUBE_MAP_NEGATIVE_Z, GL_TEXTURE_WRAP_R, GL_CLAMP_TO_EDGE,
    GL_RGB, GL_TEXTURE_MAX_LEVEL, GL_LINEAR_MIPMAP_LINEAR, glGenerateMipmap,
    GL_TEXTURE_MAG_FILTER, GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_LINEAR, GL_REPEAT,
    GL_NEAREST, GL_CLAMP_TO_BORDER, GL_TEXTURE_BORDER_COLOR,
    GL_LEQUAL, GL_LESS, GL_DEPTH_TEST, GL_BLEND, GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA,
    GL_POINTS, GL_TRIANGLE_STRIP, GL_PROGRAM_POINT_SIZE, glDepthFunc, glDepthMask, glBlendFunc,
    GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_DEPTH_COMPONENT24, GL_DEPTH_COMPONENT,
    GL_DEPTH_BUFFER_BIT, GL_FRAMEBUFFER_COMPLETE, GL_NONE, GL_POLYGON_OFFSET_FILL,
    glActiveTexture, glBindTexture, glDeleteTextures, glGenTextures, glTexImage2D,
    glTexParameteri, glTexParameterfv, glUniform1f, glUniform1i, glUniform2f,
    glGenFramebuffers, glBindFramebuffer, glFramebufferTexture2D,
    glCheckFramebufferStatus, glDrawBuffer, glReadBuffer, glViewport, glClear,
    glDeleteFramebuffers,
)
from engine.geometry import MeshData
from engine.material import Material
from engine.math import Matrix4, Vector3
from engine.renderer.environment import cubemap_faces_from_surface, procedural_cubemap_faces
from engine.renderer.postprocess import PostProcessPipeline

LOGGER = logging.getLogger("horror_engine.renderer")
VERTEX_SHADER = """#version 330 core
layout (location = 0) in vec3 a_position;
layout (location = 1) in vec3 a_normal;
layout (location = 2) in vec2 a_uv;
uniform mat4 u_model;
uniform mat4 u_view;
uniform mat4 u_projection;
out vec3 v_world_position;
out vec3 v_normal;
out vec2 v_uv;
out vec4 v_light_space_position;
uniform mat4 u_light_space;
void main() {
    vec4 world_position = u_model * vec4(a_position, 1.0);
    v_world_position = world_position.xyz;
    v_normal = mat3(transpose(inverse(u_model))) * a_normal;
    v_uv = a_uv;
    v_light_space_position = u_light_space * world_position;
    gl_Position = u_projection * u_view * world_position;
}
"""
FRAGMENT_SHADER = """#version 330 core
in vec3 v_world_position;
in vec3 v_normal;
in vec2 v_uv;
in vec4 v_light_space_position;
uniform vec3 u_color;
uniform sampler2D u_shadow_map;
uniform int u_shadows_enabled;
uniform samplerCube u_point_shadow_map;
uniform int u_point_shadow_enabled;
uniform vec3 u_point_shadow_position;
uniform float u_point_shadow_far_plane;
uniform vec3 u_camera_position;
uniform vec3 u_base_color;
uniform vec3 u_emissive;
uniform float u_metallic;
uniform float u_roughness;
uniform float u_ambient_strength;
uniform samplerCube u_environment_map;
uniform int u_environment_enabled;
uniform float u_environment_intensity;
uniform float u_environment_max_lod;
uniform vec3 u_light_direction;
uniform vec3 u_light_color;
uniform float u_light_intensity;
uniform int u_point_count;
uniform vec3 u_point_positions[8];
uniform vec3 u_point_colors[8];
uniform float u_point_intensities[8];
uniform float u_point_ranges[8];
uniform int u_has_texture;
uniform sampler2D u_albedo_texture;
uniform vec2 u_uv_tiling;
uniform int u_unlit;
uniform int u_fog_enabled;
uniform vec3 u_fog_color;
uniform float u_fog_start;
uniform float u_fog_end;
out vec4 frag_color;
const float PI = 3.14159265359;
float distribution_ggx(vec3 N, vec3 H, float roughness) {
    float a = roughness * roughness;
    float a2 = a * a;
    float NdotH = max(dot(N, H), 0.0);
    float denominator = NdotH * NdotH * (a2 - 1.0) + 1.0;
    return a2 / max(PI * denominator * denominator, 0.0001);
}
float geometry_schlick_ggx(float NdotV, float roughness) {
    float r = roughness + 1.0;
    float k = (r * r) / 8.0;
    return NdotV / max(NdotV * (1.0 - k) + k, 0.0001);
}
float geometry_smith(vec3 N, vec3 V, vec3 L, float roughness) {
    return geometry_schlick_ggx(max(dot(N,V),0.0), roughness) *
           geometry_schlick_ggx(max(dot(N,L),0.0), roughness);
}
vec3 fresnel_schlick(float cos_theta, vec3 F0) {
    return F0 + (1.0 - F0) * pow(clamp(1.0 - cos_theta, 0.0, 1.0), 5.0);
}
float calculate_shadow(vec4 light_space_position, vec3 N, vec3 L) {
    vec3 projected = light_space_position.xyz / max(light_space_position.w, 0.0001);
    projected = projected * 0.5 + 0.5;
    if (projected.z < 0.0 || projected.z > 1.0 || projected.x < 0.0 || projected.x > 1.0 ||
        projected.y < 0.0 || projected.y > 1.0) return 0.0;
    float bias = max(0.0015 * (1.0 - dot(N, L)), 0.00035);
    vec2 texel = 1.0 / vec2(textureSize(u_shadow_map, 0));
    float shadow = 0.0;
    for (int x = -1; x <= 1; ++x) {
        for (int y = -1; y <= 1; ++y) {
            float closest_depth = texture(u_shadow_map, projected.xy + vec2(x, y) * texel).r;
            shadow += projected.z - bias > closest_depth ? 1.0 : 0.0;
        }
    }
    return shadow / 9.0;
}
float calculate_point_shadow(vec3 world_position, vec3 normal) {
    vec3 fragment_to_light = world_position - u_point_shadow_position;
    float current_depth = length(fragment_to_light);
    if (current_depth <= 0.0001 || current_depth >= u_point_shadow_far_plane) return 0.0;
    float bias = max(0.06 * (1.0 - dot(normal, normalize(-fragment_to_light))), 0.025);
    vec3 sample_offset = normalize(fragment_to_light) * 0.012;
    float shadow = 0.0;
    shadow += current_depth - bias > texture(u_point_shadow_map, fragment_to_light + vec3(sample_offset.y, -sample_offset.z, sample_offset.x)).r * u_point_shadow_far_plane ? 1.0 : 0.0;
    shadow += current_depth - bias > texture(u_point_shadow_map, fragment_to_light + vec3(-sample_offset.z, sample_offset.x, sample_offset.y)).r * u_point_shadow_far_plane ? 1.0 : 0.0;
    shadow += current_depth - bias > texture(u_point_shadow_map, fragment_to_light + vec3(sample_offset.z, sample_offset.y, -sample_offset.x)).r * u_point_shadow_far_plane ? 1.0 : 0.0;
    shadow += current_depth - bias > texture(u_point_shadow_map, fragment_to_light + vec3(-sample_offset.x, -sample_offset.y, -sample_offset.z)).r * u_point_shadow_far_plane ? 1.0 : 0.0;
    return shadow * 0.25;
}
vec3 evaluate_light(vec3 N, vec3 V, vec3 L, vec3 radiance, vec3 albedo,
                    float metallic, float roughness) {
    vec3 half_sum = V + L;
    vec3 H = length(half_sum) > 0.0001 ? normalize(half_sum) : N;
    float NdotL = max(dot(N, L), 0.0);
    float NdotV = max(dot(N, V), 0.0);
    vec3 F0 = mix(vec3(0.04), albedo, metallic);
    vec3 F = fresnel_schlick(max(dot(H, V), 0.0), F0);
    float D = distribution_ggx(N, H, roughness);
    float G = geometry_smith(N, V, L, roughness);
    vec3 specular = (D * G * F) / max(4.0 * NdotV * NdotL, 0.001);
    vec3 kD = (vec3(1.0) - F) * (1.0 - metallic);
    return (kD * albedo / PI + specular) * radiance * NdotL;
}
void main() {
    if (u_unlit == 1) {
        frag_color = vec4(u_color, 1.0);
        return;
    }
    vec3 albedo = u_base_color;
    if (u_has_texture == 1) albedo *= texture(u_albedo_texture, v_uv * u_uv_tiling).rgb;
    vec3 N = normalize(v_normal);
    vec3 V = normalize(u_camera_position - v_world_position);
    float metallic = clamp(u_metallic, 0.0, 1.0);
    float roughness = clamp(u_roughness, 0.04, 1.0);
    vec3 result = albedo * u_ambient_strength + u_emissive;
    if (u_environment_enabled == 1) {
        vec3 F0 = mix(vec3(0.04), albedo, metallic);
        vec3 F = fresnel_schlick(max(dot(N, V), 0.0), F0);
        vec3 kD = (vec3(1.0) - F) * (1.0 - metallic);
        vec3 irradiance = pow(max(texture(u_environment_map, N).rgb, vec3(0.0)), vec3(2.2));
        vec3 reflected_direction = reflect(-V, N);
        vec3 prefiltered = pow(max(textureLod(
            u_environment_map, reflected_direction, roughness * u_environment_max_lod
        ).rgb, vec3(0.0)), vec3(2.2));
        result += (kD * albedo * irradiance + F * prefiltered) * u_environment_intensity;
    }
    vec3 directional_L = normalize(-u_light_direction);
    float shadow = u_shadows_enabled == 1 ? calculate_shadow(v_light_space_position, N, directional_L) : 0.0;
    result += evaluate_light(N, V, directional_L,
        u_light_color * u_light_intensity * (1.0 - shadow), albedo, metallic, roughness);
    for (int i = 0; i < u_point_count; ++i) {
        vec3 delta = u_point_positions[i] - v_world_position;
        float distance_to_light = length(delta);
        float attenuation = pow(clamp(1.0 - distance_to_light / u_point_ranges[i], 0.0, 1.0), 2.0);
        attenuation /= max(distance_to_light * distance_to_light, 0.25);
        if (distance_to_light > 0.0001) {
            float point_shadow = (i == 0 && u_point_shadow_enabled == 1) ? calculate_point_shadow(v_world_position, N) : 0.0;
            vec3 radiance = u_point_colors[i] * u_point_intensities[i] * attenuation * (1.0 - point_shadow);
            result += evaluate_light(N, V, delta / distance_to_light, radiance, albedo, metallic, roughness);
        }
    }
    result = result / (result + vec3(1.0));
    result = pow(max(result, vec3(0.0)), vec3(1.0 / 2.2));
    if (u_fog_enabled == 1) {
        float fog_amount = smoothstep(u_fog_start, u_fog_end, length(u_camera_position - v_world_position));
        vec3 fog_color_display = pow(max(u_fog_color, vec3(0.0)), vec3(1.0 / 2.2));
        result = mix(result, fog_color_display, fog_amount);
    }
    frag_color = vec4(result, 1.0);
}
"""

@dataclass(slots=True)
class _GpuMesh:
    vao: int
    vertex_buffer: int
    index_buffer: int
    index_count: int

DEPTH_VERTEX_SHADER = """#version 330 core
layout (location = 0) in vec3 a_position;
uniform mat4 u_model;
uniform mat4 u_light_space;
void main() {
    gl_Position = u_light_space * u_model * vec4(a_position, 1.0);
}
"""
DEPTH_FRAGMENT_SHADER = """#version 330 core
void main() { }
"""
POINT_DEPTH_VERTEX_SHADER = """#version 330 core
layout (location = 0) in vec3 a_position;
uniform mat4 u_model;
uniform mat4 u_light_space;
out vec3 v_world_position;
void main() {
    vec4 world_position = u_model * vec4(a_position, 1.0);
    v_world_position = world_position.xyz;
    gl_Position = u_light_space * world_position;
}
"""
POINT_DEPTH_FRAGMENT_SHADER = """#version 330 core
in vec3 v_world_position;
uniform vec3 u_light_position;
uniform float u_far_plane;
void main() {
    gl_FragDepth = length(v_world_position - u_light_position) / u_far_plane;
}
"""

SKYBOX_VERTEX_SHADER = """#version 330 core
layout (location = 0) in vec3 a_position;
uniform mat4 u_view;
uniform mat4 u_projection;
out vec3 v_direction;
void main() {
    v_direction = a_position;
    vec4 clip_position = u_projection * mat4(mat3(u_view)) * vec4(a_position, 1.0);
    gl_Position = clip_position.xyww;
}
"""
SKYBOX_FRAGMENT_SHADER = """#version 330 core
in vec3 v_direction;
uniform samplerCube u_skybox;
out vec4 frag_color;
void main() {
    vec3 color = texture(u_skybox, normalize(v_direction)).rgb;
    color = color / (color + vec3(1.0));
    color = pow(max(color, vec3(0.0)), vec3(1.0 / 2.2));
    frag_color = vec4(color, 1.0);
}
"""


PARTICLE_VERTEX_SHADER = """#version 330 core
layout (location = 0) in vec3 a_position;
layout (location = 1) in float a_size;
layout (location = 2) in vec3 a_color;
layout (location = 3) in float a_alpha;
uniform mat4 u_view;
uniform mat4 u_projection;
out vec3 v_color;
out float v_alpha;
void main() {
    gl_Position = u_projection * u_view * vec4(a_position, 1.0);
    gl_PointSize = clamp(a_size, 1.0, 24.0);
    v_color = a_color;
    v_alpha = a_alpha;
}
"""
PARTICLE_FRAGMENT_SHADER = """#version 330 core
in vec3 v_color;
in float v_alpha;
out vec4 frag_color;
void main() {
    vec2 centered = gl_PointCoord * 2.0 - 1.0;
    float radius = length(centered);
    float soft_edge = 1.0 - smoothstep(0.45, 1.0, radius);
    if (soft_edge <= 0.01) discard;
    frag_color = vec4(v_color, v_alpha * soft_edge);
}
"""
POST_VERTEX_SHADER = """#version 330 core
layout (location = 0) in vec2 a_position;
layout (location = 1) in vec2 a_uv;
out vec2 v_uv;
void main() {
    v_uv = a_uv;
    gl_Position = vec4(a_position, 0.0, 1.0);
}
"""
POST_FRAGMENT_SHADER = """#version 330 core
in vec2 v_uv;
uniform float u_time;
uniform float u_vignette;
uniform float u_grain;
out vec4 frag_color;
float random_value(vec2 point) {
    return fract(sin(dot(point, vec2(12.9898, 78.233)) + u_time * 17.0) * 43758.5453);
}
void main() {
    float edge = smoothstep(0.28, 0.78, distance(v_uv, vec2(0.5)));
    float vignette_alpha = edge * clamp(u_vignette, 0.0, 1.0) * 0.72;
    float noise = random_value(gl_FragCoord.xy) - 0.5;
    float grain_alpha = max(0.0, noise) * clamp(u_grain, 0.0, 0.25) * 2.0;
    float alpha = clamp(vignette_alpha + grain_alpha, 0.0, 0.8);
    frag_color = vec4(vec3(0.0), alpha);
}
"""

class MeshRenderer:
    """Compile les shaders, ombres directionnelles et buffers GPU des maillages."""
    def __init__(self) -> None:
        self.program = 0
        self._uniforms: dict[str, int] = {}
        self._meshes: dict[int, tuple[MeshData, _GpuMesh]] = {}
        self._textures: dict[str, int] = {}
        self._failed_textures: set[str] = set()
        self.shadow_resolution = 2048
        self.shadows_enabled = True
        self._shadow_fbo = 0
        self._shadow_texture = 0
        self._shadow_program = 0
        self._shadow_uniforms: dict[str, int] = {}
        self.point_shadow_resolution = 1024
        self._point_shadow_fbo = 0
        self._point_shadow_texture = 0
        self._point_shadow_program = 0
        self._point_shadow_uniforms: dict[str, int] = {}
        self.environment_texture = 0
        self.environment_resolution = 64
        self.environment_max_lod = 6.0
        self.environment_path: str | None = None
        self.environment_enabled = True
        self.environment_intensity = 0.35
        self._skybox_program = 0
        self._skybox_uniforms: dict[str, int] = {}
        self._skybox_vao = self._skybox_vbo = 0
        self._particle_program = self._particle_vao = self._particle_vbo = 0
        self._particle_uniforms: dict[str, int] = {}
        self._post_program = self._post_vao = self._post_vbo = 0
        self._post_uniforms: dict[str, int] = {}
        self.postprocess_pipeline = PostProcessPipeline()
        self.skybox_enabled = True
        self.fog_enabled = True
        self.fog_color = (0.035, 0.045, 0.065)
        self.fog_start = 8.0
        self.fog_end = 45.0
        self._grid_vao = self._grid_vbo = self._grid_vertex_count = 0
        self._gizmo_vao = self._gizmo_vbo = 0
        self.initialized = False

    @staticmethod
    def _compile_shader(shader_type: int, source: str) -> int:
        shader = glCreateShader(shader_type)
        glShaderSource(shader, source)
        glCompileShader(shader)
        if not glGetShaderiv(shader, GL_COMPILE_STATUS):
            message = glGetShaderInfoLog(shader)
            glDeleteShader(shader)
            raise RuntimeError(f"Échec de compilation du shader : {message!r}")
        return shader

    def initialize(self) -> None:
        if self.initialized:
            return
        vertex = fragment = program = 0
        try:
            vertex = self._compile_shader(GL_VERTEX_SHADER, VERTEX_SHADER)
            fragment = self._compile_shader(GL_FRAGMENT_SHADER, FRAGMENT_SHADER)
            program = glCreateProgram()
            glAttachShader(program, vertex)
            glAttachShader(program, fragment)
            glLinkProgram(program)
            if not glGetProgramiv(program, GL_LINK_STATUS):
                raise RuntimeError(f"Échec de liaison du programme shader : {glGetProgramInfoLog(program)!r}")
        except Exception:
            if program:
                glDeleteProgram(program)
            raise
        finally:
            if vertex:
                glDeleteShader(vertex)
            if fragment:
                glDeleteShader(fragment)
        self.program = program
        depth_vertex = depth_fragment = depth_program = 0
        try:
            depth_vertex = self._compile_shader(GL_VERTEX_SHADER, DEPTH_VERTEX_SHADER)
            depth_fragment = self._compile_shader(GL_FRAGMENT_SHADER, DEPTH_FRAGMENT_SHADER)
            depth_program = glCreateProgram()
            glAttachShader(depth_program, depth_vertex)
            glAttachShader(depth_program, depth_fragment)
            glLinkProgram(depth_program)
            if not glGetProgramiv(depth_program, GL_LINK_STATUS):
                raise RuntimeError(f"Échec de liaison du shader d'ombres : {glGetProgramInfoLog(depth_program)!r}")
        except Exception:
            if depth_program:
                glDeleteProgram(depth_program)
            glDeleteProgram(self.program)
            self.program = 0
            raise
        finally:
            if depth_vertex:
                glDeleteShader(depth_vertex)
            if depth_fragment:
                glDeleteShader(depth_fragment)
        self._shadow_program = depth_program
        self._shadow_uniforms = {
            "u_model": glGetUniformLocation(depth_program, "u_model"),
            "u_light_space": glGetUniformLocation(depth_program, "u_light_space"),
        }
        try:
            self._create_shadow_map()
            self._create_point_shadow_map()
        except Exception:
            if self._point_shadow_texture:
                glDeleteTextures(1, [self._point_shadow_texture])
                self._point_shadow_texture = 0
            if self._point_shadow_fbo:
                glDeleteFramebuffers(1, [self._point_shadow_fbo])
                self._point_shadow_fbo = 0
            glDeleteProgram(self._shadow_program)
            glDeleteProgram(self.program)
            self._shadow_program = self.program = 0
            raise
        uniform_names = (
            "u_model", "u_view", "u_projection", "u_light_space", "u_color", "u_camera_position",
            "u_base_color", "u_emissive", "u_metallic", "u_roughness",
            "u_ambient_strength", "u_light_direction", "u_light_color",
            "u_light_intensity", "u_point_count", "u_has_texture",
            "u_albedo_texture", "u_uv_tiling", "u_unlit", "u_shadow_map", "u_shadows_enabled",
            "u_point_shadow_map", "u_point_shadow_enabled", "u_point_shadow_position", "u_point_shadow_far_plane",
            "u_environment_map", "u_environment_enabled", "u_environment_intensity", "u_environment_max_lod",
            "u_fog_enabled", "u_fog_color", "u_fog_start", "u_fog_end",
        )
        self._uniforms = {name: glGetUniformLocation(program, name) for name in uniform_names}
        for index in range(8):
            for name in ("u_point_positions", "u_point_colors", "u_point_intensities", "u_point_ranges"):
                key = f"{name}[{index}]"
                self._uniforms[key] = glGetUniformLocation(program, key)
        glUseProgram(program)
        for name, unit in (("u_albedo_texture", 0), ("u_shadow_map", 1), ("u_point_shadow_map", 2), ("u_environment_map", 3)):
            glUniform1i(self._uniforms[name], unit)
        glUseProgram(0)
        point_vertex = point_fragment = point_program = 0
        try:
            point_vertex = self._compile_shader(GL_VERTEX_SHADER, POINT_DEPTH_VERTEX_SHADER)
            point_fragment = self._compile_shader(GL_FRAGMENT_SHADER, POINT_DEPTH_FRAGMENT_SHADER)
            point_program = glCreateProgram()
            glAttachShader(point_program, point_vertex)
            glAttachShader(point_program, point_fragment)
            glLinkProgram(point_program)
            if not glGetProgramiv(point_program, GL_LINK_STATUS):
                raise RuntimeError(f"Échec de liaison du shader cubemap : {glGetProgramInfoLog(point_program)!r}")
        except Exception:
            if point_program:
                glDeleteProgram(point_program)
            glDeleteProgram(self._shadow_program)
            glDeleteProgram(self.program)
            self._shadow_program = self.program = 0
            raise
        finally:
            if point_vertex:
                glDeleteShader(point_vertex)
            if point_fragment:
                glDeleteShader(point_fragment)
        self._point_shadow_program = point_program
        self._point_shadow_uniforms = {
            "u_model": glGetUniformLocation(point_program, "u_model"),
            "u_light_space": glGetUniformLocation(point_program, "u_light_space"),
            "u_light_position": glGetUniformLocation(point_program, "u_light_position"),
            "u_far_plane": glGetUniformLocation(point_program, "u_far_plane"),
        }
        self._create_default_environment()
        self._create_skybox()
        self._create_visual_effects()
        self._create_grid()
        self._gizmo_vao = glGenVertexArrays(1)
        self._gizmo_vbo = glGenBuffers(1)
        glBindVertexArray(self._gizmo_vao)
        glBindBuffer(GL_ARRAY_BUFFER, self._gizmo_vbo)
        glBufferData(GL_ARRAY_BUFFER, 6 * 3 * 4, None, GL_DYNAMIC_DRAW)
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 12, None)
        glBindVertexArray(0)
        self.postprocess_pipeline.initialize()
        self.initialized = True
        LOGGER.info("Renderer de maillages OpenGL initialisé.")

    @staticmethod
    def _matrix_data(matrix: Matrix4) -> array:
        return array("f", matrix.to_opengl())

    def _set_matrix(self, name: str, matrix: Matrix4) -> None:
        glUniformMatrix4fv(self._uniforms[name], 1, GL_FALSE, self._matrix_data(matrix))

    @staticmethod
    def _vertex_data(mesh: MeshData) -> array:
        if mesh.normals:
            normals = mesh.normals
        else:
            accumulators = [Vector3.ZERO for _ in mesh.positions]
            for offset in range(0, len(mesh.indices), 3):
                ia, ib, ic = mesh.indices[offset:offset + 3]
                a, b, c = mesh.positions[ia], mesh.positions[ib], mesh.positions[ic]
                normal = (b - a).cross(c - a).normalized()
                for index in (ia, ib, ic):
                    accumulators[index] = accumulators[index] + normal
            normals = tuple(item.normalized() for item in accumulators)
        values = array("f")
        for index, (position, normal) in enumerate(zip(mesh.positions, normals)):
            uv = mesh.uvs[index] if mesh.uvs else (0.0, 0.0)
            values.extend((*position.to_tuple(), *normal.to_tuple(), *uv))
        return values

    def _upload_mesh(self, mesh: MeshData) -> _GpuMesh:
        vao, vertex_buffer, index_buffer = glGenVertexArrays(1), glGenBuffers(1), glGenBuffers(1)
        try:
            glBindVertexArray(vao)
            glBindBuffer(GL_ARRAY_BUFFER, vertex_buffer)
            glBufferData(GL_ARRAY_BUFFER, self._vertex_data(mesh), GL_STATIC_DRAW)
            glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, index_buffer)
            glBufferData(GL_ELEMENT_ARRAY_BUFFER, array("I", mesh.indices), GL_STATIC_DRAW)
            glEnableVertexAttribArray(0)
            glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 32, None)
            glEnableVertexAttribArray(1)
            glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, 32, ctypes.c_void_p(12))
            glEnableVertexAttribArray(2)
            glVertexAttribPointer(2, 2, GL_FLOAT, GL_FALSE, 32, ctypes.c_void_p(24))
            glBindVertexArray(0)
            return _GpuMesh(vao, vertex_buffer, index_buffer, len(mesh.indices))
        except Exception:
            glDeleteBuffers(2, [vertex_buffer, index_buffer])
            glDeleteVertexArrays(1, [vao])
            raise

    def _get_mesh(self, mesh: MeshData) -> _GpuMesh:
        key = id(mesh)
        cached = self._meshes.get(key)
        if cached is not None and cached[0] is mesh:
            return cached[1]
        gpu_mesh = self._upload_mesh(mesh)
        self._meshes[key] = (mesh, gpu_mesh)
        return gpu_mesh

    def _create_grid(self, extent: int = 20) -> None:
        values = array("f")
        for coordinate in range(-extent, extent + 1):
            values.extend((float(coordinate), 0.0, -float(extent), 0.0, 1.0, 0.0))
            values.extend((float(coordinate), 0.0, float(extent), 0.0, 1.0, 0.0))
            values.extend((-float(extent), 0.0, float(coordinate), 0.0, 1.0, 0.0))
            values.extend((float(extent), 0.0, float(coordinate), 0.0, 1.0, 0.0))
        self._grid_vao, self._grid_vbo = glGenVertexArrays(1), glGenBuffers(1)
        glBindVertexArray(self._grid_vao)
        glBindBuffer(GL_ARRAY_BUFFER, self._grid_vbo)
        glBufferData(GL_ARRAY_BUFFER, values, GL_STATIC_DRAW)
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 24, None)
        glEnableVertexAttribArray(1)
        glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, 24, ctypes.c_void_p(12))
        glBindVertexArray(0)
        self._grid_vertex_count = len(values) // 6

    def render_grid(self, view: Matrix4, projection: Matrix4) -> None:
        if not self.initialized:
            return
        glUseProgram(self.program)
        self._set_matrix("u_model", Matrix4.identity())
        self._set_matrix("u_view", view)
        self._set_matrix("u_projection", projection)
        glUniform3f(self._uniforms["u_color"], 0.20, 0.23, 0.27)
        glUniform1i(self._uniforms["u_unlit"], 1)
        glBindVertexArray(self._grid_vao)
        glDrawArrays(GL_LINES, 0, self._grid_vertex_count)
        glBindVertexArray(0)

    def draw_gizmo(
        self,
        position: Vector3,
        view: Matrix4,
        projection: Matrix4,
        size: float = 1.25,
        *,
        mode: str = "Déplacer",
        axes: tuple[Vector3, Vector3, Vector3] | None = None,
    ) -> None:
        """Dessine un gizmo visuellement distinct selon le mode actif."""
        if not self.initialized:
            return
        if mode not in ("Déplacer", "Tourner", "Échelle"):
            raise ValueError("Mode de gizmo inconnu.")
        if size <= 0:
            raise ValueError("La taille du gizmo doit être positive.")
        directions = axes or (Vector3.RIGHT, Vector3.UP, Vector3(0, 0, 1))
        colors = (
            (1.0, 0.18, 0.16),
            (0.25, 1.0, 0.30),
            (0.22, 0.48, 1.0),
        )
        glUseProgram(self.program)
        self._set_matrix("u_model", Matrix4.identity())
        self._set_matrix("u_view", view)
        self._set_matrix("u_projection", projection)
        glBindVertexArray(self._gizmo_vao)
        for axis, color in zip(directions, colors):
            direction = axis.normalized()
            if direction.length() <= 1e-8:
                continue
            end = position + direction * size
            vertices = array("f")
            if mode == "Tourner":
                # Le rayon reste visible pour offrir une poignée de glissement,
                # tandis que l'anneau indique le plan de rotation.
                vertices.extend((*position.to_tuple(), *end.to_tuple()))
                reference = Vector3.UP if abs(direction.dot(Vector3.UP)) < 0.9 else Vector3.RIGHT
                tangent = direction.cross(reference).normalized()
                bitangent = direction.cross(tangent).normalized()
                segments = 48
                for index in range(segments):
                    a = (2.0 * math.pi * index) / segments
                    b = (2.0 * math.pi * (index + 1)) / segments
                    p1 = position + (tangent * math.cos(a) + bitangent * math.sin(a)) * size
                    p2 = position + (tangent * math.cos(b) + bitangent * math.sin(b)) * size
                    vertices.extend((*p1.to_tuple(), *p2.to_tuple()))
            else:
                vertices.extend((*position.to_tuple(), *end.to_tuple()))
                if mode == "Déplacer":
                    reference = Vector3.UP if abs(direction.dot(Vector3.UP)) < 0.9 else Vector3.RIGHT
                    side = direction.cross(reference).normalized() * (size * 0.10)
                    back = end - direction * (size * 0.22)
                    vertices.extend((*end.to_tuple(), *(back + side).to_tuple()))
                    vertices.extend((*end.to_tuple(), *(back - side).to_tuple()))
                else:
                    reference = Vector3.UP if abs(direction.dot(Vector3.UP)) < 0.9 else Vector3.RIGHT
                    side = direction.cross(reference).normalized() * (size * 0.10)
                    marker_up = direction.cross(side.normalized()).normalized() * (size * 0.10)
                    vertices.extend((*end.to_tuple(), *(end + side).to_tuple()))
                    vertices.extend((*end.to_tuple(), *(end + marker_up).to_tuple()))
            glBindBuffer(GL_ARRAY_BUFFER, self._gizmo_vbo)
            glBufferData(GL_ARRAY_BUFFER, vertices, GL_DYNAMIC_DRAW)
            glUniform3f(self._uniforms["u_color"], *color)
            glUniform1i(self._uniforms["u_unlit"], 1)
            glDrawArrays(GL_LINES, 0, len(vertices) // 3)
        glBindVertexArray(0)

    def _create_shadow_map(self) -> None:
        """Alloue une texture de profondeur et un framebuffer dédiés aux ombres."""
        self._shadow_texture = glGenTextures(1)
        self._shadow_fbo = glGenFramebuffers(1)
        try:
            glBindTexture(GL_TEXTURE_2D, self._shadow_texture)
            glTexImage2D(
                GL_TEXTURE_2D, 0, GL_DEPTH_COMPONENT24,
                self.shadow_resolution, self.shadow_resolution, 0,
                GL_DEPTH_COMPONENT, GL_FLOAT, None,
            )
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_BORDER)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_BORDER)
            glTexParameterfv(GL_TEXTURE_2D, GL_TEXTURE_BORDER_COLOR, (1.0, 1.0, 1.0, 1.0))
            glBindFramebuffer(GL_FRAMEBUFFER, self._shadow_fbo)
            glFramebufferTexture2D(
                GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D, self._shadow_texture, 0
            )
            glDrawBuffer(GL_NONE)
            glReadBuffer(GL_NONE)
            status = glCheckFramebufferStatus(GL_FRAMEBUFFER)
            if status != GL_FRAMEBUFFER_COMPLETE:
                raise RuntimeError(f"Framebuffer des ombres incomplet : 0x{status:04X}")
        except Exception:
            if self._shadow_fbo:
                glDeleteFramebuffers(1, [self._shadow_fbo])
                self._shadow_fbo = 0
            if self._shadow_texture:
                glDeleteTextures(1, [self._shadow_texture])
                self._shadow_texture = 0
            raise
        finally:
            glBindFramebuffer(GL_FRAMEBUFFER, 0)
            glBindTexture(GL_TEXTURE_2D, 0)

    def render_shadow_map(
        self,
        mesh_instances: tuple[tuple[MeshData, Matrix4], ...] | list[tuple[MeshData, Matrix4]],
        light_space: Matrix4,
        viewport_size: tuple[int, int],
    ) -> bool:
        """Rend la profondeur de la scène depuis la lumière, à chaque image."""
        if not self.initialized or not self.shadows_enabled or not self._shadow_fbo:
            return False
        width, height = max(1, int(viewport_size[0])), max(1, int(viewport_size[1]))
        glBindFramebuffer(GL_FRAMEBUFFER, self._shadow_fbo)
        glViewport(0, 0, self.shadow_resolution, self.shadow_resolution)
        glClear(GL_DEPTH_BUFFER_BIT)
        glEnable(GL_POLYGON_OFFSET_FILL)
        glPolygonOffset(2.0, 4.0)
        try:
            glUseProgram(self._shadow_program)
            glUniformMatrix4fv(
                self._shadow_uniforms["u_light_space"], 1, GL_FALSE,
                self._matrix_data(light_space),
            )
            for mesh, model in mesh_instances:
                gpu_mesh = self._get_mesh(mesh)
                glUniformMatrix4fv(
                    self._shadow_uniforms["u_model"], 1, GL_FALSE,
                    self._matrix_data(model),
                )
                glBindVertexArray(gpu_mesh.vao)
                glDrawElements(GL_TRIANGLES, gpu_mesh.index_count, GL_UNSIGNED_INT, None)
        finally:
            glBindVertexArray(0)
            glDisable(GL_POLYGON_OFFSET_FILL)
            glBindFramebuffer(GL_FRAMEBUFFER, 0)
            glViewport(0, 0, width, height)
        return True

    def _create_point_shadow_map(self) -> None:
        """Alloue une cubemap de profondeur pour une lumière ponctuelle."""
        self._point_shadow_texture = glGenTextures(1)
        self._point_shadow_fbo = glGenFramebuffers(1)
        faces = (
            GL_TEXTURE_CUBE_MAP_POSITIVE_X, GL_TEXTURE_CUBE_MAP_NEGATIVE_X,
            GL_TEXTURE_CUBE_MAP_POSITIVE_Y, GL_TEXTURE_CUBE_MAP_NEGATIVE_Y,
            GL_TEXTURE_CUBE_MAP_POSITIVE_Z, GL_TEXTURE_CUBE_MAP_NEGATIVE_Z,
        )
        try:
            glBindTexture(GL_TEXTURE_CUBE_MAP, self._point_shadow_texture)
            for face in faces:
                glTexImage2D(face, 0, GL_DEPTH_COMPONENT24, self.point_shadow_resolution,
                             self.point_shadow_resolution, 0, GL_DEPTH_COMPONENT, GL_FLOAT, None)
            glTexParameteri(GL_TEXTURE_CUBE_MAP, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
            glTexParameteri(GL_TEXTURE_CUBE_MAP, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
            glTexParameteri(GL_TEXTURE_CUBE_MAP, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
            glTexParameteri(GL_TEXTURE_CUBE_MAP, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
            glTexParameteri(GL_TEXTURE_CUBE_MAP, GL_TEXTURE_WRAP_R, GL_CLAMP_TO_EDGE)
            glBindFramebuffer(GL_FRAMEBUFFER, self._point_shadow_fbo)
            glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT,
                                    GL_TEXTURE_CUBE_MAP_POSITIVE_X, self._point_shadow_texture, 0)
            glDrawBuffer(GL_NONE)
            glReadBuffer(GL_NONE)
            status = glCheckFramebufferStatus(GL_FRAMEBUFFER)
            if status != GL_FRAMEBUFFER_COMPLETE:
                raise RuntimeError(f"Framebuffer de cubemap incomplet : 0x{status:04X}")
        except Exception:
            if self._point_shadow_fbo:
                glDeleteFramebuffers(1, [self._point_shadow_fbo])
                self._point_shadow_fbo = 0
            if self._point_shadow_texture:
                glDeleteTextures(1, [self._point_shadow_texture])
                self._point_shadow_texture = 0
            raise
        finally:
            glBindFramebuffer(GL_FRAMEBUFFER, 0)
            glBindTexture(GL_TEXTURE_CUBE_MAP, 0)

    def render_point_shadow_map(self, mesh_instances, light_position: Vector3,
                                far_plane: float, viewport_size: tuple[int, int]) -> bool:
        """Rend les six faces de la cubemap de profondeur d'une lumière ponctuelle."""
        if not self.initialized or not self.shadows_enabled or not self._point_shadow_fbo:
            return False
        from engine.renderer.shadows import point_shadow_matrices
        matrices = point_shadow_matrices(light_position, 0.1, far_plane)
        width, height = max(1, int(viewport_size[0])), max(1, int(viewport_size[1]))
        faces = (
            GL_TEXTURE_CUBE_MAP_POSITIVE_X, GL_TEXTURE_CUBE_MAP_NEGATIVE_X,
            GL_TEXTURE_CUBE_MAP_POSITIVE_Y, GL_TEXTURE_CUBE_MAP_NEGATIVE_Y,
            GL_TEXTURE_CUBE_MAP_POSITIVE_Z, GL_TEXTURE_CUBE_MAP_NEGATIVE_Z,
        )
        glBindFramebuffer(GL_FRAMEBUFFER, self._point_shadow_fbo)
        glViewport(0, 0, self.point_shadow_resolution, self.point_shadow_resolution)
        glEnable(GL_POLYGON_OFFSET_FILL)
        glPolygonOffset(2.0, 4.0)
        try:
            glUseProgram(self._point_shadow_program)
            glUniform3f(self._point_shadow_uniforms["u_light_position"], *light_position.to_tuple())
            glUniform1f(self._point_shadow_uniforms["u_far_plane"], float(far_plane))
            for face, matrix in zip(faces, matrices):
                glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, face,
                                       self._point_shadow_texture, 0)
                status = glCheckFramebufferStatus(GL_FRAMEBUFFER)
                if status != GL_FRAMEBUFFER_COMPLETE:
                    raise RuntimeError(f"Face de cubemap incomplète : 0x{status:04X}")
                glClear(GL_DEPTH_BUFFER_BIT)
                glUniformMatrix4fv(self._point_shadow_uniforms["u_light_space"], 1, GL_FALSE,
                                   self._matrix_data(matrix))
                for mesh, model in mesh_instances:
                    gpu_mesh = self._get_mesh(mesh)
                    glUniformMatrix4fv(self._point_shadow_uniforms["u_model"], 1, GL_FALSE,
                                       self._matrix_data(model))
                    glBindVertexArray(gpu_mesh.vao)
                    glDrawElements(GL_TRIANGLES, gpu_mesh.index_count, GL_UNSIGNED_INT, None)
        finally:
            glBindVertexArray(0)
            glDisable(GL_POLYGON_OFFSET_FILL)
            glBindFramebuffer(GL_FRAMEBUFFER, 0)
            glViewport(0, 0, width, height)
        return True

    def _upload_environment_faces(self, faces: tuple[bytes, ...], resolution: int) -> int:
        texture = glGenTextures(1)
        targets = (
            GL_TEXTURE_CUBE_MAP_POSITIVE_X, GL_TEXTURE_CUBE_MAP_NEGATIVE_X,
            GL_TEXTURE_CUBE_MAP_POSITIVE_Y, GL_TEXTURE_CUBE_MAP_NEGATIVE_Y,
            GL_TEXTURE_CUBE_MAP_POSITIVE_Z, GL_TEXTURE_CUBE_MAP_NEGATIVE_Z,
        )
        try:
            glBindTexture(GL_TEXTURE_CUBE_MAP, texture)
            for target, pixels in zip(targets, faces):
                glTexImage2D(target, 0, GL_RGB, resolution, resolution, 0,
                             GL_RGB, GL_UNSIGNED_BYTE, pixels)
            glTexParameteri(GL_TEXTURE_CUBE_MAP, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
            glTexParameteri(GL_TEXTURE_CUBE_MAP, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_CUBE_MAP, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
            glTexParameteri(GL_TEXTURE_CUBE_MAP, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
            glTexParameteri(GL_TEXTURE_CUBE_MAP, GL_TEXTURE_WRAP_R, GL_CLAMP_TO_EDGE)
            glGenerateMipmap(GL_TEXTURE_CUBE_MAP)
            glTexParameteri(GL_TEXTURE_CUBE_MAP, GL_TEXTURE_MAX_LEVEL, 6)
        except Exception:
            glDeleteTextures(1, [texture])
            raise
        finally:
            glBindTexture(GL_TEXTURE_CUBE_MAP, 0)
        return texture

    def _create_skybox(self) -> None:
        """Crée le cube de fond utilisé pour afficher la cubemap."""
        vertex = fragment = program = 0
        try:
            vertex = self._compile_shader(GL_VERTEX_SHADER, SKYBOX_VERTEX_SHADER)
            fragment = self._compile_shader(GL_FRAGMENT_SHADER, SKYBOX_FRAGMENT_SHADER)
            program = glCreateProgram()
            glAttachShader(program, vertex)
            glAttachShader(program, fragment)
            glLinkProgram(program)
            if not glGetProgramiv(program, GL_LINK_STATUS):
                raise RuntimeError(f"Échec de liaison du shader skybox : {glGetProgramInfoLog(program)!r}")
            self._skybox_program = program
            self._skybox_uniforms = {
                "u_view": glGetUniformLocation(program, "u_view"),
                "u_projection": glGetUniformLocation(program, "u_projection"),
                "u_skybox": glGetUniformLocation(program, "u_skybox"),
            }
            vertices = array("f", (
                -1,-1,-1, 1,-1,-1, 1,1,-1, 1,1,-1, -1,1,-1, -1,-1,-1,
                -1,-1,1, 1,-1,1, 1,1,1, 1,1,1, -1,1,1, -1,-1,1,
                -1,1,1, -1,1,-1, -1,-1,-1, -1,-1,-1, -1,-1,1, -1,1,1,
                1,1,1, 1,1,-1, 1,-1,-1, 1,-1,-1, 1,-1,1, 1,1,1,
                -1,-1,-1, 1,-1,-1, 1,-1,1, 1,-1,1, -1,-1,1, -1,-1,-1,
                -1,1,-1, 1,1,-1, 1,1,1, 1,1,1, -1,1,1, -1,1,-1,
            ))
            self._skybox_vao = glGenVertexArrays(1)
            self._skybox_vbo = glGenBuffers(1)
            glBindVertexArray(self._skybox_vao)
            glBindBuffer(GL_ARRAY_BUFFER, self._skybox_vbo)
            glBufferData(GL_ARRAY_BUFFER, vertices, GL_STATIC_DRAW)
            glEnableVertexAttribArray(0)
            glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 12, None)
            glBindVertexArray(0)
        except Exception:
            if self._skybox_vbo:
                glDeleteBuffers(1, [self._skybox_vbo])
                self._skybox_vbo = 0
            if self._skybox_vao:
                glDeleteVertexArrays(1, [self._skybox_vao])
                self._skybox_vao = 0
            if program:
                glDeleteProgram(program)
            self._skybox_program = 0
            raise
        finally:
            if vertex:
                glDeleteShader(vertex)
            if fragment:
                glDeleteShader(fragment)

    def render_skybox(self, view: Matrix4, projection: Matrix4) -> bool:
        """Dessine le panorama en fond, indépendamment de la translation caméra."""
        if not self.initialized or not self.skybox_enabled or not self.environment_texture or not self._skybox_program:
            return False
        glDepthFunc(GL_LEQUAL)
        glDepthMask(False)
        try:
            glUseProgram(self._skybox_program)
            glUniformMatrix4fv(self._skybox_uniforms["u_view"], 1, GL_FALSE, self._matrix_data(view))
            glUniformMatrix4fv(self._skybox_uniforms["u_projection"], 1, GL_FALSE, self._matrix_data(projection))
            glUniform1i(self._skybox_uniforms["u_skybox"], 0)
            glActiveTexture(GL_TEXTURE0)
            glBindTexture(GL_TEXTURE_CUBE_MAP, self.environment_texture)
            glBindVertexArray(self._skybox_vao)
            glDrawArrays(GL_TRIANGLES, 0, 36)
        finally:
            glBindVertexArray(0)
            glBindTexture(GL_TEXTURE_CUBE_MAP, 0)
            glDepthMask(True)
            glDepthFunc(GL_LESS)
        return True

    def _create_visual_effects(self) -> None:
        """Prépare les shaders et buffers GPU des particules et du post-traitement."""
        created_programs = []
        shaders = []
        try:
            for vertex_source, fragment_source in (
                (PARTICLE_VERTEX_SHADER, PARTICLE_FRAGMENT_SHADER),
                (POST_VERTEX_SHADER, POST_FRAGMENT_SHADER),
            ):
                vertex = self._compile_shader(GL_VERTEX_SHADER, vertex_source)
                shaders.append(vertex)
                fragment = self._compile_shader(GL_FRAGMENT_SHADER, fragment_source)
                shaders.append(fragment)
                program = glCreateProgram()
                created_programs.append(program)
                glAttachShader(program, vertex)
                glAttachShader(program, fragment)
                glLinkProgram(program)
                if not glGetProgramiv(program, GL_LINK_STATUS):
                    raise RuntimeError(f"Échec de liaison d'un shader d'effet : {glGetProgramInfoLog(program)!r}")
            self._particle_program, self._post_program = created_programs
            self._particle_uniforms = {
                "u_view": glGetUniformLocation(self._particle_program, "u_view"),
                "u_projection": glGetUniformLocation(self._particle_program, "u_projection"),
            }
            self._post_uniforms = {
                "u_time": glGetUniformLocation(self._post_program, "u_time"),
                "u_vignette": glGetUniformLocation(self._post_program, "u_vignette"),
                "u_grain": glGetUniformLocation(self._post_program, "u_grain"),
            }
            self._particle_vao = glGenVertexArrays(1)
            self._particle_vbo = glGenBuffers(1)
            glBindVertexArray(self._particle_vao)
            glBindBuffer(GL_ARRAY_BUFFER, self._particle_vbo)
            glBufferData(GL_ARRAY_BUFFER, 8 * 4, None, GL_DYNAMIC_DRAW)
            stride = 8 * 4
            glEnableVertexAttribArray(0)
            glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, stride, None)
            glEnableVertexAttribArray(1)
            glVertexAttribPointer(1, 1, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(12))
            glEnableVertexAttribArray(2)
            glVertexAttribPointer(2, 3, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(16))
            glEnableVertexAttribArray(3)
            glVertexAttribPointer(3, 1, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(28))
            glBindVertexArray(0)
            post_vertices = array("f", (
                -1.0, -1.0, 0.0, 0.0,
                 1.0, -1.0, 1.0, 0.0,
                -1.0,  1.0, 0.0, 1.0,
                 1.0,  1.0, 1.0, 1.0,
            ))
            self._post_vao = glGenVertexArrays(1)
            self._post_vbo = glGenBuffers(1)
            glBindVertexArray(self._post_vao)
            glBindBuffer(GL_ARRAY_BUFFER, self._post_vbo)
            glBufferData(GL_ARRAY_BUFFER, post_vertices, GL_STATIC_DRAW)
            glEnableVertexAttribArray(0)
            glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 16, None)
            glEnableVertexAttribArray(1)
            glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 16, ctypes.c_void_p(8))
            glBindVertexArray(0)
        except Exception:
            for program in created_programs:
                glDeleteProgram(program)
            for vao in (self._particle_vao, self._post_vao):
                if vao:
                    glDeleteVertexArrays(1, [vao])
            for buffer_id in (self._particle_vbo, self._post_vbo):
                if buffer_id:
                    glDeleteBuffers(1, [buffer_id])
            self._particle_program = self._post_program = 0
            self._particle_vao = self._post_vao = 0
            self._particle_vbo = self._post_vbo = 0
            raise
        finally:
            for shader in shaders:
                glDeleteShader(shader)

    def begin_scene_capture(self, width: int, height: int) -> None:
        """Redirige le rendu de la scène vers le framebuffer HDR."""
        if not self.initialized:
            raise RuntimeError("Le renderer doit être initialisé avant la capture HDR.")
        self.postprocess_pipeline.begin_scene(width, height)

    def composite_scene(self, width: int, height: int, elapsed_time: float,
                        inverse_view_projection: Matrix4, camera_position,
                        light_direction, fog_color, fog_density: float,
                        bloom_intensity: float, volumetric_enabled: bool) -> None:
        """Compose la scène HDR, le bloom et le brouillard volumétrique."""
        self.postprocess_pipeline.apply(
            width, height, elapsed_time, inverse_view_projection,
            camera_position, light_direction, fog_color, fog_density,
            bloom_intensity, volumetric_enabled,
        )

    def render_particles(self, particles, view: Matrix4, projection: Matrix4) -> int:
        """Dessine les particules transparentes en conservant le test de profondeur."""
        if not self.initialized or not self._particle_program or not particles:
            return 0
        data = array("f", particles)
        if len(data) % 8:
            raise ValueError("Les données de particules doivent contenir huit valeurs par sommet.")
        count = len(data) // 8
        glEnable(GL_BLEND)
        glEnable(GL_PROGRAM_POINT_SIZE)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(False)
        try:
            glUseProgram(self._particle_program)
            glUniformMatrix4fv(self._particle_uniforms["u_view"], 1, GL_FALSE, self._matrix_data(view))
            glUniformMatrix4fv(self._particle_uniforms["u_projection"], 1, GL_FALSE, self._matrix_data(projection))
            glBindBuffer(GL_ARRAY_BUFFER, self._particle_vbo)
            glBufferData(GL_ARRAY_BUFFER, data, GL_DYNAMIC_DRAW)
            glBindVertexArray(self._particle_vao)
            glDrawArrays(GL_POINTS, 0, count)
        finally:
            glBindVertexArray(0)
            glBindBuffer(GL_ARRAY_BUFFER, 0)
            glDepthMask(True)
            glDisable(GL_BLEND)
            glDisable(GL_PROGRAM_POINT_SIZE)
        return count

    def render_postprocess(self, width: int, height: int, elapsed_time: float,
                           vignette: float, grain: float) -> bool:
        """Applique un vignettage et un grain subtils sur le viewport."""
        if not self.initialized or not self._post_program or width <= 0 or height <= 0:
            return False
        if not (0.0 <= vignette <= 1.0 and 0.0 <= grain <= 0.25):
            raise ValueError("Paramètres de post-traitement hors limites.")
        if vignette == 0.0 and grain == 0.0:
            return False
        glDisable(GL_DEPTH_TEST)
        glDepthMask(False)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        try:
            glUseProgram(self._post_program)
            glUniform1f(self._post_uniforms["u_time"], float(elapsed_time))
            glUniform1f(self._post_uniforms["u_vignette"], float(vignette))
            glUniform1f(self._post_uniforms["u_grain"], float(grain))
            glBindVertexArray(self._post_vao)
            glDrawArrays(GL_TRIANGLE_STRIP, 0, 4)
        finally:
            glBindVertexArray(0)
            glDisable(GL_BLEND)
            glDepthMask(True)
            glEnable(GL_DEPTH_TEST)
        return True

    def _create_default_environment(self) -> None:
        faces = procedural_cubemap_faces(self.environment_resolution)
        self.environment_texture = self._upload_environment_faces(faces, self.environment_resolution)
        self.environment_max_lod = math.log2(self.environment_resolution)

    def load_environment_map(self, image_path: str) -> None:
        """Charge un panorama équirectangulaire PNG/JPG et remplace l'environnement."""
        path = Path(image_path).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(f"Panorama d'environnement introuvable : {path}")
        surface = pygame.image.load(str(path)).convert()
        faces = cubemap_faces_from_surface(surface, self.environment_resolution)
        texture = self._upload_environment_faces(faces, self.environment_resolution)
        previous = self.environment_texture
        self.environment_texture = texture
        self.environment_path = str(path)
        self.environment_max_lod = math.log2(self.environment_resolution)
        if previous:
            glDeleteTextures(1, [previous])
        LOGGER.info("Environnement IBL chargé : %s", path)

    def _load_texture(self, texture_path: str) -> int:
        path = Path(texture_path).expanduser().resolve()
        key = str(path)
        cached = self._textures.get(key)
        if cached is not None:
            return cached
        if not path.is_file():
            raise FileNotFoundError(f"Texture introuvable : {path}")
        surface = pygame.image.load(str(path)).convert_alpha()
        pixels = pygame.image.tostring(surface, "RGBA", True)
        texture = glGenTextures(1)
        try:
            glBindTexture(GL_TEXTURE_2D, texture)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
            glTexImage2D(
                GL_TEXTURE_2D, 0, GL_RGBA, surface.get_width(), surface.get_height(),
                0, GL_RGBA, GL_UNSIGNED_BYTE, pixels,
            )
        except Exception:
            glDeleteTextures(1, [texture])
            raise
        self._textures[key] = texture
        return texture

    def draw(
        self,
        mesh: MeshData,
        model: Matrix4,
        view: Matrix4,
        projection: Matrix4,
        color: tuple[float, float, float] = (0.72, 0.76, 0.82),
        *,
        material: Material | None = None,
        camera_position: Vector3 = Vector3(0.0, 3.0, 8.0),
        directional_light: tuple[Vector3, tuple[float, float, float], float] | None = None,
        point_lights: tuple[tuple[Vector3, tuple[float, float, float], float, float], ...] = (),
        ambient_strength: float = 0.12,
        light_space: Matrix4 | None = None,
        shadows_enabled: bool | None = None,
        point_shadow_position: Vector3 | None = None,
        point_shadow_far_plane: float | None = None,
    ) -> None:
        if not self.initialized:
            raise RuntimeError("Le MeshRenderer doit être initialisé avec un contexte OpenGL actif.")
        surface = material or Material(base_color=color)
        if not isinstance(surface, Material):
            raise TypeError("draw attend un Material ou None.")
        surface.__post_init__()
        if not 0.0 <= ambient_strength <= 10.0:
            raise ValueError("L'éclairage ambiant doit être compris entre 0 et 10.")
        gpu_mesh = self._get_mesh(mesh)
        glUseProgram(self.program)
        self._set_matrix("u_model", model)
        self._set_matrix("u_view", view)
        self._set_matrix("u_projection", projection)
        self._set_matrix("u_light_space", light_space or Matrix4.identity())
        use_shadows = self.shadows_enabled if shadows_enabled is None else bool(shadows_enabled)
        use_shadows = use_shadows and light_space is not None and bool(self._shadow_texture)
        glUniform1i(self._uniforms["u_shadows_enabled"], 1 if use_shadows else 0)
        glUniform1i(self._uniforms["u_shadow_map"], 1)
        glActiveTexture(GL_TEXTURE0 + 1)
        glBindTexture(GL_TEXTURE_2D, self._shadow_texture if use_shadows else 0)
        use_point_shadows = (
            use_shadows and point_shadow_position is not None
            and point_shadow_far_plane is not None and bool(self._point_shadow_texture)
            and bool(point_lights)
        )
        glUniform1i(self._uniforms["u_point_shadow_enabled"], 1 if use_point_shadows else 0)
        glUniform1i(self._uniforms["u_point_shadow_map"], 2)
        glActiveTexture(GL_TEXTURE0 + 2)
        glBindTexture(GL_TEXTURE_CUBE_MAP, self._point_shadow_texture if use_point_shadows else 0)
        if use_point_shadows:
            glUniform3f(self._uniforms["u_point_shadow_position"], *point_shadow_position.to_tuple())
            glUniform1f(self._uniforms["u_point_shadow_far_plane"], float(point_shadow_far_plane))
        glActiveTexture(GL_TEXTURE0)
        glUniform1i(self._uniforms["u_unlit"], 0)
        glUniform3f(self._uniforms["u_camera_position"], *camera_position.to_tuple())
        glUniform3f(self._uniforms["u_base_color"], *surface.base_color)
        glUniform3f(self._uniforms["u_emissive"], *surface.emissive)
        glUniform1f(self._uniforms["u_metallic"], surface.metallic)
        glUniform1f(self._uniforms["u_roughness"], surface.roughness)
        glUniform1f(self._uniforms["u_ambient_strength"], ambient_strength)
        glUniform1i(self._uniforms["u_fog_enabled"], 1 if self.fog_enabled else 0)
        glUniform3f(self._uniforms["u_fog_color"], *self.fog_color)
        glUniform1f(self._uniforms["u_fog_start"], self.fog_start)
        glUniform1f(self._uniforms["u_fog_end"], self.fog_end)
        glUniform1i(self._uniforms["u_environment_map"], 3)
        glUniform1i(
            self._uniforms["u_environment_enabled"],
            1 if self.environment_enabled and self.environment_texture else 0,
        )
        glUniform1f(self._uniforms["u_environment_intensity"], self.environment_intensity)
        glUniform1f(self._uniforms["u_environment_max_lod"], self.environment_max_lod)
        glActiveTexture(GL_TEXTURE0 + 3)
        glBindTexture(GL_TEXTURE_CUBE_MAP, self.environment_texture)
        glActiveTexture(GL_TEXTURE0)
        if directional_light is None:
            direction, light_color, intensity = Vector3(-0.45, -0.85, -0.35), (1.0, 0.96, 0.88), 2.0
        else:
            direction, light_color, intensity = directional_light
        glUniform3f(self._uniforms["u_light_direction"], *direction.normalized().to_tuple())
        glUniform3f(self._uniforms["u_light_color"], *light_color)
        glUniform1f(self._uniforms["u_light_intensity"], intensity)
        selected_lights = point_lights[:8]
        glUniform1i(self._uniforms["u_point_count"], len(selected_lights))
        for index, (position, light_rgb, light_power, light_range) in enumerate(selected_lights):
            glUniform3f(self._uniforms[f"u_point_positions[{index}]"], *position.to_tuple())
            glUniform3f(self._uniforms[f"u_point_colors[{index}]"], *light_rgb)
            glUniform1f(self._uniforms[f"u_point_intensities[{index}]"], light_power)
            glUniform1f(self._uniforms[f"u_point_ranges[{index}]"], light_range)
        glUniform3f(self._uniforms["u_color"], *color)
        if surface.texture_path:
            try:
                texture = self._load_texture(surface.texture_path)
                glActiveTexture(GL_TEXTURE0)
                glBindTexture(GL_TEXTURE_2D, texture)
                glUniform1i(self._uniforms["u_albedo_texture"], 0)
                glUniform1i(self._uniforms["u_has_texture"], 1)
            except (OSError, pygame.error) as error:
                if surface.texture_path not in self._failed_textures:
                    LOGGER.warning("Texture ignorée (%s) : %s", surface.texture_path, error)
                    self._failed_textures.add(surface.texture_path)
                glUniform1i(self._uniforms["u_has_texture"], 0)
        else:
            glUniform1i(self._uniforms["u_has_texture"], 0)
        glUniform2f(self._uniforms["u_uv_tiling"], *surface.uv_tiling)
        glBindVertexArray(gpu_mesh.vao)
        glDrawElements(GL_TRIANGLES, gpu_mesh.index_count, GL_UNSIGNED_INT, None)
        glBindVertexArray(0)
        glActiveTexture(GL_TEXTURE0 + 1)
        glBindTexture(GL_TEXTURE_2D, 0)
        glActiveTexture(GL_TEXTURE0 + 3)
        glBindTexture(GL_TEXTURE_CUBE_MAP, 0)
        glActiveTexture(GL_TEXTURE0)

    def draw_outline(self, mesh: MeshData, model: Matrix4, view: Matrix4, projection: Matrix4,
                     color: tuple[float, float, float] = (1.0, 0.62, 0.12), line_width: float = 1.0) -> None:
        """Dessine le contour filaire du maillage sélectionné."""
        if not self.initialized:
            raise RuntimeError("Le MeshRenderer doit être initialisé avec un contexte OpenGL actif.")
        if not 0.5 <= line_width <= 8.0:
            raise ValueError("L'épaisseur du contour doit être comprise entre 0.5 et 8.")
        gpu_mesh = self._get_mesh(mesh)
        glUseProgram(self.program)
        self._set_matrix("u_model", model)
        self._set_matrix("u_view", view)
        self._set_matrix("u_projection", projection)
        glUniform3f(self._uniforms["u_color"], *color)
        glUniform1i(self._uniforms["u_unlit"], 1)
        glEnable(GL_POLYGON_OFFSET_LINE)
        glPolygonOffset(-1.0, -1.0)
        glPolygonMode(GL_FRONT_AND_BACK, GL_LINE)
        glLineWidth(line_width)
        try:
            glBindVertexArray(gpu_mesh.vao)
            glDrawElements(GL_TRIANGLES, gpu_mesh.index_count, GL_UNSIGNED_INT, None)
        finally:
            glBindVertexArray(0)
            glPolygonMode(GL_FRONT_AND_BACK, GL_FILL)
            glLineWidth(1.0)
            glDisable(GL_POLYGON_OFFSET_LINE)

    def shutdown(self) -> None:
        if not self.initialized:
            return
        for _, gpu in self._meshes.values():
            glDeleteBuffers(2, [gpu.vertex_buffer, gpu.index_buffer])
            glDeleteVertexArrays(1, [gpu.vao])
        self._meshes.clear()
        if self.environment_texture:
            glDeleteTextures(1, [self.environment_texture])
            self.environment_texture = 0
        if self._skybox_vbo:
            glDeleteBuffers(1, [self._skybox_vbo])
        if self._skybox_vao:
            glDeleteVertexArrays(1, [self._skybox_vao])
        if self._skybox_program:
            glDeleteProgram(self._skybox_program)
        self._skybox_vbo = self._skybox_vao = self._skybox_program = 0
        self._skybox_uniforms.clear()
        for buffer_id in (self._particle_vbo, self._post_vbo):
            if buffer_id:
                glDeleteBuffers(1, [buffer_id])
        for vao_id in (self._particle_vao, self._post_vao):
            if vao_id:
                glDeleteVertexArrays(1, [vao_id])
        for program in (self._particle_program, self._post_program):
            if program:
                glDeleteProgram(program)
        self._particle_vbo = self._post_vbo = 0
        self._particle_vao = self._post_vao = 0
        self._particle_program = self._post_program = 0
        self._particle_uniforms.clear()
        self._post_uniforms.clear()
        self.postprocess_pipeline.shutdown()
        if self._textures:
            glDeleteTextures(len(self._textures), list(self._textures.values()))
        self._textures.clear()
        self._failed_textures.clear()
        for buffer_id in (self._grid_vbo, self._gizmo_vbo):
            if buffer_id:
                glDeleteBuffers(1, [buffer_id])
        for vao_id in (self._grid_vao, self._gizmo_vao):
            if vao_id:
                glDeleteVertexArrays(1, [vao_id])
        if self._point_shadow_texture:
            glDeleteTextures(1, [self._point_shadow_texture])
        if self._point_shadow_fbo:
            glDeleteFramebuffers(1, [self._point_shadow_fbo])
        if self._point_shadow_program:
            glDeleteProgram(self._point_shadow_program)
        self._point_shadow_texture = self._point_shadow_fbo = self._point_shadow_program = 0
        self._point_shadow_uniforms.clear()
        if self._shadow_texture:
            glDeleteTextures(1, [self._shadow_texture])
        if self._shadow_fbo:
            glDeleteFramebuffers(1, [self._shadow_fbo])
        if self._shadow_program:
            glDeleteProgram(self._shadow_program)
        self._shadow_texture = self._shadow_fbo = self._shadow_program = 0
        self._shadow_uniforms.clear()
        if self.program:
            glDeleteProgram(self.program)
        self.program = self._grid_vao = self._grid_vbo = 0
        self._gizmo_vao = self._gizmo_vbo = 0
        self._grid_vertex_count = 0
        self.initialized = False
