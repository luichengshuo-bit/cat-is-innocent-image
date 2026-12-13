#!/usr/bin/env python3
import os
import struct
import zlib

WIDTH = 960
HEIGHT = 960

# Bold, high-contrast palette optimized for thumbnail viewing
BG_WALL = (235, 225, 205)
BG_FLOOR = (185, 145, 105)
FLOOR_LINE = (150, 115, 75)
CAT_GREY = (65, 65, 75)
WHITE = (245, 245, 250)
AMBER = (255, 170, 30)
DARK = (20, 20, 25)
PINK = (255, 150, 165)
TERRACOTTA = (210, 80, 45)
TERRACOTTA_LIGHT = (235, 110, 65)
SOIL = (45, 25, 15)
GREEN = (70, 170, 80)
FRAME_DARK = (90, 60, 40)
FRAME_GOLD = (210, 175, 100)

class Rasterizer:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.pixels = bytearray(width * height * 3)

    def set_pixel(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            idx = (y * self.width + x) * 3
            self.pixels[idx] = color[0]
            self.pixels[idx+1] = color[1]
            self.pixels[idx+2] = color[2]

    def fill_rect(self, x0, y0, w, h, color):
        x1 = max(0, min(self.width, x0 + w))
        y1 = max(0, min(self.height, y0 + h))
        x0 = max(0, min(self.width, x0))
        y0 = max(0, min(self.height, y0))
        for y in range(y0, y1):
            row_idx = y * self.width * 3
            for x in range(x0, x1):
                idx = row_idx + x * 3
                self.pixels[idx] = color[0]
                self.pixels[idx+1] = color[1]
                self.pixels[idx+2] = color[2]

    def fill_circle(self, cx, cy, r, color):
        r2 = r * r
        x_min = max(0, cx - r)
        x_max = min(self.width, cx + r + 1)
        y_min = max(0, cy - r)
        y_max = min(self.height, cy + r + 1)
        for y in range(y_min, y_max):
            dy = y - cy
            row_idx = y * self.width * 3
            for x in range(x_min, x_max):
                dx = x - cx
                if dx*dx + dy*dy <= r2:
                    idx = row_idx + x * 3
                    self.pixels[idx] = color[0]
                    self.pixels[idx+1] = color[1]
                    self.pixels[idx+2] = color[2]

    def fill_ellipse(self, cx, cy, rx, ry, color):
        if rx == 0 or ry == 0:
            return
        x_min = max(0, cx - rx)
        x_max = min(self.width, cx + rx + 1)
        y_min = max(0, cy - ry)
        y_max = min(self.height, cy + ry + 1)
        rx2 = rx * rx
        ry2 = ry * ry
        for y in range(y_min, y_max):
            dy = y - cy
            dy2 = dy * dy
            row_idx = y * self.width * 3
            for x in range(x_min, x_max):
                dx = x - cx
                if (dx * dx * ry2 + dy2 * rx2) <= (rx2 * ry2):
                    idx = row_idx + x * 3
                    self.pixels[idx] = color[0]
                    self.pixels[idx+1] = color[1]
                    self.pixels[idx+2] = color[2]

    def fill_polygon(self, points, color):
        if not points:
            return
        min_y = max(0, min(p[1] for p in points))
        max_y = min(self.height - 1, max(p[1] for p in points))
        
        for y in range(min_y, max_y + 1):
            nodes = []
            j = len(points) - 1
            for i in range(len(points)):
                xi, yi = points[i]
                xj, yj = points[j]
                if (yi < y and yj >= y) or (yj < y and yi >= y):
                    if yi != yj:
                        node = int(xi + (y - yi) * (xj - xi) / (yj - yi))
                        nodes.append(node)
                j = i
            nodes.sort()
            row_idx = y * self.width * 3
            for i in range(0, len(nodes), 2):
                if i + 1 < len(nodes):
                    x_start = max(0, nodes[i])
                    x_end = min(self.width, nodes[i+1])
                    for x in range(x_start, x_end):
                        idx = row_idx + x * 3
                        self.pixels[idx] = color[0]
                        self.pixels[idx+1] = color[1]
                        self.pixels[idx+2] = color[2]

    def draw_thick_line(self, x0, y0, x1, y1, thickness, color):
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        steps = max(dx, dy, 1)
        for i in range(steps + 1):
            t = i / steps
            x = int(x0 + (x1 - x0) * t)
            y = int(y0 + (y1 - y0) * t)
            self.fill_circle(x, y, thickness, color)

def render_scene():
    r = Rasterizer(WIDTH, HEIGHT)

    # 1. Background (Wall & Floor) - shifted up composition to reduce empty space
    r.fill_rect(0, 0, WIDTH, 540, BG_WALL)
    r.fill_rect(0, 540, WIDTH, 420, BG_FLOOR)
    
    # Baseboard trim
    r.fill_rect(0, 515, WIDTH, 30, (205, 190, 170))
    r.fill_rect(0, 505, WIDTH, 10, (170, 155, 135))

    # Tilted hanging picture frame on wall (adds life to upper wall)
    # Rotated feel via polygon offset
    frame_poly = [(250, 140), (430, 110), (450, 260), (270, 290)]
    r.fill_polygon(frame_poly, FRAME_DARK)
    inner_frame_poly = [(265, 155), (415, 130), (430, 245), (280, 270)]
    r.fill_polygon(inner_frame_poly, (245, 240, 230))
    # Abstract art inside frame
    r.fill_circle(340, 195, 35, TERRACOTTA)
    r.fill_ellipse(360, 210, 40, 20, GREEN)

    # Bold floor planks
    for py in range(580, HEIGHT, 70):
        r.fill_rect(0, py, WIDTH, 5, FLOOR_LINE)

    # 2. INCRIMINATING EVIDENCE (Right side: Tipped Pot, Dirt, Plant)
    r.fill_ellipse(720, 620, 180, 70, SOIL)
    r.fill_ellipse(800, 580, 130, 50, SOIL)

    # Tipped Pot
    pot_poly = [
        (740, 490),
        (940, 490),
        (960, 610),
        (710, 610)
    ]
    r.fill_polygon(pot_poly, TERRACOTTA)
    r.fill_ellipse(725, 550, 25, 60, TERRACOTTA_LIGHT)
    r.fill_ellipse(725, 550, 14, 44, SOIL) # dark interior

    # Spilled green plant
    r.draw_thick_line(725, 550, 580, 610, 14, GREEN)
    r.fill_ellipse(545, 620, 65, 35, GREEN)
    r.fill_ellipse(635, 670, 55, 30, GREEN)
    r.fill_ellipse(600, 540, 45, 25, GREEN)

    # 3. HIGH-CONTRAST, HIGHLY VISIBLE PAWPRINT TRAIL (Light tan pawprints directly on dark soil & floor, leading to cat)
    # Trail clearly marches from the soil (x=660, y=625) across to cat's paws (x=380, y=740)
    print_positions = [
        (640, 630),
        (560, 665),
        (480, 635),
        (400, 670),
    ]
    for px, py in print_positions:
        # High contrast tan/earth pawprints so they read instantly at thumbnail size
        r.fill_circle(px, py, 22, (130, 95, 75))
        r.fill_circle(px - 18, py - 16, 10, (130, 95, 75))
        r.fill_circle(px, py - 24, 10, (130, 95, 75))
        r.fill_circle(px + 18, py - 16, 10, (130, 95, 75))

    # 4. THE CAT (Larger, commanding, deadpan innocent)
    cat_cx, cat_cy = 310, 390

    # Cat Body (Enlarged silhouette)
    r.fill_ellipse(cat_cx, cat_cy + 190, 165, 210, CAT_GREY)

    # Big White Chest Patch (with soil smudge on chest/belly!)
    r.fill_ellipse(cat_cx, cat_cy + 210, 105, 140, WHITE)
    r.fill_ellipse(cat_cx - 20, cat_cy + 240, 35, 25, SOIL) # belly soil smudge

    # Massive Front Paws (One paw has a huge incriminating soil stain right on it!)
    r.fill_ellipse(cat_cx - 80, cat_cy + 360, 50, 32, WHITE)
    r.fill_ellipse(cat_cx + 80, cat_cy + 360, 50, 32, WHITE)
    # Soil covered left paw!
    r.fill_ellipse(cat_cx - 80, cat_cy + 365, 42, 26, SOIL)
    r.fill_circle(cat_cx + 80, cat_cy + 365, 42, CAT_GREY)

    # Cat Shoulders & Head
    r.fill_ellipse(cat_cx, cat_cy + 30, 140, 120, CAT_GREY)
    r.fill_circle(cat_cx, cat_cy - 50, 140, CAT_GREY)

    # Giant Pointy Ears
    ear_left = [(cat_cx - 130, cat_cy - 120), (cat_cx - 70, cat_cy - 230), (cat_cx - 35, cat_cy - 130)]
    ear_right = [(cat_cx + 130, cat_cy - 120), (cat_cx + 70, cat_cy - 230), (cat_cx + 35, cat_cy - 130)]
    r.fill_polygon(ear_left, CAT_GREY)
    r.fill_polygon(ear_right, CAT_GREY)

    # Inner Pink Ears
    inner_left = [(cat_cx - 110, cat_cy - 130), (cat_cx - 72, cat_cy - 200), (cat_cx - 50, cat_cy - 135)]
    inner_right = [(cat_cx + 110, cat_cy - 130), (cat_cx + 72, cat_cy - 200), (cat_cx + 50, cat_cy - 135)]
    r.fill_polygon(inner_left, PINK)
    r.fill_polygon(inner_right, PINK)

    # White Muzzle / Cheeks
    r.fill_ellipse(cat_cx, cat_cy - 15, 110, 75, WHITE)

    # Huge Amber Eyes - pupils glancing slightly to the right toward the pot!
    # Left Eye (pupil shifted slightly right)
    r.fill_circle(cat_cx - 50, cat_cy - 65, 35, AMBER)
    r.fill_ellipse(cat_cx - 43, cat_cy - 65, 16, 28, DARK) 
    r.fill_circle(cat_cx - 58, cat_cy - 75, 9, WHITE)     # shine

    # Right Eye (pupil shifted slightly right)
    r.fill_circle(cat_cx + 50, cat_cy - 65, 35, AMBER)
    r.fill_ellipse(cat_cx + 57, cat_cy - 65, 16, 28, DARK) 
    r.fill_circle(cat_cx + 42, cat_cy - 75, 9, WHITE)     # shine

    # Tiny Pink Nose
    nose_poly = [
        (cat_cx, cat_cy - 20),
        (cat_cx - 12, cat_cy - 34),
        (cat_cx + 12, cat_cy - 34)
    ]
    r.fill_polygon(nose_poly, PINK)

    # Deadpan neutral mouth
    r.draw_thick_line(cat_cx, cat_cy - 20, cat_cx, cat_cy - 2, 3, DARK)
    r.draw_thick_line(cat_cx - 18, cat_cy - 1, cat_cx, cat_cy - 8, 3, DARK)
    r.draw_thick_line(cat_cx + 18, cat_cy - 1, cat_cx, cat_cy - 8, 3, DARK)

    # Bold Whiskers
    for wy in [-30, -15, 0]:
        r.draw_thick_line(cat_cx - 120, cat_cy + wy, cat_cx - 45, cat_cy + wy + 3, 3, WHITE)
        r.draw_thick_line(cat_cx + 45, cat_cy + wy + 3, cat_cx + 120, cat_cy + wy, 3, WHITE)

    # Incriminating smudge of dirt right on the cat's cheek/whisker pad
    r.fill_circle(cat_cx - 65, cat_cy - 10, 9, SOIL)

    return r.pixels

def save_png(filename, pixels, width, height):
    png_bytes = bytearray(b'\x89PNG\r\n\x1a\n')

    ihdr_data = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    ihdr_chunk = create_chunk(b'IHDR', ihdr_data)
    png_bytes.extend(ihdr_chunk)

    raw_data = bytearray()
    row_size = width * 3
    for y in range(height):
        raw_data.append(0) # filter byte: None
        start = y * row_size
        raw_data.extend(pixels[start:start + row_size])

    compressed = zlib.compress(raw_data, level=9)
    idat_chunk = create_chunk(b'IDAT', compressed)
    png_bytes.extend(idat_chunk)

    iend_chunk = create_chunk(b'IEND', b'')
    png_bytes.extend(iend_chunk)

    os.makedirs(os.path.dirname(os.path.abspath(filename)), exist_ok=True)
    with open(filename, 'wb') as f:
        f.write(png_bytes)

def create_chunk(chunk_type, data):
    length = len(data)
    chunk = struct.pack('>I', length) + chunk_type + data
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    chunk += struct.pack('>I', crc)
    return chunk

if __name__ == '__main__':
    print("Rendering perfectly revised 'The Cat Is Innocent'...")
    pixel_data = render_scene()
    
    out_path = '/output/entry.png'
    fallback_path = 'entry.png'
    
    try:
        save_png(out_path, pixel_data, WIDTH, HEIGHT)
        print(f"Successfully saved to {out_path}")
    except Exception as e:
        print(f"Failed to save to /output ({e}), saving locally to {fallback_path}")
        save_png(fallback_path, pixel_data, WIDTH, HEIGHT)
        print(f"Successfully saved to {fallback_path}")
