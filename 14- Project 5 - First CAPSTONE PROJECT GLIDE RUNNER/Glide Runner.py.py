# ============================================================================
# GLIDE RUNNER — FULL CODE (Lectures 39–46 combined)
# A side-scrolling "thread the gap" arcade game built with pygame.
# Follows the layered-build approach: background → obstacles → drone physics
# ============================================================================

"""
Glide Runner – Complete Arcade Game
A side-scrolling "thread the gap" arcade game built with pygame.
Features: Star parallax, obstacle generation, drone physics, procedural sound effects, 
high score persistence, and state management (running/game-over).
"""

import os
import sys
import random
import math
import numpy as np
import pygame


# ─── CONSTANTS (Single Source of Truth) ──────────────────────────────────────
WIDTH, HEIGHT = 480, 720
BASE_HEIGHT = 40
GRAVITY = 0.5
BOOST_STRENGTH = -8
SCROLL_SPEED = 3
GAP_HEIGHT = 170
SPAWN_INTERVAL_MS = 1500

# Color Palette
SKY_TOP = (10, 12, 28)
BASE_COLOR = (40, 30, 25)
DRONE_COLOR = (90, 200, 255)
THRUSTER_COLOR = (255, 210, 90)
ASTEROID_COLOR = (110, 95, 120)
TEXT_COLOR = (240, 240, 250)

HIGH_SCORE_FILE = "highscore.txt"


# ─── INITIALIZATION ──────────────────────────────────────────────────────
pygame.init()
pygame.mixer.init(frequency=44100, size=-16, channels=2)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Glide Runner")
clock = pygame.time.Clock()

# UI Fonts
big_font = pygame.font.SysFont("arial", 48)
font = pygame.font.SysFont("arial", 32)
small_font = pygame.font.SysFont("arial", 20)


# ─── AUDIO GENERATION (Procedural Sound Effects) ─────────────────────────────
def make_tone(frequency, duration_ms, volume=0.35):
    """Generate a sine wave tone with fade-in/out to prevent clicking artifacts."""
    sample_rate = 44100
    n_samples = int(sample_rate * duration_ms / 1000)
    t = np.linspace(0, duration_ms / 1000, n_samples, False)
    wave = np.sin(frequency * t * 2 * np.pi)
    
    # Apply linear fade-in and fade-out
    fade_len = max(1, int(n_samples * 0.1))
    wave[:fade_len] *= np.linspace(0, 1, fade_len)
    wave[-fade_len:] *= np.linspace(1, 0, fade_len)
    
    # Convert to signed 16-bit mono, then duplicate channels for stereo
    mono = np.int16(wave * volume * 32767)
    stereo = np.column_stack([mono, mono])
    return pygame.sndarray.make_sound(stereo)


boost_sound = make_tone(520, 90)
score_sound = make_tone(880, 120)
crash_sound = make_tone(130, 320, volume=0.4)


# ─── GAME CLASSES ──────────────────────────────────────────────────────────

class Star:
    """Parallax background stars that scroll at different speeds."""
    def __init__(self, layer):
        self.layer = layer
        self.radius = 1 if layer == 0 else 2
        self.speed = 0.4 if layer == 0 else 1.2
        self.reset(random.randint(0, WIDTH))

    def reset(self, x):
        self.x = x
        self.y = random.randint(0, HEIGHT - BASE_HEIGHT)

    def update(self):
        self.x -= self.speed
        if self.x < 0:
            self.reset(WIDTH)

    def draw(self, surface):
        pygame.draw.circle(surface, (255, 255, 255), (int(self.x), int(self.y)), self.radius)


class ObstacleColumn:
    """Vertical obstacle columns with a gap in the middle to thread through."""
    def __init__(self, x):
        self.x = x
        self.width = 60
        self.gap_y = random.randint(150, HEIGHT - BASE_HEIGHT - 150)
        self.gap_height = GAP_HEIGHT
        self.passed = False

    def update(self):
        self.x -= SCROLL_SPEED

    def off_screen(self):
        return self.x + self.width < 0

    def get_rects(self):
        """Return rects for the top and bottom obstacle segments."""
        top_height = self.gap_y - self.gap_height // 2
        top_rect = pygame.Rect(self.x, 0, self.width, top_height)
        bottom_top = self.gap_y + self.gap_height // 2
        bottom_rect = pygame.Rect(
            self.x, bottom_top,
            self.width, HEIGHT - BASE_HEIGHT - bottom_top
        )
        return top_rect, bottom_rect

    def draw(self, surface):
        top_rect, bottom_rect = self.get_rects()
        pygame.draw.rect(surface, ASTEROID_COLOR, top_rect, border_radius=6)
        pygame.draw.rect(surface, ASTEROID_COLOR, bottom_rect, border_radius=6)


class Drone:
    """Player-controlled drone with gravity, boosting, and rotation."""
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.radius = 14
        self.velocity_y = 0.0
        self.angle = 0.0
        
        # Create base shape for the drone body
        self.base_shape = pygame.Surface((40, 24), pygame.SRCALPHA)
        pygame.draw.polygon(self.base_shape, DRONE_COLOR, [(0, 12), (30, 0), (30, 24)])

    def boost(self):
        """Apply upward thrust."""
        self.velocity_y = BOOST_STRENGTH
        boost_sound.play()

    def update(self):
        """Update physics: gravity affects vertical velocity and rotation angle."""
        self.velocity_y += GRAVITY
        self.y += self.velocity_y
        # Target angle based on vertical velocity, clamped between -25° and 90°
        target_angle = max(-25, min(90, self.velocity_y * 4))
        self.angle += (target_angle - self.angle) * 0.2

    def get_rect(self):
        """Return a bounding rect for collision detection."""
        return pygame.Rect(self.x - self.radius, self.y - self.radius,
                            self.radius * 2, self.radius * 2)

    def draw(self, surface):
        """Draw the drone with an animated thruster flame."""
        frame = self.base_shape.copy()
        # Draw a thrust flame effect below the drone
        pygame.draw.polygon(frame, THRUSTER_COLOR, [(30, 8), (40, 12), (30, 16)])
        
        rotated = pygame.transform.rotate(frame, -self.angle)
        rect = rotated.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(rotated, rect)


# ─── HIGH SCORE MANAGEMENT ─────────────────────────────────────────────────

def load_high_score():
    """Load the best score from disk."""
    if not os.path.exists(HIGH_SCORE_FILE):
        return 0
    with open(HIGH_SCORE_FILE, "r") as f:
        content = f.read().strip()
        return int(content) if content.isdigit() else 0


def save_high_score(value):
    """Save the current score to disk."""
    with open(HIGH_SCORE_FILE, "w") as f:
        f.write(str(value))


# ─── GAME STATE MANAGEMENT ─────────────────────────────────────────────────

def new_game_state():
    """Initialize or reset game state objects."""
    return {
        "drone": Drone(120, HEIGHT // 2),
        "obstacles": [ObstacleColumn(WIDTH + 100)],
        "score": 0,
        "game_over": False,
        "last_spawn": pygame.time.get_ticks(),
    }


# ─── INITIALIZATION & PARALLAX BACKGROUND ────────────────────────────────

far_stars = [Star(0) for _ in range(40)]
near_stars = [Star(1) for _ in range(20)]
high_score = load_high_score()
state = new_game_state()


# ─── MAIN GAME LOOP ──────────────────────────────────────────────────────

running = True
while running:
    # Event Handling
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
            
        elif event.type == pygame.KEYDOWN:
            if not state["game_over"]:
                if event.key == pygame.K_SPACE or event.key == pygame.K_UP:
                    state["drone"].boost()
            else:  # Game Over screen
                if event.key == pygame.K_r:
                    state = new_game_state()

        elif event.type == pygame.MOUSEBUTTONDOWN and not state["game_over"]:
            state["drone"].boost()


    # Update Parallax Stars (always running)
    for star in far_stars + near_stars:
        star.update()


    # Game Logic (only when playing, not game over)
    if not state["game_over"]:
        drone = state["drone"]
        
        # Physics & Movement
        drone.update()
        
        # Spawn Obstacles
        now = pygame.time.get_ticks()
        if now - state["last_spawn"] > SPAWN_INTERVAL_MS:
            state["obstacles"].append(ObstacleColumn(WIDTH + 20))
            state["last_spawn"] = now

        # Update & Cull Obstacles
        for obstacle in state["obstacles"]:
            obstacle.update()
        state["obstacles"] = [o for o in state["obstacles"] if not o.off_screen()]

        # Collision Detection (Drone vs Obstacles)
        drone_rect = drone.get_rect()
        for obstacle in state["obstacles"]:
            top_rect, bottom_rect = obstacle.get_rects()
            
            if drone_rect.colliderect(top_rect) or drone_rect.colliderect(bottom_rect):
                state["game_over"] = True
                crash_sound.play()
                
            # Score increment when passing an obstacle
            if not obstacle.passed and obstacle.x + obstacle.width < drone.x:
                obstacle.passed = True
                state["score"] += 1
                score_sound.play()

        # Collision Detection (Drone vs Ground/Ceiling)
        if drone.y - drone.radius <= 0 or drone.y + drone.radius >= HEIGHT - BASE_HEIGHT:
            state["game_over"] = True
            crash_sound.play()


    # ─── RENDERING ───────────────────────────────────────────────────────
    screen.fill(SKY_TOP)

    # Draw Stars (back to front)
    for star in far_stars:
        star.draw(screen)
    for star in near_stars:
        star.draw(screen)

    # Draw Obstacles
    for obstacle in state["obstacles"]:
        obstacle.draw(screen)

    # Draw Drone
    state["drone"].draw(screen)

    # Draw Ground
    pygame.draw.rect(screen, BASE_COLOR, (0, HEIGHT - BASE_HEIGHT, WIDTH, BASE_HEIGHT))


    # ─── UI OVERLAY ──────────────────────────────────────────────────────
    score_surface = big_font.render(str(state["score"]), True, TEXT_COLOR)
    screen.blit(score_surface, (WIDTH // 2 - score_surface.get_width() // 2, 30))
    
    hs_surface = small_font.render(f"Best: {high_score}", True, TEXT_COLOR)
    screen.blit(hs_surface, (12, 12))

    if state["game_over"]:
        msg = font.render("GAME OVER", True, TEXT_COLOR)
        tip = small_font.render("Press R to try again", True, TEXT_COLOR)
        screen.blit(msg, (WIDTH // 2 - msg.get_width() // 2, HEIGHT // 2 - 30))
        screen.blit(tip, (WIDTH // 2 - tip.get_width() // 2, HEIGHT // 2 + 20))

    # Update High Score if needed
    if state["game_over"] and state["score"] > high_score:
        high_score = state["score"]
        save_high_score(high_score)


    pygame.display.flip()
    clock.tick(60)


pygame.quit()
sys.exit()
