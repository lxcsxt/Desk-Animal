"""
桌面宠物 — 可爱幽灵
A cute ghost that lives on your desktop.
Uses PIL for smooth, anti-aliased rendering.

Requirements: Python 3 + Pillow (pip install Pillow)
"""

import tkinter as tk
import random
import math
from PIL import Image, ImageDraw, ImageTk


class CuteGhost:
    """A desktop pet — a cute ghost rendered with PIL."""

    W, H = 160, 200

    # ── colors (RGBA) ─────────────────────────────────────
    BODY        = (250, 250, 252, 255)   # white with tiny blue
    BODY_HI     = (255, 255, 255, 255)   # highlight
    BODY_SH     = (235, 237, 242, 255)   # body shadow
    OUTLINE     = (200, 205, 215, 255)
    EYE         = (50, 50, 60, 255)
    MOUTH       = (180, 140, 150, 255)
    BLUSH       = (255, 210, 215, 200)
    BG_GRAY     = 'gray'

    def __init__(self):
        self.root = tk.Tk()
        self.root.title('')
        self.root.overrideredirect(True)
        self.root.wm_attributes('-topmost', True)
        self.root.wm_attributes('-transparentcolor', self.BG_GRAY)

        self.screen_w = self.root.winfo_screenwidth()
        self.screen_h = self.root.winfo_screenheight()

        self.x = float(self.screen_w // 2 - self.W // 2)
        self.y = float(self.screen_h - self.H - 80)

        self.root.geometry(f'{self.W}x{self.H}+{int(self.x)}+{int(self.y)}')
        self.root.configure(bg=self.BG_GRAY)

        self.cv = tk.Canvas(
            self.root, width=self.W, height=self.H,
            bg=self.BG_GRAY, highlightthickness=0)
        self.cv.pack()

        # ── state ──
        self.facing = 1
        self.state = 'idle'     # idle | walk | sleep | happy | peek
        self.frame = 0
        self.idle_frames = 0
        self.bob = 0.0
        self.eye_open = True
        self.blink_cooldown = 0
        self.zzz_alpha = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.walk_duration = 0

        # floating "wobble" offset
        self.wobble_x = 0.0
        self.wobble_y = 0.0

        # drag
        self.dragging = False
        self.drag_off_x = 0.0
        self.drag_off_y = 0.0

        # exit handling
        self.user_exit = False

        # cached sparkle positions for happy state
        self._sparkles = []

        # cached PIL image and dirty tracking
        self._tk_img = None
        self._img_id = None  # canvas image item id
        self._dirty = True

        # ── menu ──
        self.menu = tk.Menu(self.root, tearoff=0, bg='white', fg='#333',
                            activebackground='#e8e0ff', activeforeground='#333',
                            font=('Microsoft YaHei', 9))
        self.menu.add_command(label='切换方向', command=self.flip)
        self.menu.add_command(label='开心一下', command=self.happy)
        self.menu.add_command(label='躲起来',   command=self.peek)
        self.menu.add_separator()
        self.menu.add_command(label='退出', command=self.exit_app)

        # ── bindings ──
        self.cv.bind('<Button-1>',        self.on_press)
        self.cv.bind('<B1-Motion>',       self.on_drag)
        self.cv.bind('<ButtonRelease-1>', self.on_release)
        self.cv.bind('<Double-Button-1>', lambda e: self.happy())
        self.cv.bind('<Button-3>',        self.on_right_click)

        self.draw()
        self.tick()
        self.root.mainloop()

    # ── exit ──────────────────────────────────────────────

    def exit_app(self):
        self.user_exit = True
        self.root.quit()
        self.root.destroy()

    # ── PIL rendering ─────────────────────────────────────

    def _render(self) -> Image.Image:
        """Render the ghost at 4× resolution → downscale for AA."""
        S = 4
        w, h = self.W * S, self.H * S
        img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)

        cx, cy = 80 * S, 90 * S
        dy = int(self.bob * S) + int(self.wobble_y * S)
        ox = int(self.wobble_x * S)

        B = self.BODY
        BH = self.BODY_HI
        BS = self.BODY_SH
        OL = self.OUTLINE
        EY = self.EYE
        MO = self.MOUTH
        BL = self.BLUSH

        # ── 1. Ghost body (main shape) ──
        body_top = cy - 50*S + dy
        body_l  = cx - 45*S + ox
        body_r  = cx + 45*S + ox

        # Main body - rounded rectangle / pill shape top + wavy bottom
        ghost_body = []
        # Top arc (half circle)
        steps = 20
        for i in range(steps + 1):
            t = math.pi * i / steps
            px = body_l + (body_r - body_l) * (1 - math.cos(t)) / 2
            py = body_top + 30*S * (1 - math.sin(t))
            ghost_body.append((px, py))

        # Right side straight down
        ghost_body.append((body_r, body_top + 30*S))
        ghost_body.append((body_r, cy + 20*S + dy))

        # Wavy bottom
        wave_count = 5
        wave_amp = 8 * S
        wave_w = (body_r - body_l) / wave_count
        for i in range(wave_count + 1):
            wt = math.pi * i / wave_count
            wx = body_r - wave_w * i
            wave_y_offset = wave_amp * math.sin(wt * 2.5 + 0.3)
            if i == 0:
                continue
            ghost_body.append((wx, cy + 20*S + wave_y_offset + dy))

        # Left side back up
        ghost_body.append((body_l, cy + 20*S + dy))
        ghost_body.append((body_l, body_top + 30*S))

        d.polygon(ghost_body, fill=B, outline=OL, width=max(1, S//2))

        # ── 2. Body highlight (upper left glow) ──
        d.ellipse([
            body_l + 10*S + ox, body_top + 12*S + dy,
            body_l + 35*S + ox, body_top + 32*S + dy,
        ], fill=BH, outline=None)

        # ── 3. Body inner shadow (bottom) ──
        d.ellipse([
            body_l + 8*S + ox, cy + 10*S + dy,
            body_r - 8*S + ox, cy + 28*S + dy,
        ], fill=BS, outline=None)

        # ── 4. Arms (small nub-like arms on sides) ──
        arm_y = cy - 2*S + dy

        # Left arm
        d.ellipse([
            body_l - 10*S + ox, arm_y - 10*S,
            body_l + 6*S + ox,  arm_y + 10*S,
        ], fill=B, outline=OL, width=max(1, S//2))

        # Right arm
        d.ellipse([
            body_r - 6*S + ox, arm_y - 10*S,
            body_r + 10*S + ox, arm_y + 10*S,
        ], fill=B, outline=OL, width=max(1, S//2))

        # ── 5. Eyes ──
        eye_y = cy - 8*S + dy
        eye_spacing = 16 * S
        eye_r = 7 * S

        for side in [-1, 1]:
            ex = cx + side * eye_spacing + ox

            if self.state == 'sleep':
                # Closed eyes - happy curve
                d.arc(
                    [ex - eye_r, eye_y - eye_r//2, ex + eye_r, eye_y + eye_r//2],
                    0 if side == 1 else 180,
                    180 if side == 1 else 360,
                    fill=EY, width=2*S)
            elif not self.eye_open:
                # Blink - straight horizontal line
                d.line([ex - eye_r, eye_y, ex + eye_r, eye_y], fill=EY, width=2*S)
            elif self.state == 'peek':
                # Peeking - half circles (bottom half visible)
                d.ellipse([
                    ex - eye_r, eye_y - 2*S,
                    ex + eye_r, eye_y + eye_r - 2,
                ], fill=EY, outline=None)
            else:
                # Open eyes - round with catchlights
                d.ellipse([
                    ex - eye_r, eye_y - eye_r + 2,
                    ex + eye_r, eye_y + eye_r - 2,
                ], fill=EY, outline=None)

                # Primary catchlight
                d.ellipse([
                    ex - eye_r//3, eye_y - eye_r + 5,
                    ex + eye_r//3, eye_y - 1,
                ], fill=BH, outline=None)

                # Secondary catchlight (smaller)
                d.ellipse([
                    ex + eye_r//3, eye_y - eye_r//2,
                    ex + eye_r - 3, eye_y - 2,
                ], fill=BH, outline=None)

        # ── 6. Mouth ──
        mouth_y = cy + 6*S + dy
        if self.state == 'sleep':
            # Small contented smile
            d.arc([
                cx - 5*S + ox, mouth_y - 2*S,
                cx + 5*S + ox, mouth_y + 4*S,
            ], 0, 180, fill=MO, width=2*S)
        elif self.state == 'happy':
            # Big open smile
            d.arc([
                cx - 8*S + ox, mouth_y - 4*S,
                cx + 8*S + ox, mouth_y + 6*S,
            ], 0, 180, fill=MO, width=2*S)
            # Open mouth interior
            d.ellipse([
                cx - 6*S + ox, mouth_y,
                cx + 6*S + ox, mouth_y + 6*S,
            ], fill=(255, 200, 200, 255), outline=MO, width=1*S)
        elif self.state == 'peek':
            # Tiny nervous mouth
            d.arc([
                cx - 4*S + ox, mouth_y - 1*S,
                cx + 4*S + ox, mouth_y + 3*S,
            ], 200, 340, fill=MO, width=1*S)
        else:
            # Normal small smile
            d.arc([
                cx - 5*S + ox, mouth_y - 2*S,
                cx + 5*S + ox, mouth_y + 4*S,
            ], 0, 180, fill=MO, width=2*S)

        # ── 7. Blush ──
        for side in [-1, 1]:
            bx = cx + side * (eye_spacing + 8*S) + ox
            by2 = cy + 4*S + dy
            d.ellipse([
                bx - 6*S, by2 - 3*S,
                bx + 6*S, by2 + 6*S,
            ], fill=BL, outline=None)

        # ── 8. Zzz (sleeping) ──
        if self.state == 'sleep':
            alpha = self.zzz_alpha
            gray = int(160 + 80 * alpha)
            z_color = (gray, gray, gray, 255)
            z_x = cx + 28*S + ox
            z_y = cy - 48*S + dy
            for zi in range(3):
                zi_y = z_y + zi * 10 * S // 2
                zi_sz = 7 + int(4 * alpha) - zi
                if zi_sz < 3:
                    zi_sz = 3
                # Draw Z manually (font-independent)
                zx, zy = z_x, zi_y
                zs = zi_sz * S
                # Z shape: top line, diagonal, bottom line
                d.line([zx, zy, zx + zs, zy], fill=z_color, width=2*S)
                d.line([zx + zs, zy, zx, zy + zs], fill=z_color, width=2*S)
                d.line([zx, zy + zs, zx + zs, zy + zs], fill=z_color, width=2*S)

        # ── 9. Sparkle (happy) ──
        if self.state == 'happy':
            for angle, dist, sr, alpha_s in self._sparkles:
                sx = cx + dist * math.cos(angle) * S + ox
                sy = cy - 30*S + dist * math.sin(angle) * 0.6 * S + dy
                d.ellipse([
                    sx - sr*S, sy - sr*S,
                    sx + sr*S, sy + sr*S,
                ], fill=(255, 255, 230, alpha_s), outline=None)

        # ── final: downscale ──
        return img.resize((self.W, self.H), Image.LANCZOS)

    # ── display ───────────────────────────────────────────

    def draw(self):
        if not self._dirty:
            # Still need to update geometry for bob/wobble even when not re-rendering
            self.root.geometry(f'{self.W}x{self.H}+{int(self.x)}+{int(self.y)}')
            return
        img = self._render()
        if self.facing == -1:
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
        self._tk_img = ImageTk.PhotoImage(img)
        self._dirty = False
        if self._img_id is None:
            self._img_id = self.cv.create_image(self.W // 2, self.H // 2, image=self._tk_img)
        else:
            self.cv.itemconfig(self._img_id, image=self._tk_img)

    # ── main loop / AI ────────────────────────────────────

    def tick(self):
        self.frame += 1

        if not self.dragging:
            self._update_ai()
            self._update_position()

        self._update_animation()
        self.root.geometry(f'{self.W}x{self.H}+{int(self.x)}+{int(self.y)}')
        self.root.after(30, self.tick)

    def _update_ai(self):
        self.idle_frames += 1

        if self.state == 'idle':
            if self.idle_frames > random.randint(180, 480):
                roll = random.random()
                if roll < 0.50:
                    self._start_walk()
                elif roll < 0.70:
                    self.state = 'sleep'
                    self.zzz_alpha = 0.0
                elif roll < 0.85:
                    self.state = 'peek'
                self.idle_frames = 0

        elif self.state == 'walk':
            self.walk_duration -= 1
            if self.walk_duration <= 0:
                self.state = 'idle'
                self.vx = 0.0
                self.vy = 0.0

        elif self.state == 'sleep':
            self.zzz_alpha = min(1.0, self.zzz_alpha + 0.012)
            if self.idle_frames > random.randint(500, 900):
                self.state = 'idle'
                self.idle_frames = 0

        elif self.state == 'peek':
            if self.idle_frames > random.randint(30, 80):
                self.state = 'idle'

        elif self.state == 'happy':
            if self.idle_frames > 100:
                self.state = 'idle'

    def _start_walk(self):
        margin = 100
        tx = random.randint(margin, self.screen_w - self.W - margin)
        ty = random.randint(max(60, self.screen_h // 3),
                            self.screen_h - self.H - 50)
        dur = random.randint(100, 260)

        dx = tx - self.x
        speed = random.uniform(1.0, 2.0)
        if abs(dx) > 5:
            self.vx = speed * (1.0 if dx > 0 else -1.0)
            self.facing = 1 if dx > 0 else -1
        else:
            self.vx = 0.3 if random.random() > 0.5 else -0.3

        self.vy = (ty - self.y) / dur if abs(ty - self.y) > 10 else 0.0
        self.walk_duration = dur
        self.state = 'walk'

    def _update_position(self):
        if self.state != 'walk':
            return
        self.x += self.vx
        self.y += self.vy

        if self.x < 0:
            self.x = 0
            self.vx = abs(self.vx)
            self.facing = 1
        elif self.x > self.screen_w - self.W:
            self.x = float(self.screen_w - self.W)
            self.vx = -abs(self.vx)
            self.facing = -1

        if self.y < 0:
            self.y = 0
            self.vy = abs(self.vy)
        elif self.y > self.screen_h - self.H - 20:
            self.y = float(self.screen_h - self.H - 20)
            self.vy = 0.0 if self.vy > 0 else self.vy

    def _update_animation(self):
        # Wobble / floating effect (subtle drifting)
        self.wobble_x = math.sin(self.frame * 0.015) * 1.5
        self.wobble_y = math.sin(self.frame * 0.02 + 1.0) * 0.8

        if self.state == 'idle':
            self.bob = math.sin(self.frame * 0.035) * 1.8

        elif self.state == 'walk':
            self.bob = math.sin(self.frame * 0.20) * 2.5
            self.wobble_x = math.sin(self.frame * 0.12) * 0.8

        elif self.state == 'sleep':
            self.bob = math.sin(self.frame * 0.020) * 1.2

        elif self.state == 'peek':
            self.bob = -2.0 + math.sin(self.frame * 0.05) * 0.5

        elif self.state == 'happy':
            self.bob = math.sin(self.frame * 0.15) * 4.0

        # Re-render periodically for smooth bob/wobble animation
        if self.frame % 8 == 0:
            self._dirty = True

        # Blink — only when eyes would be showing (not during sleep/peek)
        if self.state in ('idle', 'walk', 'happy'):
            if not self.eye_open:
                self.blink_cooldown += 1
                if self.blink_cooldown > 4:
                    self.eye_open = True
                    self.blink_cooldown = 0
            else:
                if random.random() < 0.005:
                    self.eye_open = False
                    self.blink_cooldown = 0
        else:
            self.eye_open = True

        self.draw()

    # ── input handlers ────────────────────────────────────

    def flip(self):
        self.facing *= -1
        self._dirty = True

    def happy(self):
        if self.state != 'happy':
            self.state = 'happy'
            self.idle_frames = 0
            self._dirty = True
            # Pre-generate stable sparkle positions for the happy animation
            self._sparkles = []
            for _ in range(3):
                angle = random.random() * 2 * math.pi
                dist = 20 + random.random() * 15
                sr = 2 + random.random() * 3
                alpha_s = int(150 + 105 * random.random())
                self._sparkles.append((angle, dist, sr, alpha_s))

    def peek(self):
        if self.state != 'sleep' and self.state != 'happy':
            self.state = 'peek'
            self.idle_frames = 0
            self._dirty = True

    def on_press(self, event):
        self.dragging = True
        self.drag_off_x = event.x_root - self.x
        self.drag_off_y = event.y_root - self.y
        self.state = 'idle'
        self.vx = self.vy = 0.0
        self._dirty = True

    def on_drag(self, event):
        if self.dragging:
            self.x = event.x_root - self.drag_off_x
            self.y = event.y_root - self.drag_off_y

    def on_release(self, _event):
        self.dragging = False

    def on_right_click(self, event):
        self.menu.post(event.x_root, event.y_root)


# ── entry point with auto-restart ────────────────────────

if __name__ == '__main__':
    import traceback
    import time
    while True:
        try:
            pet = CuteGhost()
            if pet.user_exit:
                break
        except SystemExit:
            break
        except Exception:
            traceback.print_exc()
            print('[CuteGhost] Crashed - restarting in 2s...')
            time.sleep(2)
