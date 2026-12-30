import pygame
import time

def fade(start, end, duration_ms):
    for i in range(1, 11):
        pygame.mixer.music.set_volume(start + (end - start) * i / 10)
        time.sleep(duration_ms / 10000)