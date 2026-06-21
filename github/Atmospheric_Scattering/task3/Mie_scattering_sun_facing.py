import numpy as np
import glfw
from OpenGL.GL import *
from OpenGL.GL.shaders import compileProgram, compileShader
import math

class Camera:
    def __init__(self):
        self.position = np.array([0.0, 0.0, 0.0])  # camera sits at the origin
        self.target = np.array([0.0, 1.0, 0.0])    # overwritten every frame by sun_dir
        self.up = np.array([0.0, 1.0, 0.0])

    def get_basis(self):
        f = self.target - self.position
        f = f / np.linalg.norm(f)
        # Avoid a degenerate cross product when looking straight up/down
        # (f nearly parallel to self.up) by switching to a different
        # reference axis in that case.
        r = np.cross(f, np.array([0.0, 0.0, 1.0])) if abs(f[1]) > 0.9 else np.cross(f, self.up)
        r = r / np.linalg.norm(r)
        u = np.cross(r, f)
        return f, r, u


VERTEX_SRC = """
#version 330 core
layout(location = 0) in vec2 pos;
void main() {
    gl_Position = vec4(pos, 0.0, 1.0);
}
"""

FRAGMENT_SRC = """
#version 330 core
out vec4 color;
uniform vec2 resolution;
uniform vec3 cam_forward;
uniform vec3 cam_right;
uniform vec3 cam_up;
uniform vec3 sun_dir;
uniform float sun_intensity;

const float PI = 3.14159265359;
const float R       = 6300e3;
const float H0       = 8e3;
const float R_outer  = R + 60e3;
const vec3 beta0 = vec3(5.8e-6, 13.5e-6, 33.1e-6);

// Mie scattering: aerosols (dust, pollution, water vapor) sit close to the
// ground (small scale height) and scatter all wavelengths ~equally (one
// scalar coefficient, not a vec3 like Rayleigh's beta0).
const float H0_mie    = 1.2e3;
const float beta_mie  = 21e-6;
const float g         = 0.76;   // Henyey-Greenstein asymmetry: forward-scattering dust

const int N_VIEW = 16;
const int N_SUN  = 16;

float get_height(float s, float sin_theta) {
    return sqrt(R*R + 2.0*R*s*sin_theta + s*s) - R;
}

float get_density(float h)     { return exp(-max(h, 0.0) / H0); }
float get_density_mie(float h) { return exp(-max(h, 0.0) / H0_mie); }

float distance_to_outer(float sin_theta) {
    float det = R_outer*R_outer - R*R*(1.0 - sin_theta*sin_theta);
    return -R*sin_theta + sqrt(max(det, 0.0));
}

float distance_to_radius(float sin_theta, float target_radius) {
    float det = target_radius*target_radius - R*R*(1.0 - sin_theta*sin_theta);
    return -R*sin_theta + sqrt(max(det, 0.0));
}

// Optical depth for BOTH species along the same sun-ward segment in one
// pass - rayleigh in .x, mie in .y. They share identical sample points Si.
vec2 integrate_density(float S, float sin_theta, float start_height) {
    float target_radius = R + start_height;
    float s_offset = distance_to_radius(sin_theta, target_radius);
    float dS = S / float(N_SUN);
    float depth_rayleigh = 0.0;
    float depth_mie = 0.0;
    for (int i = 0; i < N_SUN; i++) {
        float Si = s_offset + (float(i) + 0.5) * dS;
        float h = get_height(Si, sin_theta);
        depth_rayleigh += get_density(h) * dS;
        depth_mie += get_density_mie(h) * dS;
    }
    return vec2(depth_rayleigh, depth_mie);
}

float phase_rayleigh(float cos_theta) {
    return (3.0 / (16.0 * PI)) * (1.0 + cos_theta * cos_theta);
}

// Henyey-Greenstein phase function for Mie scattering - sharply
// forward-peaked for g close to 1, producing a bright haze/glow
// concentrated around the sun rather than a uniform sky glow.
float phase_mie(float cos_theta) {
    float g2 = g * g;
    return (1.0 - g2) / (4.0 * PI * pow(1.0 + g2 - 2.0 * g * cos_theta, 1.5));
}

void main() {
    vec3 world_up = vec3(0.0, 1.0, 0.0);
    vec3 forward = normalize(cam_forward);
    vec3 right = normalize(cross(forward, world_up));
    vec3 up = cross(right, forward);

    vec2 screen_uv = gl_FragCoord.xy / resolution;
    vec2 ray_uv = (screen_uv * 2.0 - 1.0) * vec2(resolution.x / resolution.y, 1.0);

    vec3 view_ray = normalize(forward + ray_uv.x * right + ray_uv.y * up);
    float view_sin_theta = dot(view_ray, world_up);

    if (view_sin_theta <= 0.0) {
        color = vec4(0.02, 0.02, 0.05, 1.0);
        return;
    }

    float S_total = distance_to_outer(view_sin_theta);
    float dS = S_total / float(N_VIEW);
    float cos_theta = dot(view_ray, sun_dir);
    float phase = phase_rayleigh(cos_theta);
    float phase_m = phase_mie(cos_theta);

    vec3 accumulated = vec3(0.0);
    float view_depth_so_far = 0.0;
    float view_depth_so_far_mie = 0.0;

    for (int i = 0; i < N_VIEW; i++) {
        float Si = (float(i) + 0.5) * dS;
        float h = get_height(Si, view_sin_theta);
        float density = get_density(h);
        float density_mie = get_density_mie(h);

        // Extinction sums both species' contributions before exponentiating.
        view_depth_so_far += density * dS;
        view_depth_so_far_mie += density_mie * dS;
        vec3 T_cam = exp(-beta0 * view_depth_so_far - beta_mie * view_depth_so_far_mie);

        float sun_sin_theta = max(dot(sun_dir, world_up), -0.05);
        float s_offset_to_Pi = distance_to_radius(sun_sin_theta, R + h);
        float S_sun = distance_to_outer(sun_sin_theta) - s_offset_to_Pi;
        vec2 sun_optical_depth = (dot(sun_dir, world_up) > -0.05) ? integrate_density(S_sun, sun_sin_theta, h) : vec2(1e6);
        vec3 T_sun = exp(-beta0 * sun_optical_depth.x - beta_mie * sun_optical_depth.y);

        // Rayleigh and Mie in-scattering both pass through the same shared
        // transmittance terms; only density/coefficient/phase differ per species.
        vec3 in_scatter = (beta0 * density * phase + beta_mie * density_mie * phase_m) * T_cam * T_sun;
        accumulated += in_scatter * dS;
    }

    vec3 result = accumulated * sun_intensity;
    result = result / (1.0 + result);
    color = vec4(pow(result, vec3(1.0/2.2)), 1.0);
}
"""


class Renderer:
    def __init__(self, width=900, height=600):
        glfw.init()
        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
        glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
        glfw.window_hint(glfw.OPENGL_FORWARD_COMPAT, GL_TRUE)

        self.width = width
        self.height = height
        self.window = glfw.create_window(width, height, "Sun Tracking Atmosphere", None, None)
        glfw.make_context_current(self.window)

        self.camera = Camera()
        self.shader = compileProgram(
            compileShader(VERTEX_SRC, GL_VERTEX_SHADER),
            compileShader(FRAGMENT_SRC, GL_FRAGMENT_SHADER),
            validate=False
        )

        quad = np.array([
            -1, -1,  1, -1,  1, 1,
            -1, -1,  1, 1, -1, 1,
        ], dtype=np.float32)

        self.vao = glGenVertexArrays(1)
        vbo = glGenBuffers(1)
        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, vbo)
        glBufferData(GL_ARRAY_BUFFER, quad.nbytes, quad, GL_STATIC_DRAW)
        glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 0, None)
        glEnableVertexAttribArray(0)

        self.sun_intensity = 22.0

    def get_sun_dir_for_time(self, t):
        # 24-hour cycle completes every 12 seconds of real time.
        # hour=6 -> east horizon, hour=12 -> straight up, hour=18 -> west horizon.
        hour = (t * 2.0) % 24.0
        angle = (hour - 12.0) / 12.0 * math.pi
        return np.array([0.0, math.cos(angle), math.sin(angle)])

    def render(self):
        while not glfw.window_should_close(self.window):
            glClear(GL_COLOR_BUFFER_BIT)
            glUseProgram(self.shader)

            fb_width, fb_height = glfw.get_framebuffer_size(self.window)
            glViewport(0, 0, fb_width, fb_height)

            # Camera always faces the sun: position stays at the origin,
            # target is set to the sun's direction every frame, so forward
            # (target - position) exactly equals sun_dir.
            sun_dir = self.get_sun_dir_for_time(glfw.get_time())
            self.camera.target = sun_dir

            f, r, u = self.camera.get_basis()

            glUniform2f(glGetUniformLocation(self.shader, "resolution"), fb_width, fb_height)
            glUniform3f(glGetUniformLocation(self.shader, "cam_forward"), *f)
            glUniform3f(glGetUniformLocation(self.shader, "cam_right"), *r)
            glUniform3f(glGetUniformLocation(self.shader, "cam_up"), *u)
            glUniform3f(glGetUniformLocation(self.shader, "sun_dir"), *sun_dir)
            glUniform1f(glGetUniformLocation(self.shader, "sun_intensity"), self.sun_intensity)

            glBindVertexArray(self.vao)
            glDrawArrays(GL_TRIANGLES, 0, 6)

            glfw.swap_buffers(self.window)
            glfw.poll_events()

        glfw.terminate()

if __name__ == '__main__':
    Renderer().render()