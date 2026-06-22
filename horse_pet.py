"""
桌面宠物 — 白色小马
A cute white pony that lives on your desktop.
Uses PIL for smooth, anti-aliased rendering.

Requirements: Python 3 + Pillow (pip install Pillow)
"""

import tkinter as tk
import random
import math
from PIL import Image, ImageDraw, ImageTk


class WhitePony:
    """A desktop pet — a cute white pony rendered with PIL."""

    W, H = 200, 220

    # ── colors (RGBA) ─────────────────────────────────────
    WHITE       = (255, 255, 255, 255)
    OFF_WHITE   = (248, 248, 248, 255)
    BODY        = (252, 252, 252, 255)
    MANE        = (235, 224, 212, 255)
    MANE_S      = (222, 211, 199, 255)   # mane shadow
    OUTLINE     = (215, 215, 215, 255)
    DARK        = (50, 50, 50, 255)       # pupil
    PINK_N      = (255, 175, 175, 255)    # nose
    PINK_IE     = (255, 200, 200, 255)    # inner ear
    BLUSH       = (255, 218, 218, 200)    # blush (semi)
    HOOF        = (225, 218, 210, 255)
    SHADOW      = (244, 244, 244, 255)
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
        self.y = float(self.screen_h - self.H - 60)

        self.root.geometry(f'{self.W}x{self.H}+{int(self.x)}+{int(self.y)}')
        self.root.configure(bg=self.BG_GRAY)

        self.cv = tk.Canvas(
            self.root, width=self.W, height=self.H,
            bg=self.BG_GRAY, highlightthickness=0)
        self.cv.pack()

        # ── state ──
        self.facing = 1
        self.state = 'idle'
        self.frame = 0
        self.idle_frames = 0
        self.bob = 0.0
        self.leg_swing = 0.0
        self.eye_open = True
        self.blink_cooldown = 0
        self.zzz_alpha = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.walk_duration = 0

        # drag
        self.dragging = False
        self.drag_off_x = 0.0
        self.drag_off_y = 0.0

        # exit handling
        self.user_exit = False

        # cached PIL image
        self._tk_img = None

        # ── menu ──
        self.menu = tk.Menu(self.root, tearoff=0, bg='white', fg='#333',
                            activebackground='#e0e0ff', activeforeground='#333',
                            font=('Microsoft YaHei', 9))
        self.menu.add_command(label='切换方向', command=self.flip)
        self.menu.add_command(label='开心一下', command=self.happy)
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

    # ── PIL rendering ─────────────────────────────────────

    def _render(self) -> Image.Image:
        """Render the horse at 4× resolution → downscale for AA."""
        S = 4
        w, h = self.W * S, self.H * S
        img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)

        cx, cy = 100 * S, 120 * S
        bob = self.bob * S
        bob_y = int(bob)

        # ── helpers ──
        def R(box):  # scale a (x0,y0,x1,y1) box
            return tuple(v * S for v in box)

        def P(*pts):  # scale points
            return [v * S for pt in pts for v in pt]

        # ── colours ──
        W  = self.WHITE
        OW = self.OFF_WHITE
        BD = self.BODY
        MN = self.MANE
        MS = self.MANE_S
        OL = self.OUTLINE
        DK = self.DARK
        PN = self.PINK_N
        IE = self.PINK_IE
        BL = self.BLUSH
        HF = self.HOOF
        SH = self.SHADOW

        # offset for bobbing
        by = bob_y

        # ── 1. Tail ──
        tx, ty = cx - 36, cy - 8 + by
        d.polygon([
            tx, ty,
            tx - 24*S, ty - 22*S,
            tx - 30*S, ty - 4*S,
            tx - 24*S, ty + 12*S,
            tx - 8*S,  ty + 6*S,
        ], fill=MN, outline=OL, width=max(1, S//2))

        # tail tuft
        d.polygon([
            tx - 16*S, ty - 10*S,
            tx - 32*S, ty - 24*S,
            tx - 36*S, ty - 8*S,
            tx - 28*S, ty,
        ], fill=MS, outline=OL, width=max(1, S//2))

        # ── 2. Back legs ──
        leg_h = 34
        for i, off in enumerate([-24, -14]):
            lx = cx + off
            ly = cy + 20 + by
            sw = int(self.leg_swing * S * (0.6 if i == 0 else -0.6))
            x0, x1 = lx - 4*S, lx + 4*S
            y0 = ly
            y1 = ly + leg_h*S + sw
            d.rectangle([x0, y0, x1, y1], fill=OW, outline=OL, width=max(1, S//2))

            # hoof
            hx0, hx1 = x0 + 2, x1 - 2
            hy0 = y1 - 5*S
            hy1 = y1
            d.ellipse([hx0, hy0, hx1, hy1], fill=HF, outline=OL, width=max(1, S//2))

        # ── 3. Body ──
        bw, bh = 60*S, 42*S
        body_box = [cx - bw//2, cy - bh//2 + by, cx + bw//2, cy + bh//2 + by]
        d.ellipse(body_box, fill=W, outline=OL, width=max(1, S//2))

        # belly highlight
        d.ellipse([
            cx - bw//4, cy - bh//5 + by,
            cx + bw//4, cy + bh//5 + by,
        ], fill=SH, outline=None)

        # ── 4. Front legs ──
        for i, off in enumerate([8, 18]):
            lx = cx + off
            ly = cy + 20 + by
            sw = int(self.leg_swing * S * (-0.6 if i == 0 else 0.6))
            x0, x1 = lx - 4*S, lx + 4*S
            y0 = ly
            y1 = ly + leg_h*S + sw
            d.rectangle([x0, y0, x1, y1], fill=OW, outline=OL, width=max(1, S//2))

            # hoof
            hx0, hx1 = x0 + 2, x1 - 2
            hy0 = y1 - 5*S
            hy1 = y1
            d.ellipse([hx0, hy0, hx1, hy1], fill=HF, outline=OL, width=max(1, S//2))

        # ── 5. Neck ──
        neck_pts = [
            cx + 22*S, cy - 12*S + by,
            cx + 26*S, cy + 2*S + by,
            cx + 40*S, cy - 14*S + by,
            cx + 38*S, cy - 24*S + by,
        ]
        d.polygon(neck_pts, fill=W, outline=OL, width=max(1, S//2))

        # ── 6. Head ──
        hr = 25 * S
        hx, hy = cx + 46*S, cy - 28*S
        head_box = [hx - hr, hy - hr + by, hx + hr, hy + hr + by]
        d.ellipse(head_box, fill=W, outline=OL, width=max(1, S//2))

        # cheek highlight
        d.ellipse([
            hx - hr//3, hy - hr//3 + by,
            hx + hr//3, hy + hr//3 + by,
        ], fill=SH, outline=None)

        # ── 7. Ears ──
        # Back ear
        d.polygon([
            hx - 12*S, hy - 22*S + by,
            hx - 18*S, hy - 38*S + by,
            hx - 6*S,  hy - 24*S + by,
        ], fill=W, outline=OL, width=max(1, S//2))
        d.polygon([
            hx - 12*S, hy - 24*S + by,
            hx - 16*S, hy - 35*S + by,
            hx - 8*S,  hy - 25*S + by,
        ], fill=IE, outline=None)

        # Front ear
        d.polygon([
            hx - 2*S,  hy - 24*S + by,
            hx + 4*S,  hy - 40*S + by,
            hx + 6*S,  hy - 24*S + by,
        ], fill=W, outline=OL, width=max(1, S//2))
        d.polygon([
            hx - 1*S,  hy - 25*S + by,
            hx + 3*S,  hy - 37*S + by,
            hx + 5*S,  hy - 25*S + by,
        ], fill=IE, outline=None)

        # ── 8. Mane ──
        man_pts = [
            hx + 20*S, hy - 16*S + by,
            hx + 34*S, hy - 28*S + by,
            hx + 40*S, hy - 10*S + by,
            hx + 34*S, hy + 4*S + by,
            hx + 26*S, hy - 2*S + by,
            hx + 22*S, hy - 8*S + by,
        ]
        d.polygon(man_pts, fill=MN, outline=OL, width=max(1, S//2))

        # mane strands
        d.polygon([
            hx + 22*S, hy - 12*S + by,
            hx + 36*S, hy - 22*S + by,
            hx + 38*S, hy - 6*S + by,
            hx + 30*S, hy + 2*S + by,
            hx + 26*S, hy - 4*S + by,
        ], fill=MS, outline=None)

        # forelock
        d.polygon([
            hx + 4*S,  hy - 22*S + by,
            hx + 16*S, hy - 36*S + by,
            hx + 18*S, hy - 18*S + by,
            hx + 10*S, hy - 16*S + by,
        ], fill=MN, outline=OL, width=max(1, S//2))

        d.polygon([
            hx + 6*S,  hy - 20*S + by,
            hx + 14*S, hy - 32*S + by,
            hx + 15*S, hy - 18*S + by,
        ], fill=MS, outline=None)

        # ── 9. Eye ──
        ex, ey = hx + 10*S, hy - 4*S + by
        eye_r = 7 * S

        if self.state == 'sleep':
            # closed — gentle upward curve (contented)
            d.arc(
                [ex - eye_r, ey - eye_r//2, ex + eye_r, ey + eye_r//2],
                180, 360, fill=DK, width=2*S)
        elif not self.eye_open:
            # blink — straight line
            d.line([ex - eye_r, ey, ex + eye_r, ey], fill=DK, width=2*S)
        else:
            # open eye — big dark eye with catchlights
            d.ellipse(
                [ex - eye_r, ey - eye_r + 2, ex + eye_r, ey + eye_r - 2],
                fill=DK, outline=None)

            # primary catchlight (large)
            d.ellipse(
                [ex - eye_r//3, ey - eye_r + 4, ex + eye_r//3, ey - 1],
                fill=W, outline=None)

            # secondary catchlight (small)
            d.ellipse(
                [ex + eye_r//3, ey - eye_r//2, ex + eye_r - 2, ey - 1],
                fill=W, outline=None)

        # ── 10. Nose ──
        nx, ny = hx + 22*S, hy + 6*S + by
        nr = 4 * S
        d.ellipse([nx - nr, ny - nr//2, nx + nr, ny + nr//2 + 2],
                  fill=PN, outline=None)
        # nostril dot
        nd = 1 * S
        d.ellipse([nx - nd, ny, nx + nd, ny + 2*S], fill=OL, outline=None)

        # ── 11. Mouth ──
        d.arc(
            [hx + 18*S, hy + 8*S + by, hx + 26*S, hy + 14*S + by],
            180, 360, fill='#ccc', width=S)

        # ── 12. Blush ──
        d.ellipse([
            hx + 4*S, hy + 2*S + by,
            hx + 12*S, hy + 10*S + by,
        ], fill=BL, outline=None)

        # ── 13. Wink sparkle (happy) ──
        if self.state == 'happy':
            sp_x = ex + eye_r + 6*S
            sp_y = ey - eye_r
            for r in range(1, 4):
                alpha = 255 - r * 60
                if alpha < 0:
                    alpha = 0
                d.ellipse(
                    [sp_x - r*S, sp_y - r*S, sp_x + r*S, sp_y + r*S],
                    fill=(255, 255, 200, alpha), outline=None)

        # ── 14. Zzz (sleeping) ──
        if self.state == 'sleep':
            alpha = self.zzz_alpha
            gray = int(180 + (100 - 180) * alpha)
            z_color = (gray, gray, gray, 255)
            d.text(
                (hx + 30*S, hy - 45*S + by),
                'Zzz', fill=z_color,
                font=None,  # uses default font
            )
            # draw Zzz as simple shapes since PIL font varies by platform
            z_x = hx + 30*S
            z_y = hy - 44*S + by
            sz = 6 + int(3 * alpha)
            for zi in range(3):
                zi_y = z_y + zi * 11 * S // 4
                zi_sz = sz - zi
                if zi_sz < 4:
                    zi_sz = 4
                d.text((z_x, zi_y), 'Z', fill=z_color, font=None)

        # ── final: scale down ──
        return img.resize((self.W, self.H), Image.LANCZOS)

    # ── display ───────────────────────────────────────────

    def draw(self):
        img = self._render()
        if self.facing == -1:
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
        self._tk_img = ImageTk.PhotoImage(img)
        self.cv.delete('all')
        self.cv.create_image(self.W // 2, self.H // 2, image=self._tk_img)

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
            if self.idle_frames > random.randint(150, 420):
                roll = random.random()
                if roll < 0.55:
                    self._start_walk()
                elif roll < 0.70:
                    self.state = 'sleep'
                    self.zzz_alpha = 0.0
                self.idle_frames = 0

        elif self.state == 'walk':
            self.walk_duration -= 1
            if self.walk_duration <= 0:
                self.state = 'idle'
                self.vx = 0.0
                self.vy = 0.0
                self.leg_swing = 0.0

        elif self.state == 'sleep':
            self.zzz_alpha = min(1.0, self.zzz_alpha + 0.015)
            if self.idle_frames > random.randint(400, 800):
                self.state = 'idle'
                self.idle_frames = 0

        elif self.state == 'happy':
            if self.idle_frames > 80:
                self.state = 'idle'

    def _start_walk(self):
        margin = 120
        tx = random.randint(margin, self.screen_w - self.W - margin)
        ty = random.randint(max(50, self.screen_h // 3),
                            self.screen_h - self.H - 40)
        dur = random.randint(80, 240)

        dx = tx - self.x
        speed = random.uniform(1.0, 2.2)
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
        if self.state == 'idle':
            self.bob = math.sin(self.frame * 0.04) * 1.5
            self.leg_swing *= 0.9

        elif self.state == 'walk':
            self.bob = math.sin(self.frame * 0.22) * 2.2
            self.leg_swing = math.sin(self.frame * 0.30) * 5

        elif self.state == 'sleep':
            self.bob = math.sin(self.frame * 0.025) * 1.0
            self.leg_swing *= 0.95

        elif self.state == 'happy':
            self.bob = math.sin(self.frame * 0.18) * 4.0
            self.leg_swing *= 0.9

        # blink
        if not self.eye_open:
            self.blink_cooldown += 1
            if self.blink_cooldown > 4:
                self.eye_open = True
                self.blink_cooldown = 0
        else:
            if random.random() < 0.006:
                self.eye_open = False
                self.blink_cooldown = 0

        self.draw()

    # ── input handlers ────────────────────────────────────

    def flip(self):
        self.facing *= -1

    def happy(self):
        if self.state != 'happy':
            self.state = 'happy'
            self.idle_frames = 0

    def on_press(self, event):
        self.dragging = True
        self.drag_off_x = event.x_root - self.x
        self.drag_off_y = event.y_root - self.y
        self.state = 'idle'
        self.vx = self.vy = 0.0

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
            pet = WhitePony()
            if pet.user_exit:
                break
        except SystemExit:
            break
        except Exception:
            traceback.print_exc()
            print('⚠  WhitePony crashed — restarting in 2s...')
            time.sleep(2)
