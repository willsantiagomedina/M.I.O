import pygame
import json
import os
import random
import math
import time

# Path to state file
STATE_FILE = os.path.join(os.path.dirname(__file__), "mio_state.json")

# Pygame setup
pygame.init()
info = pygame.display.Info()
WIDTH, HEIGHT = info.current_w, info.current_h
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
pygame.display.set_caption("M.I.O. Visualizer")
clock = pygame.time.Clock()

# Colors
IDLE_COLOR = (0, 255, 150)
ACTIVE_COLOR = (0, 255, 255)
BG_COLOR = (0, 0, 0)
BINARY_COLOR = (0, 200, 100)
PARTICLE_COLOR = (100, 255, 200)

# Font for binary text
font = pygame.font.Font(None, 24)
small_font = pygame.font.Font(None, 18)

class BinaryRain:
    def __init__(self):
        self.drops = []
        self.create_drops()
    
    def create_drops(self):
        for _ in range(40):
            self.drops.append({
                'x': random.randint(0, WIDTH),
                'y': random.randint(-HEIGHT, 0),
                'speed': random.uniform(2, 5),
                'text': ''.join(random.choices('01', k=random.randint(20, 40))),
                'alpha': random.randint(80, 255)
            })
    
    def update(self, speaking):
        speed_multiplier = 4 if speaking else 1
        for drop in self.drops:
            drop['y'] += drop['speed'] * speed_multiplier
            if drop['y'] > HEIGHT:
                drop['y'] = random.randint(-200, -50)
                drop['x'] = random.randint(0, WIDTH)
                drop['text'] = ''.join(random.choices('01', k=random.randint(20, 40)))
                drop['alpha'] = random.randint(80, 255)
            
            # Randomly change some characters
            if random.random() < 0.1:
                pos = random.randint(0, len(drop['text']) - 1)
                drop['text'] = drop['text'][:pos] + random.choice('01') + drop['text'][pos+1:]
    
    def draw(self, surface):
        for drop in self.drops:
            color = BINARY_COLOR
            text_surf = small_font.render(drop['text'], True, color)
            text_surf.set_alpha(drop['alpha'])
            surface.blit(text_surf, (drop['x'], drop['y']))

class Particle:
    def __init__(self, x, y, vx=None, vy=None):
        self.x = x
        self.y = y
        self.vx = vx if vx is not None else random.uniform(-3, 3)
        self.vy = vy if vy is not None else random.uniform(-3, 3)
        self.life = 255
        self.decay = random.uniform(2, 6)
        self.size = random.uniform(2, 6)
        self.color = random.choice([PARTICLE_COLOR, ACTIVE_COLOR, IDLE_COLOR])
    
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= self.decay
        self.size *= 0.985
        self.vx *= 0.98
        self.vy *= 0.98
        return self.life > 0
    
    def draw(self, surface):
        if self.life > 0:
            alpha = max(0, int(self.life))
            color = (*self.color, alpha)
            pygame.draw.circle(surface, color[:3], (int(self.x), int(self.y)), max(1, int(self.size)))

class WaveEffect:
    def __init__(self):
        self.waves = []
        self.time = 0
    
    def add_wave(self, x, y, intensity=1.0):
        self.waves.append({
            'x': x,
            'y': y,
            'radius': 0,
            'intensity': intensity,
            'life': 255,
            'thickness': random.randint(2, 5)
        })
    
    def update(self):
        self.time += 0.1
        for wave in self.waves[:]:
            wave['radius'] += 4
            wave['life'] -= 3
            if wave['life'] <= 0:
                self.waves.remove(wave)
    
    def draw(self, surface):
        for wave in self.waves:
            if wave['life'] > 0:
                alpha = max(0, int(wave['life']))
                color = (*ACTIVE_COLOR, alpha // 2)
                pygame.draw.circle(surface, color[:3], (int(wave['x']), int(wave['y'])), 
                                 int(wave['radius']), wave['thickness'])

class DataGrid:
    def __init__(self):
        self.grid_size = 25
        self.cols = WIDTH // self.grid_size
        self.rows = HEIGHT // self.grid_size
        self.grid = [[0 for _ in range(self.cols)] for _ in range(self.rows)]
        self.time = 0
        self.wave_centers = []
        self.connections = []
        self.create_connections()
    
    def create_connections(self):
        for _ in range(25):
            self.connections.append({
                'start': (random.randint(0, self.cols-1), random.randint(0, self.rows-1)),
                'end': (random.randint(0, self.cols-1), random.randint(0, self.rows-1)),
                'strength': random.uniform(0.3, 1.0),
                'phase': random.uniform(0, math.pi * 2)
            })
    
    def update(self, speaking):
        self.time += 0.1
        intensity = 0.5 if speaking else 0.1
        
        # Create wave propagation
        if speaking and random.random() < 0.4:
            self.wave_centers.append({
                'x': WIDTH // 2 // self.grid_size,
                'y': HEIGHT // 2 // self.grid_size,
                'radius': 0,
                'strength': random.uniform(0.5, 1.0)
            })
        
        # Update waves
        for wave in self.wave_centers[:]:
            wave['radius'] += 2
            wave['strength'] *= 0.95
            if wave['strength'] < 0.1:
                self.wave_centers.remove(wave)
        
        # Update grid
        for row in range(self.rows):
            for col in range(self.cols):
                base_value = 0
                
                # Wave effects
                for wave in self.wave_centers:
                    distance = math.sqrt((col - wave['x'])**2 + (row - wave['y'])**2)
                    if abs(distance - wave['radius']) < 3:
                        base_value += wave['strength']
                
                # Random activity
                if random.random() < intensity:
                    base_value += random.uniform(0.4, 1.0)
                
                # Connection activity
                for conn in self.connections:
                    if (col, row) == conn['start'] or (col, row) == conn['end']:
                        pulse = abs(math.sin(self.time * 2 + conn['phase']))
                        base_value += pulse * conn['strength'] * 0.4
                
                self.grid[row][col] = max(0, min(1, base_value))
                if self.grid[row][col] > 0:
                    self.grid[row][col] *= 0.9
    
    def draw(self, surface):
        # Draw grid points
        for row in range(self.rows):
            for col in range(self.cols):
                value = self.grid[row][col]
                if value > 0.15:
                    alpha = int(value * 180)
                    color = (*BINARY_COLOR, alpha)
                    x = col * self.grid_size
                    y = row * self.grid_size
                    size = max(1, int(value * 5))
                    pygame.draw.circle(surface, color[:3], (x, y), size)
        
        # Draw connections
        for conn in self.connections:
            start_x = conn['start'][0] * self.grid_size
            start_y = conn['start'][1] * self.grid_size
            end_x = conn['end'][0] * self.grid_size
            end_y = conn['end'][1] * self.grid_size
            
            pulse = abs(math.sin(self.time * 2 + conn['phase']))
            alpha = int(pulse * conn['strength'] * 100)
            
            if alpha > 30:
                color = (*BINARY_COLOR, alpha)
                pygame.draw.line(surface, color[:3], (start_x, start_y), (end_x, end_y), 1)

class EnergyBeam:
    def __init__(self):
        self.beams = []
        self.time = 0
    
    def add_beam(self, start_x, start_y, end_x, end_y, intensity=1.0):
        self.beams.append({
            'start': (start_x, start_y),
            'end': (end_x, end_y),
            'intensity': intensity,
            'life': 45,
            'thickness': random.randint(2, 4)
        })
    
    def update(self):
        self.time += 0.1
        for beam in self.beams[:]:
            beam['life'] -= 1
            beam['intensity'] *= 0.96
            if beam['life'] <= 0:
                self.beams.remove(beam)
    
    def draw(self, surface):
        for beam in self.beams:
            if beam['life'] > 0:
                alpha = int(beam['intensity'] * 200)
                color = (*ACTIVE_COLOR, alpha)
                
                # Main beam
                pygame.draw.line(surface, color[:3], beam['start'], beam['end'], beam['thickness'])
                
                # Glow
                for i in range(2):
                    glow_alpha = alpha // (i + 3)
                    glow_thickness = beam['thickness'] + i * 2
                    pygame.draw.line(surface, (*ACTIVE_COLOR, glow_alpha)[:3], 
                                   beam['start'], beam['end'], glow_thickness)

class CoreVisualizer:
    def __init__(self):
        self.radius = 80
        self.pulse_speed = 0.5
        self.max_radius = 180
        self.min_radius = 70
        self.growing = True
        self.particles = []
        self.rotation = 0
        self.rings = []
        self.energy_lines = []
        self.intensity = 0.5
        
        # Initialize rings
        for i in range(8):
            self.rings.append({
                'radius': 120 + i * 25,
                'rotation': random.uniform(0, 360),
                'speed': random.uniform(0.5, 2.0),
                'alpha': random.randint(20, 80),
                'segments': random.randint(6, 12)
            })
        
        # Initialize energy lines
        for i in range(12):
            angle = (i * 30) * math.pi / 180
            self.energy_lines.append({
                'angle': angle,
                'length': random.randint(150, 300),
                'pulse_phase': random.uniform(0, math.pi * 2),
                'thickness': random.randint(2, 4)
            })
    
    def update(self, speaking):
        if speaking:
            self.pulse_speed = 5.0
            self.max_radius = 350
            self.min_radius = 150
            self.intensity = 1.0
            particle_rate = 0.2
        else:
            self.pulse_speed = 1.2
            self.max_radius = 200
            self.min_radius = 80
            self.intensity = 0.5
            particle_rate = 0.04
        
        # Animate radius
        if self.growing:
            self.radius += self.pulse_speed
            if self.radius >= self.max_radius:
                self.growing = False
        else:
            self.radius -= self.pulse_speed
            if self.radius <= self.min_radius:
                self.growing = True
        
        # Update rotation
        self.rotation += 3 if speaking else 0.7
        
        # Update rings
        for ring in self.rings:
            ring['rotation'] += ring['speed'] * (4 if speaking else 1)
            if ring['rotation'] > 360:
                ring['rotation'] -= 360
        
        # Update energy lines
        for line in self.energy_lines:
            line['pulse_phase'] += 0.15 * (3 if speaking else 1)
        
        # Create particles
        if random.random() < particle_rate:
            count = 4 if speaking else 1
            for _ in range(count):
                angle = random.uniform(0, 2 * math.pi)
                distance = random.uniform(self.radius * 0.6, self.radius * 1.4)
                px = WIDTH // 2 + math.cos(angle) * distance
                py = HEIGHT // 2 + math.sin(angle) * distance
                
                # Add some velocity away from center
                vx = math.cos(angle) * random.uniform(0.5, 2.0)
                vy = math.sin(angle) * random.uniform(0.5, 2.0)
                
                self.particles.append(Particle(px, py, vx, vy))
        
        # Update particles
        self.particles = [p for p in self.particles if p.update()]
    
    def draw(self, surface):
        center_x, center_y = WIDTH // 2, HEIGHT // 2
        
        # Draw energy lines
        for line in self.energy_lines:
            pulse = abs(math.sin(line['pulse_phase'])) * self.intensity
            if pulse > 0.3:
                end_x = center_x + math.cos(line['angle']) * line['length'] * pulse
                end_y = center_y + math.sin(line['angle']) * line['length'] * pulse
                
                alpha = int(pulse * 120)
                color = (*ACTIVE_COLOR, alpha)
                
                pygame.draw.line(surface, color[:3], (center_x, center_y), 
                               (int(end_x), int(end_y)), line['thickness'])
        
        # Draw rings
        for ring in self.rings:
            for i in range(ring['segments']):
                angle = math.radians(ring['rotation'] + i * (360 / ring['segments']))
                x = center_x + math.cos(angle) * ring['radius']
                y = center_y + math.sin(angle) * ring['radius']
                
                alpha = int(ring['alpha'] * (2 if self.intensity > 0.7 else 1))
                alpha = min(255, alpha)
                
                color = (*IDLE_COLOR, alpha)
                size = int(4 * self.intensity)
                pygame.draw.circle(surface, color[:3], (int(x), int(y)), size)
        
        # Draw main core
        glow_surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        
        # Multiple glow layers
        for i in range(6):
            glow_radius = int(self.radius * (2.5 - i * 0.3))
            glow_alpha = int(25 * self.intensity / (i + 1))
            pygame.draw.circle(glow_surface, (*IDLE_COLOR, glow_alpha), 
                             (center_x, center_y), glow_radius)
        
        # Core layers
        core_layers = [
            (self.radius * 1.0, IDLE_COLOR, 120),
            (self.radius * 0.8, ACTIVE_COLOR, 180),
            (self.radius * 0.6, (255, 255, 255), 255),
            (self.radius * 0.4, ACTIVE_COLOR, 200),
            (self.radius * 0.2, (255, 255, 255), 255)
        ]
        
        for radius, color, alpha in core_layers:
            final_alpha = int(alpha * self.intensity)
            pygame.draw.circle(glow_surface, (*color, final_alpha), 
                             (center_x, center_y), int(radius))
        
        surface.blit(glow_surface, (0, 0))
        
        # Draw particles
        for particle in self.particles:
            particle.draw(surface)
        
        # Draw rotating core details
        for i in range(6):
            angle = math.radians(self.rotation + i * 60)
            inner_radius = self.radius * 0.3
            outer_radius = self.radius * 0.7
            
            inner_x = center_x + math.cos(angle) * inner_radius
            inner_y = center_y + math.sin(angle) * inner_radius
            outer_x = center_x + math.cos(angle) * outer_radius
            outer_y = center_y + math.sin(angle) * outer_radius
            
            alpha = int(150 * self.intensity)
            pygame.draw.line(surface, (*ACTIVE_COLOR, alpha)[:3], 
                           (int(inner_x), int(inner_y)), (int(outer_x), int(outer_y)), 2)

class HUD:
    def __init__(self):
        self.time = 0
        self.cpu_usage = 0
        self.memory_usage = 0
        self.network_activity = 0
    
    def update(self, speaking):
        self.time += 0.05
        
        # Simulate metrics
        base_cpu = 25 if not speaking else 65
        base_memory = 35 if not speaking else 75
        base_network = 15 if not speaking else 55
        
        self.cpu_usage = base_cpu + random.randint(-15, 25)
        self.memory_usage = base_memory + random.randint(-10, 20)
        self.network_activity = base_network + random.randint(-25, 35)
        
        # Clamp values
        self.cpu_usage = max(0, min(100, self.cpu_usage))
        self.memory_usage = max(0, min(100, self.memory_usage))
        self.network_activity = max(0, min(100, self.network_activity))
    
    def draw_bar(self, surface, x, y, width, height, value, max_value, color):
        # Background
        pygame.draw.rect(surface, (20, 20, 20), (x, y, width, height))
        pygame.draw.rect(surface, color, (x, y, width, height), 1)
        
        # Fill
        fill_width = int((value / max_value) * width)
        pygame.draw.rect(surface, color, (x, y, fill_width, height))
        
        # Text
        text = small_font.render(f"{value}%", True, color)
        surface.blit(text, (x + width + 5, y))
    
    def draw(self, surface):
        y_pos = 60
        
        # CPU
        text = small_font.render("CPU:", True, IDLE_COLOR)
        surface.blit(text, (20, y_pos))
        self.draw_bar(surface, 80, y_pos, 100, 15, self.cpu_usage, 100, IDLE_COLOR)
        
        # Memory
        y_pos += 25
        text = small_font.render("MEM:", True, IDLE_COLOR)
        surface.blit(text, (20, y_pos))
        self.draw_bar(surface, 80, y_pos, 100, 15, self.memory_usage, 100, IDLE_COLOR)
        
        # Network
        y_pos += 25
        text = small_font.render("NET:", True, IDLE_COLOR)
        surface.blit(text, (20, y_pos))
        self.draw_bar(surface, 80, y_pos, 100, 15, self.network_activity, 100, ACTIVE_COLOR)
        
        # Timestamp
        current_time = time.strftime("%H:%M:%S", time.localtime())
        time_text = small_font.render(current_time, True, IDLE_COLOR)
        surface.blit(time_text, (WIDTH - 100, HEIGHT - 30))
        
        # Scanning lines
        for i in range(3):
            y = (self.time * 80 + i * 60) % HEIGHT
            alpha = int(40 * math.sin(self.time + i))
            if alpha > 0:
                color = (*BINARY_COLOR, alpha)
                pygame.draw.line(surface, color[:3], (0, y), (WIDTH, y), 1)

def read_state():
    try:
        with open(STATE_FILE, "r") as f:
            state = json.load(f)
            return state.get("speaking", False)
    except Exception:
        return False

def create_explosion_effect(wave_effect, energy_beam):
    center_x, center_y = WIDTH // 2, HEIGHT // 2
    
    # Create waves
    for i in range(6):
        wave_effect.add_wave(center_x, center_y, random.uniform(2.0, 4.0))
    
    # Create energy beams
    for i in range(12):
        angle = (i * 30) * math.pi / 180
        end_x = center_x + math.cos(angle) * 500
        end_y = center_y + math.sin(angle) * 500
        energy_beam.add_beam(center_x, center_y, end_x, end_y, 2.5)

# Initialize components
binary_rain = BinaryRain()
core_viz = CoreVisualizer()
wave_effect = WaveEffect()
data_grid = DataGrid()
energy_beam = EnergyBeam()
hud = HUD()

# Main variables
speaking = False
last_speaking_state = False
state_change_cooldown = 0

running = True
while running:
    # Handle events
    for event in pygame.event.get():
        if event.type == pygame.QUIT or (
            event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
        ):
            running = False
    
    # Read state
    speaking = read_state()
    
    # Detect state changes
    if speaking != last_speaking_state and state_change_cooldown <= 0:
        create_explosion_effect(wave_effect, energy_beam)
        last_speaking_state = speaking
        state_change_cooldown = 40
    
    if state_change_cooldown > 0:
        state_change_cooldown -= 1
    
    # Clear screen with trail effect
    trail_surface = pygame.Surface((WIDTH, HEIGHT))
    trail_surface.fill(BG_COLOR)
    trail_surface.set_alpha(230)
    screen.blit(trail_surface, (0, 0))
    
    # Update and draw all components
    data_grid.update(speaking)
    data_grid.draw(screen)
    
    binary_rain.update(speaking)
    binary_rain.draw(screen)
    
    energy_beam.update()
    energy_beam.draw(screen)
    
    wave_effect.update()
    wave_effect.draw(screen)
    
    core_viz.update(speaking)
    core_viz.draw(screen)
    
    hud.update(speaking)
    hud.draw(screen)
    
    # Random effects when speaking
    if speaking:
        if random.random() < 0.06:
            center_x, center_y = WIDTH // 2, HEIGHT // 2
            angle = random.uniform(0, 2 * math.pi)
            end_x = center_x + math.cos(angle) * random.randint(400, 600)
            end_y = center_y + math.sin(angle) * random.randint(400, 600)
            energy_beam.add_beam(center_x, center_y, end_x, end_y, random.uniform(0.8, 1.5))
        
        if random.random() < 0.1:
            wave_effect.add_wave(
                WIDTH // 2 + random.randint(-200, 200),
                HEIGHT // 2 + random.randint(-200, 200),
                random.uniform(1.0, 2.5)
            )
    
    # Status display
    status_text = "◉ PROCESSING" if speaking else "◯ STANDBY"
    status_color = ACTIVE_COLOR if speaking else IDLE_COLOR
    text_surf = font.render(status_text, True, status_color)
    screen.blit(text_surf, (20, 20))
    
    # M.I.O. label
    mio_text = font.render("M.I.O. v2.0", True, IDLE_COLOR)
    screen.blit(mio_text, (WIDTH - 120, 20))
    
    # FPS
    fps_text = small_font.render(f"FPS: {int(clock.get_fps())}", True, BINARY_COLOR)
    screen.blit(fps_text, (WIDTH - 80, HEIGHT - 50))
    
    pygame.display.flip()
    clock.tick(60)

pygame.quit()