'''
color = background color * transmittence
now we give each pixel a base color of blue, then we calculate the transmittence and modify the color
'''
import numpy as np
import glfw
from OpenGL.GL import *
from OpenGL.GL.shaders import compileProgram, compileShader

class Camera:
    def __init__(self):
        self.position = np.array([0.0, 0.0, 0.5])
        self.target = np.array([0.0, 0.0, 0.0])
        self.up = np.array([0.0, 1.0, 0.0])

    def get_basis(self):
        f = self.target - self.position
        f = f / np.linalg.norm(f)
        r = np.cross(f, self.up)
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

const float R = 6300e3; //radius of the earth 
const float H0 = 8e3; //scale height
const float beta0 = 0.00001; //density at surface
const float N = 100; //we will be using 10 samples for integration
const float R_outer = R + H0;

//calculate height above sea level at a distance si along the ray 
float get_height(float Si, float sin_theta)
{
    return sqrt(R * R + 2.0 * R * Si * sin_theta + Si * Si) - R;
}

//calculate B(h)
float get_density(float h)
{
    return beta0 * exp(-h/H0);
}

//perform midpoint sum loop to get the total optical depth
float integrate_optical_depth(float S, float sin_theta)
{
    float dS = S / float(N);
    float optical_depth = 0.0;

    for(int i = 1; i <= N; i++)
    {
        float Si = float((2*i - 1)*S)/(2.0 * float(N));
        float h = get_height(Si, sin_theta);
        optical_depth += get_density(h)*dS;
    }
    return optical_depth;
}

float S_calculator(float sin_theta)
{
    float det = (R_outer * R_outer) - (R * R * (1.0 - sin_theta * sin_theta));
    float term1 = -1.0 * R * sin_theta;
    return term1 + sqrt(det);
}

void main() {
    vec3 world_up = vec3(0.0, 1.0, 0.0);
    vec3 forward = normalize(cam_forward);
    vec3 right = normalize(cross(forward, world_up));
    vec3 up = cross(right, forward);

    // 1. Get raw screen coordinates (0.0 to 1.0)
    vec2 screen_uv = gl_FragCoord.xy / resolution;
    
    // 2. Map coordinates for 3D raycasting (-1.0 to 1.0) and apply aspect ratio
    vec2 ray_uv = screen_uv * 2.0 - 1.0;
    ray_uv.x *= resolution.x / resolution.y;

    // 3. Calculate the ray direction using the aspect-corrected UVs
    vec3 ray = normalize(forward + ray_uv.x * right + ray_uv.y * up);
    float sin_theta = dot(ray, world_up);

    if (sin_theta > 0)
    {
        float S_total = S_calculator(sin_theta);
        float tau = integrate_optical_depth(S_total, sin_theta);
        float T = exp(-tau);

        vec3 base_color = vec3(0.2, 0.5, 1.0); //base color of blue 
        color = vec4(base_color*T, 1.0);
    }
    else //the ground
    {
        color = vec4(0.02, 0.02, 0.05, 1.0);
    }
}
"""


class Renderer:
    def __init__(self, width=800, height=600):
        glfw.init()
        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
        glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
        glfw.window_hint(glfw.OPENGL_FORWARD_COMPAT, GL_TRUE)

        self.width = width
        self.height = height
        self.window = glfw.create_window(width, height, "Atmosphere", None, None)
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

    def render(self):
        while not glfw.window_should_close(self.window):
            glClear(GL_COLOR_BUFFER_BIT)
            glUseProgram(self.shader)

            fb_width, fb_height = glfw.get_framebuffer_size(self.window)
            glViewport(0, 0, fb_width, fb_height)

            f, r, u = self.camera.get_basis()
            glUniform2f(glGetUniformLocation(self.shader, "resolution"), fb_width, fb_height)
            glUniform3f(glGetUniformLocation(self.shader, "cam_forward"), *f)
            glUniform3f(glGetUniformLocation(self.shader, "cam_right"), *r)
            glUniform3f(glGetUniformLocation(self.shader, "cam_up"), *u)

            glBindVertexArray(self.vao)
            glDrawArrays(GL_TRIANGLES, 0, 6)

            glfw.swap_buffers(self.window)
            glfw.poll_events()

        glfw.terminate()


if __name__ == '__main__':
    Renderer().render()