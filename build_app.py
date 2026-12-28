"""Package the game as an app that starts with a double-click: no terminal, and no Python needed to run it.

    .venv/bin/pip install pyinstaller
    .venv/bin/python build_app.py

The app is written to dist/. Made for macOS, where it has been built and started; on Windows or Linux the
same commands should produce dist/Peloponnesian War/ with a program inside it, but that is untried.
"""
import os
import shutil
import subprocess
import sys
import tempfile

NAME = "Peloponnesian War"
HERE = os.path.dirname(os.path.abspath(__file__))


def mac_icon(folder):
    """The game's own icon as a macOS .icns file, drawn by the game itself."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")  # only drawing to memory: no window is opened
    import pygame

    import peloponnesian_wars as pw
    big = pw.app_icon(1024)
    iconset = os.path.join(folder, "icon.iconset")
    os.makedirs(iconset)
    for size in (16, 32, 128, 256, 512):
        for scale, mark in ((1, ""), (2, "@2x")):
            image = pygame.transform.smoothscale(big, (size * scale, size * scale))
            pygame.image.save(image, os.path.join(iconset, f"icon_{size}x{size}{mark}.png"))
    icns = os.path.join(folder, "icon.icns")
    subprocess.run(["iconutil", "-c", "icns", iconset, "-o", icns], check=True)
    return icns


def main():
    work = tempfile.mkdtemp(prefix="pelop-build-")
    command = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed", "--name", NAME,
               "--distpath", os.path.join(HERE, "dist"), "--workpath", work, "--specpath", work]
    if sys.platform == "darwin":
        command += ["--icon", mac_icon(work)]
    subprocess.run(command + [os.path.join(HERE, "peloponnesian_wars.py")], check=True, cwd=HERE)
    shutil.rmtree(work, ignore_errors=True)
    built = os.path.join(HERE, "dist", NAME + (".app" if sys.platform == "darwin" else ""))
    if sys.platform == "darwin":  # PyInstaller also leaves the app's contents as a plain folder: one copy is enough
        shutil.rmtree(os.path.join(HERE, "dist", NAME), ignore_errors=True)
    print(f"\nBuilt: {built}")


if __name__ == "__main__":
    main()
