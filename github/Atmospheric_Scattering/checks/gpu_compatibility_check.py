import glfw
from OpenGL.GL import *

def main():
    if not glfw.init():
        raise RuntimeError("GLFW failed to initialize")

    # Tell GLFW we want OpenGL 3.3 core (minimum for modern shaders)
    glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
    glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
    glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
    glfw.window_hint(glfw.OPENGL_FORWARD_COMPAT, GL_TRUE)  # Required on macOS

    window = glfw.create_window(800, 600, "GL Check", None, None)
    if not window:
        glfw.terminate()
        raise RuntimeError("Window creation failed")

    glfw.make_context_current(window)

    print("Vendor:  ", glGetString(GL_VENDOR).decode())
    print("Renderer:", glGetString(GL_RENDERER).decode())
    print("Version: ", glGetString(GL_VERSION).decode())
    print("GLSL:    ", glGetString(GL_SHADING_LANGUAGE_VERSION).decode())

    glfw.destroy_window(window)
    glfw.terminate()

main()
