import pygame
import json
import time
import os

# Path to state file
STATE_FILE = os.path.join(os.path.dirname(__file__), "ghostly_state.json")

# Pygame setup
pygame.init()
info = pygame.display.Info()
WIDTH, HEIGHT = info.current_w, info.current_h
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
pygame.display.set_caption("Ghostly Visualizer")
clock = pygame.time.Clock()

# Colors
IDLE_COLOR = (0, 180, 255)
BG_COLOR = (0, 0, 0)

# Circle properties
radius = 80
pulse_speed = 0.5
max_radius = 180
min_radius = 70
growing = True
speaking = False

def read_state():
    try:
        with open(STATE_FILE, "r") as f:
            state = json.load(f)
            return state.get("speaking", False)
    except Exception:
        return False

running = True
while running:
    screen.fill(BG_COLOR)
    for event in pygame.event.get():
        if event.type == pygame.QUIT or (
            event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
        ):
            running = False

    speaking = read_state()

    # Adjust speed based on state
    if speaking:
        pulse_speed = 2.5
        max_radius = 250
        min_radius = 90
    else:
        pulse_speed = 0.5
        max_radius = 140
        min_radius = 70

    # Animate radius
    if growing:
        radius += pulse_speed
        if radius >= max_radius:
            growing = False
    else:
        radius -= pulse_speed
        if radius <= min_radius:
            growing = True

    # Draw glowing circle
    glow_surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    pygame.draw.circle(glow_surface, (*IDLE_COLOR, 40), (WIDTH//2, HEIGHT//2), int(radius * 1.6))
    pygame.draw.circle(glow_surface, (*IDLE_COLOR, 80), (WIDTH//2, HEIGHT//2), int(radius * 1.3))
    pygame.draw.circle(glow_surface, (*IDLE_COLOR, 180), (WIDTH//2, HEIGHT//2), int(radius))
    screen.blit(glow_surface, (0, 0))

    pygame.display.flip()
    clock.tick(60)
