import math
import os
import random
import tkinter as tk
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageTk


INTRO_LINE_1 = "FOR YOU"
INTRO_LINE_2 = "KATH"
ROMANTIC_QUOTE = "Even from tiny dust, something beautiful blooms for you  ✦"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BOUQUET_IMAGE_PATH = os.path.join(SCRIPT_DIR, "pink_violet_lily_bouquet.jpg")

WIDTH = 860
HEIGHT = 840
CX = WIDTH * 0.5
CY = HEIGHT * 0.47

BG_RGB = np.array([3, 1, 6], dtype=np.uint8)
RNG = random.Random(20261218)
NP_RNG = np.random.default_rng(20261218)


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def mix_rgb(c1, c2, t):
    k = clamp(t, 0.0, 1.0)
    return (
        int(lerp(c1[0], c2[0], k)),
        int(lerp(c1[1], c2[1], k)),
        int(lerp(c1[2], c2[2], k)),
    )


def load_font(size):
    candidates = [
        r"C:\Windows\Fonts\georgiab.ttf",
        r"C:\Windows\Fonts\timesbd.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                pass
    return ImageFont.load_default()


def load_realistic_bouquet():
    """Load the studio pink & violet lily bouquet and fit it cleanly on black."""
    src = Image.open(BOUQUET_IMAGE_PATH).convert("RGB")
    src_arr = np.asarray(src)

    mask = src_arr.max(axis=2) > 12
    ys, xs = np.where(mask)
    if len(xs) > 0:
        pad = 6
        x0 = max(0, int(xs.min()) - pad)
        x1 = min(src.width, int(xs.max()) + pad)
        y0 = max(0, int(ys.min()) - pad)
        y1 = min(src.height, int(ys.max()) + pad)
        src = src.crop((x0, y0, x1, y1))

    max_w = WIDTH - 95
    max_h = HEIGHT - 105
    scale = min(max_w / src.width, max_h / src.height)
    new_w = max(2, int(src.width * scale))
    new_h = max(2, int(src.height * scale))
    resized = src.resize((new_w, new_h), Image.Resampling.LANCZOS)

    canvas_img = Image.new("RGB", (WIDTH, HEIGHT), (0, 0, 0))
    paste_x = (WIDTH - new_w) // 2
    paste_y = max(14, (HEIGHT - 68 - new_h) // 2)
    canvas_img.paste(resized, (paste_x, paste_y))

    return np.asarray(canvas_img, dtype=np.uint8)


def render_intro_text_targets(n_particles):
    """
    Render 'FOR YOU' / 'KATH' onto an offscreen mask and sample glowing stardust
    target coordinates + luminous pink-to-violet gradient colors for all particles.
    """
    mask_img = Image.new("L", (WIDTH, HEIGHT), 0)
    draw = ImageDraw.Draw(mask_img)

    font_top = load_font(62)
    font_main = load_font(146)

    b1 = draw.textbbox((0, 0), INTRO_LINE_1, font=font_top)
    w1, h1 = b1[2] - b1[0], b1[3] - b1[1]
    b2 = draw.textbbox((0, 0), INTRO_LINE_2, font=font_main)
    w2, h2 = b2[2] - b2[0], b2[3] - b2[1]

    y1 = int(CY - 98 - h1 * 0.5)
    y2 = int(CY + 24 - h2 * 0.5)

    draw.text((int(CX - w1 * 0.5) - b1[0], y1 - b1[1]), INTRO_LINE_1, fill=255, font=font_top)
    draw.text((int(CX - w2 * 0.5) - b2[0], y2 - b2[1]), INTRO_LINE_2, fill=255, font=font_main)

   
    hx, hy = CX, y2 + h2 + 44
    heart_pts = []
    for s in range(40):
        a = (s / 40.0) * math.tau
        px = hx + 1.35 * (16 * math.sin(a) ** 3)
        py = hy - 1.35 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))
        heart_pts.append((px, py))
    draw.polygon(heart_pts, fill=255)

    mask_arr = np.asarray(mask_img)
    ty_all, tx_all = np.where(mask_arr > 128)
    n_text = int(n_particles * 0.78)
    n_halo = n_particles - n_text

    replace_flag = len(tx_all) < n_text
    sel = NP_RNG.choice(len(tx_all), size=n_text, replace=replace_flag)
    text_x = tx_all[sel].astype(np.float32) + NP_RNG.uniform(-0.6, 0.6, size=n_text).astype(np.float32)
    text_y = ty_all[sel].astype(np.float32) + NP_RNG.uniform(-0.6, 0.6, size=n_text).astype(np.float32)

    
    h_ang = NP_RNG.uniform(0.0, math.tau, size=n_halo).astype(np.float32)
    h_rx = NP_RNG.uniform(220.0, 410.0, size=n_halo).astype(np.float32)
    h_ry = NP_RNG.uniform(130.0, 290.0, size=n_halo).astype(np.float32)
    halo_x = np.clip(CX + np.cos(h_ang) * h_rx, 10, WIDTH - 10).astype(np.float32)
    halo_y = np.clip(CY + np.sin(h_ang) * h_ry, 10, HEIGHT - 10).astype(np.float32)

    mx = np.concatenate([text_x, halo_x])
    my = np.concatenate([text_y, halo_y])

    perm = NP_RNG.permutation(n_particles)
    mx = mx[perm]
    my = my[perm]

    x_t = np.clip((mx - 140.0) / (WIDTH - 280.0), 0.0, 1.0)
    y_t = np.clip((my - (CY - 140.0)) / 260.0, 0.0, 1.0)
    r_ch = np.clip(255.0 - 65.0 * x_t * y_t, 160, 255)
    g_ch = np.clip(218.0 - 120.0 * y_t - 35.0 * x_t, 72, 240)
    b_ch = np.clip(242.0 + 13.0 * x_t - 18.0 * (1.0 - y_t), 205, 255)
    text_col = np.stack([r_ch, g_ch, b_ch], axis=1).astype(np.uint8)

    return mx, my, text_col


def build_stardust_system(bouquet_rgb, total_particles=36000):

    arr = bouquet_rgb.astype(np.float32)
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    gx = np.abs(np.diff(luma, axis=1, prepend=luma[:, :1]))
    gy = np.abs(np.diff(luma, axis=0, prepend=luma[:1, :]))
    edges = np.hypot(gx, gy)

    valid_mask = arr.max(axis=2) > 14
    vy, vx = np.where(valid_mask)

    v_luma = luma[vy, vx]
    v_edge = edges[vy, vx]
    weights = (0.42 + (v_luma / 255.0) * 1.15 + np.clip(v_edge / 36.0, 0.0, 2.5) * 1.55)
    probs = weights / weights.sum()

    n = min(total_particles, len(vx))
    chosen = NP_RNG.choice(len(vx), size=n, replace=False, p=probs)
    cy_idx = vy[chosen]
    cx_idx = vx[chosen]

    tx = cx_idx.astype(np.float32) + NP_RNG.uniform(-0.25, 0.25, size=n).astype(np.float32)
    ty = cy_idx.astype(np.float32) + NP_RNG.uniform(-0.25, 0.25, size=n).astype(np.float32)

    raw_norm = np.clip(arr[cy_idx, cx_idx] / 255.0, 0.0, 1.0)
    lifted = (raw_norm ** 0.66) * 255.0
    lum_c = (0.299 * lifted[:, 0:1] + 0.587 * lifted[:, 1:2] + 0.114 * lifted[:, 2:3])
    sat_c = lum_c + (lifted - lum_c) * 1.82
    sat_c[:, 0] *= 1.08
    sat_c[:, 2] *= 1.10
    bouquet_col = np.clip(sat_c, 0, 255).astype(np.uint8)

    is_soft_2x2 = (v_luma[chosen] > 26) & (NP_RNG.random(n) < 0.94)
    is_star_glow = (v_luma[chosen] > 90) & (NP_RNG.random(n) < 0.48)

   
    mx, my, text_col = render_intro_text_targets(n)

   
    ang = NP_RNG.uniform(0.0, math.tau, size=n).astype(np.float32)
    dist = NP_RNG.uniform(70.0, 500.0, size=n).astype(np.float32)
    sx = np.clip(CX + np.cos(ang) * dist + NP_RNG.uniform(-110, 110, size=n), 6, WIDTH - 8).astype(np.float32)
    sy = np.clip(CY + np.sin(ang) * dist * 0.92 + NP_RNG.uniform(-90, 90, size=n), 6, HEIGHT - 8).astype(np.float32)

    
    sh_ang = np.arctan2(ty - CY, tx - CX) + NP_RNG.uniform(-0.95, 0.95, size=n)
    sh_dist = NP_RNG.uniform(165.0, 475.0, size=n)
    ex = np.clip(tx + np.cos(sh_ang) * sh_dist, 6, WIDTH - 8).astype(np.float32)
    ey = np.clip(ty + np.sin(sh_ang) * sh_dist * 0.90, 6, HEIGHT - 8).astype(np.float32)

    swirl_sign = NP_RNG.choice(np.array([-1.0, 1.0], dtype=np.float32), size=n)
    swirl = (NP_RNG.uniform(50.0, 195.0, size=n).astype(np.float32)) * swirl_sign

    phase = NP_RNG.uniform(0.0, math.tau, size=n).astype(np.float32)
    drift_speed = NP_RNG.uniform(1.0, 2.6, size=n).astype(np.float32)
    twinkle_speed = NP_RNG.uniform(2.0, 5.2, size=n).astype(np.float32)
    hover_amp = NP_RNG.uniform(0.30, 0.80, size=n).astype(np.float32)

    
    x_norm = np.clip(mx / float(WIDTH), 0.0, 1.0).astype(np.float32)
    text_delay = np.clip(x_norm * 0.28 + NP_RNG.uniform(0.0, 0.16, size=n), 0.0, 0.44).astype(np.float32)

    y_norm = np.clip((HEIGHT - ty) / float(HEIGHT), 0.0, 1.0).astype(np.float32)
    gather_delay = np.clip(y_norm * 0.34 + NP_RNG.uniform(0.0, 0.15, size=n), 0.0, 0.48).astype(np.float32)
    shatter_delay = np.clip((1.0 - y_norm) * 0.34 + NP_RNG.uniform(0.0, 0.15, size=n), 0.0, 0.48).astype(np.float32)

    return {
        "n": n,
        "tx": tx,
        "ty": ty,
        "mx": mx,
        "my": my,
        "sx": sx,
        "sy": sy,
        "ex": ex,
        "ey": ey,
        "bouquet_col": bouquet_col.astype(np.float32),
        "text_col": text_col.astype(np.float32),
        "is_soft": is_soft_2x2,
        "is_glow": is_star_glow,
        "swirl": swirl,
        "phase": phase,
        "drift_speed": drift_speed,
        "twinkle_speed": twinkle_speed,
        "hover_amp": hover_amp,
        "text_delay": text_delay,
        "gather_delay": gather_delay,
        "shatter_delay": shatter_delay,
        "push_x": np.zeros(n, dtype=np.float32),
        "push_y": np.zeros(n, dtype=np.float32),
    }


class ForYouKathBouquetApp:
    def __init__(self, root):
        self.root = root
        self.root.title("FOR YOU KATH — Pink & Violet Stardust Lily Bouquet")
        self.root.configure(bg="#030106")
        self.root.resizable(False, False)

        bouquet_rgb = load_realistic_bouquet()
        self.frag = build_stardust_system(bouquet_rgb, total_particles=36000)

        self.cv = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg="#030106", highlightthickness=0)
        self.cv.pack()

        self.bg_buf = np.empty((HEIGHT, WIDTH, 3), dtype=np.uint8)
        self.bg_buf[:, :] = BG_RGB

       
        self.star_x = NP_RNG.integers(10, WIDTH - 10, size=150)
        self.star_y = NP_RNG.integers(10, HEIGHT - 10, size=150)
        self.star_phase = NP_RNG.uniform(0.0, math.tau, size=150).astype(np.float32)
        self.star_col = np.array(
            [mix_rgb((172, 82, 242), (255, 224, 244), RNG.random()) for _ in range(150)],
            dtype=np.uint8,
        )

        self.frame_buf = self.bg_buf.copy()
        self.trail_buf = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)

        self.photo = ImageTk.PhotoImage(Image.fromarray(self.frame_buf))
        self.img_item = self.cv.create_image(0, 0, anchor=tk.NW, image=self.photo)

        # Subtle romantic quote at the bottom (fades in smoothly as the lily bouquet blooms)
        self.quote_item = self.cv.create_text(
            CX, HEIGHT - 40,
            text=ROMANTIC_QUOTE,
            fill="#030106",
            font=("Georgia", 14, "italic"),
        )
        self.hint_item = self.cv.create_text(
            CX, HEIGHT - 14,
            text=f"{self.frag['n']:,} glowing dust particles  •  Move mouse to stir  •  R: Replay  •  Space: Pause  •  ↑/↓: Speed",
            fill="#7b5696",
            font=("Segoe UI", 9),
        )

        self.paused = False
        self.speed_mult = 1.0
        self.sim_time = 0.0
        self.phase_idx = 0
        self.phase_t = 0.0
        self.mouse_x = -9999.0
        self.mouse_y = -9999.0
        self.mouse_active = False

        
        self.phases = [
            ("drift", 1.0),
            ("to_text", 2.6),
            ("hold_text", 2.4),
            ("text_to_lily", 4.0),
            ("hold_lily", None),
        ]

        self.root.bind("<space>", self._toggle_pause)
        self.root.bind("<Up>", self._speed_up)
        self.root.bind("<Down>", self._speed_down)
        self.root.bind("<r>", self._replay)
        self.root.bind("<R>", self._replay)
        self.cv.bind("<Motion>", self._on_mouse_move)
        self.cv.bind("<Leave>", self._on_mouse_leave)

        self._tick()

    def _toggle_pause(self, _e=None):
        self.paused = not self.paused

    def _speed_up(self, _e=None):
        self.speed_mult = clamp(self.speed_mult + 0.25, 0.35, 2.5)

    def _speed_down(self, _e=None):
        self.speed_mult = clamp(self.speed_mult - 0.25, 0.35, 2.5)

    def _on_mouse_move(self, e):
        self.mouse_x = float(e.x)
        self.mouse_y = float(e.y)
        self.mouse_active = True

    def _on_mouse_leave(self, _e):
        self.mouse_active = False

    def _replay(self, _e=None):
        """Replay from the beginning ('FOR YOU KATH' -> Lily Bouquet) on pressing R."""
        self.phase_idx = 0
        self.phase_t = 0.0
        self.paused = False
        self.trail_buf.fill(0)

    def _tick(self):
        dt = 0.025 * self.speed_mult
        if not self.paused:
            self.sim_time += dt
            self.phase_t += dt

            phase_name, phase_dur = self.phases[self.phase_idx]
            if phase_dur is not None and self.phase_t >= phase_dur:
                self.phase_t = 0.0
                self.phase_idx = min(self.phase_idx + 1, len(self.phases) - 1)
                phase_name, phase_dur = self.phases[self.phase_idx]

            p_norm = 1.0 if phase_dur is None else clamp(self.phase_t / phase_dur, 0.0, 1.0)
            self._render_frame(phase_name, p_norm)

        self.root.after(18, self._tick)

    def _swirl_interp(self, x0, y0, x1, y1, delay, p_norm, swirl_scale=1.0):
        local_t = np.clip((p_norm - delay) / (1.0 - delay), 0.0, 1.0)
        k = np.where(local_t < 0.5, 4.0 * local_t ** 3, 1.0 - ((-2.0 * local_t + 2.0) ** 3) * 0.5)
        bx = x0 + (x1 - x0) * k
        by = y0 + (y1 - y0) * k
        dx = x1 - x0
        dy = y1 - y0
        inv_d = 1.0 / (np.hypot(dx, dy) + 1e-4)
        nx = -dy * inv_d
        ny = dx * inv_d
        arc = np.sin(k * math.pi) * (self.frag["swirl"] * swirl_scale)
        return bx + nx * arc, by + ny * arc, k

    def _render_frame(self, phase, p_norm):
        f = self.frag
        t = self.sim_time
        tx, ty = f["tx"], f["ty"]
        mx, my = f["mx"], f["my"]
        sx, sy = f["sx"], f["sy"]
        ex, ey = f["ex"], f["ey"]
        phase_arr = f["phase"]

        
        if phase == "drift":
            fx = sx + np.cos(t * f["drift_speed"] + phase_arr) * 16.0
            fy = sy + np.sin(t * f["drift_speed"] * 0.85 + phase_arr) * 16.0
            bouquet_mix = 0.0
            trail_decay = 175
            caption_alpha = 0.0
            boost_soft = False

        elif phase == "to_text":
            bx, by, k = self._swirl_interp(sx, sy, mx, my, f["text_delay"], p_norm, swirl_scale=0.68)
            hover = (1.0 - k) * 7.0 + f["hover_amp"] * 0.85
            fx = bx + np.cos(t * 2.4 + phase_arr) * hover
            fy = by + np.sin(t * 2.2 + phase_arr) * hover
            bouquet_mix = 0.0
            trail_decay = int(lerp(185, 85, p_norm))
            caption_alpha = 0.0
            boost_soft = False

        elif phase == "hold_text":
            fx = mx + np.cos(t * 2.3 + phase_arr) * (f["hover_amp"] * 0.85)
            fy = my + np.sin(t * 2.1 + phase_arr) * (f["hover_amp"] * 0.85)
            bouquet_mix = 0.0
            trail_decay = 75
            caption_alpha = 0.0
            boost_soft = False

        elif phase == "text_to_lily":
            bx, by, k = self._swirl_interp(mx, my, tx, ty, f["gather_delay"], p_norm, swirl_scale=1.05)
            hover = (1.0 - k) * 9.0 + f["hover_amp"]
            fx = bx + np.cos(t * 2.3 + phase_arr) * hover
            fy = by + np.sin(t * 2.0 + phase_arr) * hover
            bouquet_mix = clamp(p_norm * 1.15, 0.0, 1.0)
            trail_decay = int(lerp(190, 90, clamp((p_norm - 0.60) / 0.40, 0.0, 1.0)))
            caption_alpha = clamp((p_norm - 0.55) / 0.45, 0.0, 1.0)
            boost_soft = p_norm > 0.45

        elif phase == "hold_lily":
           
            fx = tx + np.cos(t * 2.0 + phase_arr) * f["hover_amp"]
            fy = ty + np.sin(t * 1.8 + phase_arr) * f["hover_amp"]
            bouquet_mix = 1.0
            trail_decay = 78
            caption_alpha = 1.0
            boost_soft = True

        else:  
            bx, by, k = self._swirl_interp(tx, ty, ex, ey, f["shatter_delay"], p_norm, swirl_scale=0.85)
            fx = bx + np.cos(t * 2.6 + phase_arr) * (f["hover_amp"] + k * 13.0)
            fy = by + np.sin(t * 2.4 + phase_arr) * (f["hover_amp"] + k * 13.0)
            bouquet_mix = clamp(1.0 - p_norm * 0.65, 0.25, 1.0)
            trail_decay = int(lerp(90, 188, clamp(p_norm * 1.6, 0.0, 1.0)))
            caption_alpha = clamp(1.0 - p_norm * 1.35, 0.0, 1.0)
            boost_soft = p_norm < 0.35

       
        if self.mouse_active:
            mdx = fx - self.mouse_x
            mdy = fy - self.mouse_y
            mdist2 = mdx * mdx + mdy * mdy
            radius = 96.0
            inside = mdist2 < (radius * radius)
            if np.any(inside):
                mdist = np.sqrt(mdist2[inside]) + 1e-3
                force = (1.0 - mdist / radius) * 44.0
                f["push_x"][inside] += ((mdx[inside] / mdist) * force - f["push_x"][inside]) * 0.35
                f["push_y"][inside] += ((mdy[inside] / mdist) * force - f["push_y"][inside]) * 0.35
            f["push_x"][~inside] *= 0.86
            f["push_y"][~inside] *= 0.86
        else:
            f["push_x"] *= 0.86
            f["push_y"] *= 0.86

        fx = fx + f["push_x"]
        fy = fy + f["push_y"]

        self.trail_buf = ((self.trail_buf.astype(np.uint16) * trail_decay) >> 8).astype(np.uint8)
        np.maximum(self.bg_buf, self.trail_buf, out=self.frame_buf)

        bg_tw = (0.35 + 0.65 * np.sin(t * 2.4 + self.star_phase))[:, None]
        self.frame_buf[self.star_y, self.star_x] = (self.star_col * bg_tw).astype(np.uint8)

        
        if bouquet_mix <= 0.001:
            base_c = f["text_col"]
        elif bouquet_mix >= 0.999:
            base_c = f["bouquet_col"]
        else:
            base_c = f["text_col"] * (1.0 - bouquet_mix) + f["bouquet_col"] * bouquet_mix

        tw = (0.74 + 0.26 * np.sin(t * f["twinkle_speed"] + phase_arr))[:, None]
        lit_core = np.clip(base_c * tw, 0, 255).astype(np.uint8)

        xi = np.rint(fx).astype(np.int32)
        yi = np.rint(fy).astype(np.int32)
        valid = (xi >= 2) & (xi < WIDTH - 3) & (yi >= 2) & (yi < HEIGHT - 3)

        vx = xi[valid]
        vy = yi[valid]
        vc = lit_core[valid]

       
        self.frame_buf[vy, vx] = np.maximum(self.frame_buf[vy, vx], vc)
        self.trail_buf[vy, vx] = np.maximum(self.trail_buf[vy, vx], vc)

        
        if boost_soft:
            soft_mask = valid & f["is_soft"]
            if np.any(soft_mask):
                sx_i = xi[soft_mask]
                sy_i = yi[soft_mask]
                sc = (lit_core[soft_mask].astype(np.uint16) * 240 >> 8).astype(np.uint8)
                sc_diag = (lit_core[soft_mask].astype(np.uint16) * 190 >> 8).astype(np.uint8)
                self.frame_buf[sy_i, sx_i + 1] = np.maximum(self.frame_buf[sy_i, sx_i + 1], sc)
                self.frame_buf[sy_i + 1, sx_i] = np.maximum(self.frame_buf[sy_i + 1, sx_i], sc)
                self.frame_buf[sy_i + 1, sx_i + 1] = np.maximum(self.frame_buf[sy_i + 1, sx_i + 1], sc_diag)

   
        glow_mask = valid & f["is_glow"]
        if np.any(glow_mask):
            gx = xi[glow_mask]
            gy = yi[glow_mask]
            gh = (lit_core[glow_mask].astype(np.uint16) * 175 >> 8).astype(np.uint8)
            self.frame_buf[gy, gx - 1] = np.maximum(self.frame_buf[gy, gx - 1], gh)
            self.frame_buf[gy, gx + 1] = np.maximum(self.frame_buf[gy, gx + 1], gh)
            self.frame_buf[gy - 1, gx] = np.maximum(self.frame_buf[gy - 1, gx], gh)
            self.frame_buf[gy + 1, gx] = np.maximum(self.frame_buf[gy + 1, gx], gh)

       
        q_rgb = mix_rgb((3, 1, 6), (255, 222, 244), caption_alpha)
        self.cv.itemconfigure(self.quote_item, fill=f"#{q_rgb[0]:02x}{q_rgb[1]:02x}{q_rgb[2]:02x}")

        self.photo = ImageTk.PhotoImage(Image.fromarray(self.frame_buf))
        self.cv.itemconfigure(self.img_item, image=self.photo)


def main():
    root = tk.Tk()
    ForYouKathBouquetApp(root)
    try:
        root.mainloop()
    except tk.TclError:
        pass


if __name__ == "__main__":
    main()
