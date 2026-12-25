# ./games/flight_sim_demo/begin.py
# Gameloop handling for PyLE Demo: Flight Sim

from pygame import event as pyevent
from pygame import QUIT
from pylon.logger.log import LogLevel

def start_game(context, pygame_handler, moderngl_handler):
    while True:
        for event in pyevent.get():
            if event.type == QUIT:
                context.logger.log("Quitting game...", LogLevel.INFO)
                return
        
        try:
            pass # something that could raise an exception here
        except ValueError as e:
            context.logger.log(e, LogLevel.ERROR)

        pygame_handler.clock.tick(60)
    