import pygame
import sys
import math
import random

# --- From algorithms.py ---
def bresenham_line(x0, y0, x1, y1):
    """
    Bresenham's Line Algorithm.
    Returns a list of (x, y) coordinates.
    """
    points = []
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy

    while True:
        points.append((x0, y0))
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x0 += sx
        if e2 < dx:
            err += dx
            y0 += sy
    return points

def bresenham_circle(xc, yc, r):
    """
    Bresenham's Circle Algorithm.
    Returns a list of (x, y) coordinates.
    """
    points = []
    x = 0
    y = r
    d = 3 - 2 * r

    def draw_circle_points(xc, yc, x, y):
        # Exploiting 8-way symmetry
        return [
            (xc + x, yc + y), (xc - x, yc + y),
            (xc + x, yc - y), (xc - x, yc - y),
            (xc + y, yc + x), (xc - y, yc + x),
            (xc + y, yc - x), (xc - y, yc - x)
        ]

    while y >= x:
        points.extend(draw_circle_points(xc, yc, x, y))
        x += 1
        if d > 0:
            y -= 1
            d = d + 4 * (x - y) + 10
        else:
            d = d + 4 * x + 6
    
    return list(set(points)) # Remove duplicates if any

# --- From visualizer.py ---
class Visualizer:
    def __init__(self, width=800, height=800, title="Radar Visualizer"):
        pygame.init()
        self.width = width
        self.height = height
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption(title)
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Arial", 18)
        self.running = True

    def clear(self, color=(0, 0, 0)):
        self.screen.fill(color)

    def fade(self, alpha=10):
        """
        Dims the screen by drawing a semi-transparent black rectangle.
        Alpha: 0-255, higher is darker/faster fade.
        """
        fade_surface = pygame.Surface((self.width, self.height))
        fade_surface.fill((0, 0, 0))
        fade_surface.set_alpha(alpha)
        self.screen.blit(fade_surface, (0, 0))

    def draw_pixel(self, x, y, color=(255, 255, 255)):
        if 0 <= x < self.width and 0 <= y < self.height:
            self.screen.set_at((int(x), int(y)), color)

    def draw_text(self, text, x, y, color=(255, 255, 255)):
        surface = self.font.render(text, True, color)
        self.screen.blit(surface, (x, y))

    def update(self):
        pygame.display.flip()
        self.clock.tick(60)

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                pygame.quit()
                sys.exit()

# --- From radar.py ---
class Radar:
    def __init__(self, visualizer):
        self.viz = visualizer
        self.cx, self.cy = self.viz.width // 2, self.viz.height // 2
        self.radius = min(self.cx, self.cy) - 50
        self.angle = 0
        self.angular_speed = 2  # degrees per frame
        self.targets = self.generate_targets(5)
        self.trails = []  # Store fading trails

    def generate_targets(self, num_targets):
        targets = []
        for _ in range(num_targets):
            r = random.randint(50, self.radius - 20)
            theta = random.uniform(0, 2 * math.pi)
            x = int(self.cx + r * math.cos(theta))
            y = int(self.cy + r * math.sin(theta))
            targets.append((x, y))
        return targets

    def update(self):
        # Update angle
        self.angle = (self.angle + self.angular_speed) % 360
        rad = math.radians(self.angle)

        # Fade the screen instead of clearing
        self.viz.fade(10) # 10/255 alpha for trails

        # Draw static grid (faintly)
        # Circles
        for r in range(50, self.radius + 1, 50):
            circle_points = bresenham_circle(self.cx, self.cy, r)
            for x, y in circle_points:
                self.viz.draw_pixel(x, y, (0, 50, 0))
        
        # Crosshairs
        line_h = bresenham_line(self.cx - self.radius, self.cy, self.cx + self.radius, self.cy)
        line_v = bresenham_line(self.cx, self.cy - self.radius, self.cx, self.cy + self.radius)
        for x, y in line_h + line_v:
             self.viz.draw_pixel(x, y, (0, 50, 0))

        # Calculate sweep line end point
        end_x = int(self.cx + self.radius * math.cos(rad))
        end_y = int(self.cy + self.radius * math.sin(rad))

        # Get line points
        line_points = bresenham_line(self.cx, self.cy, end_x, end_y)

        # Draw the sweep line
        for x, y in line_points:
            # Draw bright green
            self.viz.draw_pixel(x, y, (0, 255, 0))

        # Check for detections along the line
        detected = []
        for tx, ty in self.targets:
            # Check distance from line segment
            # Simplified: check angle difference
            target_angle = math.degrees(math.atan2(ty - self.cy, tx - self.cx))
            if target_angle < 0: target_angle += 360
            
            diff = abs(target_angle - self.angle)
            if diff > 180: diff = 360 - diff
            
            if diff < self.angular_speed:
                 detected.append((tx, ty))

        # Draw detected targets brightly
        for tx, ty in detected:
            # Draw detecting bullseye (concentric circles)
            for r, color in [(15, (255, 0, 0)), (10, (255, 100, 0)), (5, (255, 255, 255))]:
                 circle_points = bresenham_circle(tx, ty, r)
                 for px, py in circle_points:
                     self.viz.draw_pixel(px, py, color)

            # Draw crosshair
            cross_size = 20
            h_line = bresenham_line(tx - cross_size, ty, tx + cross_size, ty)
            v_line = bresenham_line(tx, ty - cross_size, tx, ty + cross_size)
            for px, py in h_line + v_line:
                self.viz.draw_pixel(px, py, (255, 255, 0)) # Yellow crosshair

            # Draw coordinates text
            text = f"TGT: {tx},{ty}"
            self.viz.draw_text(text, tx + 20, ty - 20, (255, 255, 255))
        
        self.viz.update()

def main():
    viz = Visualizer(800, 800, "Radar Simulation")
    radar = Radar(viz)
    
    while viz.running:
        viz.handle_events()
        radar.update()

    pygame.quit()

if __name__ == "__main__":
    main()
