import re
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# 8 Eye-Catching Designer Styles (Model chooses by name)
PALETTES = {
    "sunset_coral": {
        "bg_top": (45, 18, 58), "bg_bot": (118, 28, 72),
        "card_bg": (255, 255, 255, 242), "title": "#FFFFFF", "text": "#1E1B24",
        "muted": "#F5D0E6", "accent": "#FF5E62", "accent_alt": "#FF9966",
        "badge_bg": "#FF9966", "badge_text": "#230C2E", "shape": (255, 153, 102, 42),
    },
    "emerald_ivory": {
        "bg_top": (244, 249, 245), "bg_bot": (222, 240, 230),
        "card_bg": (255, 255, 255, 248), "title": "#0D2B20", "text": "#1F3A2E",
        "muted": "#4A6B5D", "accent": "#059669", "accent_alt": "#F59E0B",
        "badge_bg": "#059669", "badge_text": "#FFFFFF", "shape": (5, 150, 105, 28),
    },
    "royal_gold": {
        "bg_top": (24, 20, 48), "bg_bot": (54, 34, 92),
        "card_bg": (38, 30, 68, 238), "title": "#FFFDF5", "text": "#F3EEFF",
        "muted": "#C4B5FD", "accent": "#FBBF24", "accent_alt": "#F472B6",
        "badge_bg": "#FBBF24", "badge_text": "#1A1433", "shape": (251, 191, 36, 34),
    },
    "terracotta_cream": {
        "bg_top": (255, 248, 240), "bg_bot": (252, 232, 214),
        "card_bg": (255, 255, 255, 248), "title": "#291811", "text": "#3D261C",
        "muted": "#7C5848", "accent": "#E05A47", "accent_alt": "#2A9D8F",
        "badge_bg": "#291811", "badge_text": "#FFD166", "shape": (224, 90, 71, 30),
    },
    "forest_peach": {
        "bg_top": (15, 42, 46), "bg_bot": (26, 74, 78),
        "card_bg": (22, 58, 62, 238), "title": "#FFFFFF", "text": "#E6F4F1",
        "muted": "#99C9C4", "accent": "#FF8C69", "accent_alt": "#34D399",
        "badge_bg": "#FF8C69", "badge_text": "#0F2A2E", "shape": (52, 211, 153, 32),
    },
    "swiss_crimson": {
        "bg_top": (250, 247, 242), "bg_bot": (242, 235, 222),
        "card_bg": (255, 255, 255, 248), "title": "#141414", "text": "#27272A",
        "muted": "#6B655E", "accent": "#E63946", "accent_alt": "#E9C46A",
        "badge_bg": "#E63946", "badge_text": "#FFFFFF", "shape": (230, 57, 70, 26),
    },
    "obsidian_amber": {
        "bg_top": (20, 20, 23), "bg_bot": (36, 33, 40),
        "card_bg": (34, 34, 42, 240), "title": "#FFFFFF", "text": "#E4E4E7",
        "muted": "#A1A1AA", "accent": "#F59E0B", "accent_alt": "#EF4444",
        "badge_bg": "#F59E0B", "badge_text": "#141417", "shape": (245, 158, 11, 30),
    },
    "rose_slate": {
        "bg_top": (30, 27, 38), "bg_bot": (66, 34, 56),
        "card_bg": (255, 250, 252, 242), "title": "#FFF5F7", "text": "#2D1E2F",
        "muted": "#FBCFE8", "accent": "#EC4899", "accent_alt": "#F97316",
        "badge_bg": "#EC4899", "badge_text": "#FFFFFF", "shape": (236, 72, 153, 36),
    },
}
PALETTE_NAMES = list(PALETTES.keys())


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _text_size(draw: ImageDraw.ImageDraw, text: str, font) -> tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def _create_gradient_bg(w: int, h: int, top_rgb: tuple, bot_rgb: tuple) -> Image.Image:
    base = Image.new("RGBA", (w, h))
    draw = ImageDraw.Draw(base)
    for y in range(h):
        ratio = y / max(h - 1, 1)
        r = int(top_rgb[0] + (bot_rgb[0] - top_rgb[0]) * ratio)
        g = int(top_rgb[1] + (bot_rgb[1] - top_rgb[1]) * ratio)
        b = int(top_rgb[2] + (bot_rgb[2] - top_rgb[2]) * ratio)
        draw.line([(0, y), (w, y)], fill=(r, g, b, 255))
    return base


def _draw_arrow(draw: ImageDraw.ImageDraw, x1: int, y1: int, x2: int, y2: int, color: str):
    draw.line([(x1, y1), (x2, y2)], fill=color, width=5)
    # Right-pointing arrowhead
    draw.polygon([(x2, y2), (x2 - 12, y2 - 8), (x2 - 12, y2 + 8)], fill=color)


def _render_frame(
    title: str,
    key_points: list[str],
    pal: dict,
    badge: str,
    layout_type: str = "cards",
    visible_count: int | None = None,
) -> Image.Image:
    W, H = 1200, 675
    img = _create_gradient_bg(W, H, pal["bg_top"], pal["bg_bot"])
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)

    # Decorative geometric accents & dot-matrix
    sc = pal["shape"]
    odraw.ellipse([W - 260, -110, W + 90, 240], fill=sc)
    odraw.ellipse([W - 180, H - 220, W + 60, H + 40], outline=(sc[0], sc[1], sc[2], 70), width=6)
    odraw.ellipse([-90, H - 180, 140, H + 50], fill=sc)
    for dx in range(W - 240, W - 40, 26):
        for dy in range(42, 150, 26):
            odraw.ellipse([dx, dy, dx + 4, dy + 4], fill=(sc[0], sc[1], sc[2], 85))

    img = Image.alpha_composite(img, overlay)
    draw = ImageDraw.Draw(img, "RGBA")

    # Top dual-tone ribbon
    draw.rectangle([(0, 0), (int(W * 0.65), 10)], fill=pal["accent"])
    draw.rectangle([(int(W * 0.65), 0), (W, 10)], fill=pal["accent_alt"])

    f_badge = _load_font(15, bold=True)
    f_title = _load_font(40, bold=True)
    f_sub = _load_font(20, bold=True)
    f_num = _load_font(20, bold=True)
    f_body = _load_font(20, bold=False)
    f_footer = _load_font(18, bold=True)
    f_footer_r = _load_font(17, bold=False)

    margin_x = 64

    # 1. Clean Content Badge (Never says "ANIMATED")
    badge_text = badge.replace("ANIMATED", "").strip().upper() or "ENGINEERING INSIGHT"
    bw, bh = _text_size(draw, badge_text, f_badge)
    pad_x, pad_y = 18, 8
    badge_box = [margin_x, 36, margin_x + bw + pad_x * 2, 36 + bh + pad_y * 2]
    draw.rounded_rectangle(badge_box, radius=18, fill=pal["badge_bg"])
    draw.text((margin_x + pad_x, 36 + pad_y - 1), badge_text, font=f_badge, fill=pal["badge_text"])

    # 2. Headline
    y = badge_box[3] + 20
    for line in textwrap.wrap(title.strip(), width=40)[:2]:
        draw.text((margin_x, y), line, font=f_title, fill=pal["title"])
        _, lh = _text_size(draw, line, f_title)
        y += lh + 8

    y += 6
    draw.rounded_rectangle([margin_x, y, margin_x + 120, y + 6], radius=3, fill=pal["accent"])
    draw.rounded_rectangle([margin_x + 128, y, margin_x + 165, y + 6], radius=3, fill=pal["accent_alt"])
    y += 28

    points = [p.strip() for p in key_points if p and p.strip()][:4]
    show_n = len(points) if visible_count is None else min(visible_count, len(points))
    footer_top = H - 66
    avail_h = footer_top - y - 20

    # 3A. DYNAMIC ARCHITECTURE PIPELINE DIAGRAM (Connected Boxes + Arrows)
    if layout_type == "pipeline" and len(points) >= 2:
        n = len(points)
        arrow_gap = 42
        node_w = (W - margin_x * 2 - arrow_gap * (n - 1)) // n
        node_h = min(280, avail_h - 10)
        ny = y + (avail_h - node_h) // 2

        for idx in range(show_n):
            nx = margin_x + idx * (node_w + arrow_gap)
            pill_color = pal["accent"] if idx % 2 == 0 else pal["accent_alt"]

            # Shadow + Node Card
            draw.rounded_rectangle([nx + 5, ny + 7, nx + node_w + 5, ny + node_h + 7], radius=16, fill=(0, 0, 0, 32))
            draw.rounded_rectangle([nx, ny, nx + node_w, ny + node_h], radius=16, fill=pal["card_bg"])
            # Top node header bar
            draw.rounded_rectangle([nx, ny, nx + node_w, ny + 44], radius=16, fill=pill_color)
            draw.rectangle([nx, ny + 26, nx + node_w, ny + 44], fill=pill_color)
            step_lbl = f"STEP 0{idx + 1}"
            sw, sh = _text_size(draw, step_lbl, f_badge)
            draw.text((nx + (node_w - sw) // 2, ny + (44 - sh) // 2 - 1), step_lbl, font=f_badge, fill="#FFFFFF")

            # Split "Header: Detail" if colon exists
            pt = points[idx]
            if ":" in pt and len(pt.split(":", 1)[0]) <= 28:
                head, desc = pt.split(":", 1)
                head_lines = textwrap.wrap(head.strip(), width=max(14, node_w // 14))[:2]
                desc_lines = textwrap.wrap(desc.strip(), width=max(16, node_w // 12))[:4]
            else:
                head_lines = []
                desc_lines = textwrap.wrap(pt, width=max(16, node_w // 12))[:5]

            ty = ny + 60
            for hl in head_lines:
                draw.text((nx + 16, ty), hl, font=f_sub, fill=pal["accent"])
                ty += 26
            if head_lines:
                ty += 6
            for dl in desc_lines:
                draw.text((nx + 16, ty), dl, font=f_body, fill=pal["text"])
                ty += 26

            # Connecting Arrow to next node
            if idx < show_n - 1:
                ax1 = nx + node_w + 6
                ax2 = nx + node_w + arrow_gap - 6
                ay = ny + node_h // 2
                _draw_arrow(draw, ax1, ay, ax2, ay, pal["accent_alt"])

    # 3B. 2-COLUMN COMPARISON LAYOUT (Before vs After / A vs B)
    elif layout_type == "comparison" and len(points) >= 2:
        mid = len(points) // 2
        left_pts = points[:mid]
        right_pts = points[mid:]
        col_gap = 48
        col_w = (W - margin_x * 2 - col_gap) // 2
        col_h = min(300, avail_h)
        cy = y + (avail_h - col_h) // 2

        sides = [
            ("CHALLENGE / BEFORE", left_pts, pal["accent"], margin_x),
            ("SOLUTION / IMPACT", right_pts, pal["accent_alt"], margin_x + col_w + col_gap),
        ]
        for s_idx, (s_title, s_pts, s_color, sx) in enumerate(sides):
            if visible_count is not None and s_idx >= visible_count:
                continue
            draw.rounded_rectangle([sx + 5, cy + 7, sx + col_w + 5, cy + col_h + 7], radius=16, fill=(0, 0, 0, 30))
            draw.rounded_rectangle([sx, cy, sx + col_w, cy + col_h], radius=16, fill=pal["card_bg"])
            draw.rounded_rectangle([sx, cy, sx + col_w, cy + 48], radius=16, fill=s_color)
            draw.rectangle([sx, cy + 28, sx + col_w, cy + 48], fill=s_color)
            draw.text((sx + 22, cy + 14), s_title, font=f_badge, fill="#FFFFFF")

            ty = cy + 68
            for pt in s_pts:
                for wline in textwrap.wrap(f"• {pt}", width=38)[:3]:
                    draw.text((sx + 22, ty), wline, font=f_body, fill=pal["text"])
                    ty += 28
                ty += 12

    # 3C. MODERN BENTO / STACKED CARDS
    else:
        if len(points) == 4:
            gap = 20
            card_w = (W - margin_x * 2 - gap) // 2
            card_h = (avail_h - gap) // 2
            for idx in range(show_n):
                pt = points[idx]
                row, col = divmod(idx, 2)
                cx = margin_x + col * (card_w + gap)
                cy = y + row * (card_h + gap)
                draw.rounded_rectangle([cx + 5, cy + 7, cx + card_w + 5, cy + card_h + 7], radius=16, fill=(0, 0, 0, 28))
                draw.rounded_rectangle([cx, cy, cx + card_w, cy + card_h], radius=16, fill=pal["card_bg"])
                pill_color = pal["accent"] if idx % 2 == 0 else pal["accent_alt"]
                draw.rounded_rectangle([cx + 18, cy + 18, cx + 64, cy + 50], radius=10, fill=pill_color)
                num_str = f"0{idx + 1}"
                nw, nh = _text_size(draw, num_str, f_num)
                draw.text((cx + 18 + (46 - nw) // 2, cy + 18 + (32 - nh) // 2 - 1), num_str, font=f_num, fill="#FFFFFF")
                ty = cy + 62
                for wline in textwrap.wrap(pt, width=38)[:3]:
                    draw.text((cx + 20, ty), wline, font=f_body, fill=pal["text"])
                    ty += 27
        else:
            gap = 16
            n = max(len(points), 1)
            card_h = min(108, (avail_h - gap * (n - 1)) // n)
            card_w = W - margin_x * 2
            for idx in range(show_n):
                pt = points[idx]
                cy = y + idx * (card_h + gap)
                draw.rounded_rectangle([margin_x + 5, cy + 7, margin_x + card_w + 5, cy + card_h + 7], radius=16, fill=(0, 0, 0, 28))
                draw.rounded_rectangle([margin_x, cy, margin_x + card_w, cy + card_h], radius=16, fill=pal["card_bg"])
                pill_color = pal["accent"] if idx % 2 == 0 else pal["accent_alt"]
                draw.rounded_rectangle([margin_x, cy, margin_x + 12, cy + card_h], radius=6, fill=pill_color)
                bx, by = margin_x + 28, cy + (card_h - 42) // 2
                draw.rounded_rectangle([bx, by, bx + 52, by + 42], radius=12, fill=pill_color)
                num_str = f"0{idx + 1}"
                nw, nh = _text_size(draw, num_str, f_num)
                draw.text((bx + (52 - nw) // 2, by + (42 - nh) // 2 - 1), num_str, font=f_num, fill="#FFFFFF")
                wrapped = textwrap.wrap(pt, width=68)[:2]
                ty = cy + (card_h - len(wrapped) * 28) // 2
                for wline in wrapped:
                    draw.text((bx + 70, ty), wline, font=f_body, fill=pal["text"])
                    ty += 28

    # 4. Clean Measured Footer
    draw.line([(margin_x, footer_top), (W - margin_x, footer_top)], fill=(sc[0], sc[1], sc[2], 90), width=2)
    draw.text((margin_x, footer_top + 18), "Ahmar Wajahat  |  AI & ML Engineer", font=f_footer, fill=pal["accent"])
    right_footer = "github.com/Ahmarwajahat"
    rw, _ = _text_size(draw, right_footer, f_footer_r)
    draw.text((W - margin_x - rw, footer_top + 19), right_footer, font=f_footer_r, fill=pal["muted"])

    return img.convert("RGB")


def generate_linkedin_visual(
    title: str,
    key_points: list[str],
    filename: str = "visual.png",
    badge: str = "ENGINEERING INSIGHT",
    style_name: str | None = None,
    layout_type: str = "cards",
    is_animated: bool = False,
) -> str:
    """
    Model-driven visual generator:
    - Picks from 8 designer styles
    - Renders dynamic 'pipeline' diagram, 'comparison', or 'cards'
    - Outputs animated .gif or crisp .png based on is_animated
    """
    if style_name and style_name in PALETTES:
        pal = PALETTES[style_name]
    else:
        m = re.match(r"^\s*(\d+)\.", title)
        idx = (int(m.group(1)) - 1) if m else 0
        pal = PALETTES[PALETTE_NAMES[idx % len(PALETTE_NAMES)]]

    out_dir = Path("data/visuals")
    out_dir.mkdir(parents=True, exist_ok=True)

    if is_animated:
        gif_name = str(Path(filename).with_suffix(".gif"))
        out_path = out_dir / gif_name
        points = [p.strip() for p in key_points if p and p.strip()][:4]
        total_steps = 2 if layout_type == "comparison" else len(points)
        frames = [
            _render_frame(title, points, pal, badge, layout_type=layout_type, visible_count=i)
            for i in range(1, total_steps + 1)
        ]
        durations = [800] * max(len(frames) - 1, 0) + [2600]
        frames[0].save(out_path, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True)
        return str(out_path)

    img = _render_frame(title, key_points, pal, badge, layout_type=layout_type, visible_count=None)
    out_path = out_dir / filename
    img.save(out_path, format="PNG", optimize=True)
    return str(out_path)
