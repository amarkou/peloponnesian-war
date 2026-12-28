"""Start the packaged app with no window and no sound, and check that it reaches the game: it must make
its save folder and still be running a few seconds later. Run it after build_app.py.

    python tests/check_app.py

It uses a temporary home folder, so nothing of yours is touched.
"""
import os
import subprocess
import sys
import tempfile
import time

NAME = "Peloponnesian War"
DIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dist")


def main():
    program = {"darwin": os.path.join(DIST, NAME + ".app", "Contents", "MacOS", NAME),
               "win32": os.path.join(DIST, NAME, NAME + ".exe")}.get(sys.platform, os.path.join(DIST, NAME, NAME))
    home = tempfile.mkdtemp(prefix="pelop-check-")
    saves = {"darwin": os.path.join(home, "Library", "Application Support", NAME),
             "win32": os.path.join(home, NAME)}.get(sys.platform, os.path.join(home, ".local", "share", NAME))
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", HOME=home, USERPROFILE=home, APPDATA=home)
    app = subprocess.Popen([program], env=env)
    try:
        started = time.time()
        while not os.path.isdir(saves):  # made as the game's own code begins to run
            if app.poll() is not None:
                sys.exit(f"The packaged app exited at once (code {app.returncode}).")
            if time.time() - started > 180:
                sys.exit("The packaged app never got as far as making its save folder.")
            time.sleep(1)
        time.sleep(8)  # long enough to open its (invisible) window, build the map and draw the title screen
        if app.poll() is not None:
            sys.exit(f"The packaged app stopped just after starting (code {app.returncode}).")
    finally:
        if app.poll() is None:
            app.kill()
    print(f"The packaged app starts and keeps running ({time.time() - started - 8:.0f} s to load).")


if __name__ == "__main__":
    main()
