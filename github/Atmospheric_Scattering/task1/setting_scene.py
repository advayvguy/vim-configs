'''
note that we use quad only to define the boundaries of the screen,
here quad is used to make a rectangle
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

void main() {
    vec2 uv = (gl_FragCoord.xy / resolution) * 2.0 - 1.0;
    vec3 ray = normalize(cam_forward + uv.x * cam_right + uv.y * cam_up);
    color = vec4(ray*0.5 + 0.5, 1.0);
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

            f, r, u = self.camera.get_basis()
            glUniform2f(glGetUniformLocation(self.shader, "resolution"), self.width, self.height)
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