"""Package the game as an app that starts with a double-click: no terminal, and no Python needed to run it.

    .venv/bin/pip install pyinstaller          (on Windows also: pillow, for the program's icon)
    .venv/bin/python build_app.py
    .venv/bin/python tests/check_app.py        (optional: starts the result, invisibly, to see that it runs)

The app is written to dist/: "Peloponnesian War.app" on macOS, and on Windows a folder "Peloponnesian War"
with the program inside it. GitHub builds both this way for every release (.github/workflows/build.yml).
"""
import os
import shutil
import subprocess
import sys
import tempfile

NAME = "Peloponnesian War"
HERE = os.path.dirname(os.path.abspath(__file__))


def icon_file(folder):
    """The game's own icon, drawn by the game itself: an .icns file on macOS, and elsewhere a .png, which
    PyInstaller turns into a Windows icon when Pillow is installed."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")  # only drawing to memory: no window is opened
    import pygame

    import peloponnesian_wars as pw
    big = pw.app_icon(1024)
    if sys.platform != "darwin":
        png = os.path.join(folder, "icon.png")
        pygame.image.save(pygame.transform.smoothscale(big, (256, 256)), png)
        return png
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
    if sys.platform in ("darwin", "win32"):
        command += ["--icon", icon_file(work)]
    subprocess.run(command + [os.path.join(HERE, "peloponnesian_wars.py")], check=True, cwd=HERE)
    shutil.rmtree(work, ignore_errors=True)
    built = os.path.join(HERE, "dist", NAME + (".app" if sys.platform == "darwin" else ""))
    if sys.platform == "darwin":  # PyInstaller also leaves the app's contents as a plain folder: one copy is enough
        shutil.rmtree(os.path.join(HERE, "dist", NAME), ignore_errors=True)
    print(f"\nBuilt: {built}")


if __name__ == "__main__":
    main()
