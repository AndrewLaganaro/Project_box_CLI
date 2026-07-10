import sys
import threading
import time
import itertools



class ArrowAnimation:

    def __init__(self):

        self.running = False
        self.thread = None


    def start(self):

        self.running = True

        self.thread = threading.Thread(target = self._animate, daemon = True)

        self.thread.start()


    def stop(self):

        self.running = False

        if self.thread:

            self.thread.join(timeout=0.1)


    def _animate(self):
        # Definição dos frames
        frames = [
            ">     ",   # bloco 1 aceso
            "      ",   # pisca
            ">     ",   # bloco 1 aceso de novo
            "  >   ",   # bloco 2 aceso
            "      ",   # pisca
            "  >   ",   # bloco 2 aceso de novo
            "    > ",   # bloco 3 aceso
            "      ",   # pisca
            "    > ",   # bloco 3 aceso de novo
        ]

        for frame in itertools.cycle(frames):

            if not self.running:

                break

            sys.stdout.write("\r" + frame)

            sys.stdout.flush()

            time.sleep(0.02)


def blinky_blinky_input():

    anim = ArrowAnimation()

    anim.start()

    try:

        user_input = input("\r")

    finally:

        anim.stop()

        sys.stdout.write("\r> ")

        sys.stdout.flush()

    return user_input
