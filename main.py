"""Start Pahina 404:  python main.py"""

import sys

from pahina.game.app import App
from pahina.game.menus import TitleScene


def main():
    app = App()
    app.push(TitleScene(app))
    if "--smoke-test" in sys.argv:       # used to check a finished build: run 60 frames and leave
        for _ in range(60):
            app.update(1 / 60, app.read_input())
            app.draw()
        return 0
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
