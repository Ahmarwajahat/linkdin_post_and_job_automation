import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# 8 Cohesive Designer Palettes (Har post ki saari slides ek hi theme use karengi)
THEMES = {
    "obsidian_amber": {
        "bg": (15, 18, 28),
        "card": (26, 31, 46),
        "card_border": (52, 60, 84),
        "accent": (245, 158, 11),
        "accent_soft": (62, 46, 20),
        "accent_2": (20, 184, 166),
        "text": (248, 250, 252),
        "muted": (175, 185, 205),
        "badge_text": (15, 18, 28),
    },
    "emerald_ivory": {
        "bg": (246, 248, 245),
        "card": (255, 255, 255),
        "card_border": (214, 226, 218),
        "accent": (13, 122, 95),
        "accent_soft": (225, 244, 237),
        "accent_2": (217, 119, 6),
        "text": (20, 32, 28),
        "muted": (82, 100, 94),
        "badge_text": (255, 255, 255),
    },
    "sunset_coral": {
        "bg": (253, 247, 244),
        "card": (255, 255, 255),
        "card_border": (238, 216, 208),
        "accent": (224, 90, 71),
        "accent_soft": (253, 232, 228),
        "accent_2": (30, 64, 175),
        "text": (30, 24, 24),
        "muted": (105, 92, 90),
        "badge_text": (255, 255, 255),
    },
    "royal_gold": {
        "bg": (18, 24, 43),
        "card": (30, 39, 66),
        "card_border": (60, 74, 112),
        "accent": (234, 179, 8),
        "accent_soft": (68, 56, 22),
        "accent_2": (96, 165, 250),
        "text": (248, 250, 252),
        "muted": (180, 192, 218),
        "badge_text": (18, 24, 43),
    },
    "terracotta_cream": {
        "bg": (249, 244, 236),
        "card": (255, 253, 250),
        "card_border": (228, 214, 198),
        "accent": (194, 84, 52),
        "accent_soft": (246, 226, 218),
        "accent_2": (31, 111, 120),
        "text": (38, 28, 24),
        "muted": (110, 94, 84),
        "badge_text": (255, 255, 255),
    },
    "forest_peach": {
        "bg": (17, 34, 30),
        "card": (27, 49, 44),
        "card_border": (52, 84, 76),
        "accent": (251, 146, 108),
        "accent_soft": (68, 48, 42),
        "accent_2": (52, 211, 153),
        "text": (245, 250, 248),
        "muted": (172, 196, 188),
        "badge_text": (17, 34, 30),
    },
    "swiss_crimson": {
        "bg": (247, 247, 245),
        "card": (255, 255, 255),
        "card_border": (222, 222, 218),
        "accent": (200, 35, 51),
        "accent_soft": (250, 226, 228),
        "accent_2": (24, 24, 27),
        "text": (20, 20, 22),
        "muted": (96, 96, 104),
        "badge_text": (255, 255, 255),
    },
    "rose_slate": {
        "bg": (24, 24, 34),
        "card": (36, 37, 52),
        "card_border": (66, 68, 92),
        "accent": (244, 114, 156),
        "accent_soft": (72, 38, 54),
        "accent_2": (56, 189, 248),
        "text": (248, 248, 252),
        "muted": (182, 184, 204),
        "badge_text": (24, 24, 34),
    },
}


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
        if os.path.exists(path):
            return ImageFont.truetype(path, size=size)
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> list[str]:
    words = text.strip().split()
    if not words:
        return []
    lines, current = [], words[0]
    for word in words[1:]:
        test = f"{current} {word}"
        bbox = draw.textbbox((0, 0), test, font=font)
        if (bbox[2] - bbox[0]) <= max_width:
            current = test
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _split_point(point: str) -> tuple[str, str]:
    clean = point.strip().lstrip("•-* ").strip()
    if ":" in clean:
        head, body = clean.split(":", 1)
        if len(head.strip()) <= 42 and body.strip():
            return head.strip(), body.strip()
    return "", clean


def _render_slide_frame(
    title: str,
    key_points: list[str],
    badge: str,
    theme: dict,
    layout_type: str,
    subtitle: str,
    slide_index: int,
    total_slides: int,
    author_tag: str,
    visible_count: int | None = None,
) -> Image.Image:
    W, H = 1080, 1350  # LinkedIn 4:5 Portrait Carousel Standard
    img = Image.new("RGB", (W, H), theme["bg"])
    draw = ImageDraw.Draw(img)

    # Fonts
    f_badge = _load_font(22, bold=True)
    f_counter = _load_font(24, bold=True)
    f_title = _load_font(50, bold=True)
    f_sub = _load_font(26, bold=False)
    f_card_head = _load_font(30, bold=True)
    f_card_body = _load_font(25, bold=False)
    f_num = _load_font(28, bold=True)
    f_footer = _load_font(22, bold=False)
    f_footer_bold = _load_font(22, bold=True)

    # Top Accent Stripe
    draw.rectangle([0, 0, W, 14], fill=theme["accent"])
    draw.rectangle([int(W * 0.72), 0, W, 14], fill=theme["accent_2"])

    # Subtle Decorative Corner Glow/Accent Line
    draw.line([(72, 1240), (W - 72, 1240)], fill=theme["card_border"], width=2)

    # Header: Badge Pill (Left) + Slide Counter (Right)
    badge_text = (badge or "AI ENGINEERING").upper().replace("ANIMATED", "").strip()
    bb = draw.textbbox((0, 0), badge_text, font=f_badge)
    bw = (bb[2] - bb[0]) + 44
    draw.rounded_rectangle([72, 56, 72 + bw, 108], radius=24, fill=theme["accent"])
    draw.text((94, 68), badge_text, font=f_badge, fill=theme["badge_text"])

    counter_text = f"{slide_index:02d} / {max(total_slides, slide_index):02d}"
    cb = draw.textbbox((0, 0), counter_text, font=f_counter)
    cw = cb[2] - cb[0]
    draw.rounded_rectangle([W - 72 - cw - 36, 56, W - 72, 108], radius=24, fill=theme["card"], outline=theme["card_border"], width=2)
    draw.text((W - 72 - cw - 18, 68), counter_text, font=f_counter, fill=theme["accent"])

    # Title
    y = 142
    title_lines = _wrap_text(draw, title, f_title, W - 144)[:3]
    for line in title_lines:
        draw.text((72, y), line, font=f_title, fill=theme["text"])
        y += 62

    # Subtitle
    if subtitle:
        y += 8
        sub_lines = _wrap_text(draw, subtitle, f_sub, W - 144)[:2]
        for line in sub_lines:
            draw.text((72, y), line, font=f_sub, fill=theme["muted"])
            y += 36

    # Divider under header
    y += 18
    draw.rectangle([72, y, 180, y + 6], fill=theme["accent"])
    y += 34

    points = key_points[:4] if key_points else ["Core engineering insight."]
    if visible_count is not None:
        points = points[:visible_count]

    content_bottom = 1205
    avail_h = content_bottom - y

    # ================= LAYOUT 1: PIPELINE (FLOWCHART) =================
    if layout_type == "pipeline":
        n = max(len(key_points[:4]), 1)
        arrow_h = 34
        box_h = min(195, int((avail_h - arrow_h * (n - 1)) / n))
        curr_y = y

        for idx, pt in enumerate(points, start=1):
            head, body = _split_point(pt)
            # Step Box
            draw.rounded_rectangle(
                [72, curr_y, W - 72, curr_y + box_h],
                radius=22,
                fill=theme["card"],
                outline=theme["accent"] if idx == len(points) else theme["card_border"],
                width=3 if idx == len(points) else 2,
            )
            # Left Number Badge
            cx, cy = 126, curr_y + box_h // 2
            draw.ellipse([cx - 28, cy - 28, cx + 28, cy + 28], fill=theme["accent"])
            nb = draw.textbbox((0, 0), str(idx), font=f_num)
            draw.text((cx - (nb[2] - nb[0]) // 2, cy - (nb[3] - nb[1]) // 2 - 4), str(idx), font=f_num, fill=theme["badge_text"])

            # Text inside Step Box
            tx = 180
            max_tw = W - 72 - tx - 28
            if head:
                draw.text((tx, curr_y + 24), head[:46], font=f_card_head, fill=theme["accent"])
                blines = _wrap_text(draw, body, f_card_body, max_tw)[:3]
                by = curr_y + 68
                for bl in blines:
                    draw.text((tx, by), bl, font=f_card_body, fill=theme["text"])
                    by += 33
            else:
                blines = _wrap_text(draw, body, f_card_body, max_tw)[:4]
                by = curr_y + max(24, (box_h - len(blines) * 34) // 2)
                for bl in blines:
                    draw.text((tx, by), bl, font=f_card_body, fill=theme["text"])
                    by += 34

            # Connecting Arrow to Next Step
            if idx < len(points):
                ay1 = curr_y + box_h + 2
                ay2 = curr_y + box_h + arrow_h - 4
                ax = W // 2
                draw.line([(ax, ay1), (ax, ay2 - 8)], fill=theme["accent_2"], width=5)
                draw.polygon([(ax - 12, ay2 - 12), (ax + 12, ay2 - 12), (ax, ay2)], fill=theme["accent_2"])

            curr_y += box_h + arrow_h

    # ================= LAYOUT 2: COMPARISON (2 COLUMNS) =================
    elif layout_type == "comparison":
        mid_gap = 28
        col_w = (W - 144 - mid_gap) // 2
        left_x = 72
        right_x = 72 + col_w + mid_gap
        col_h = min(760, avail_h)

        # Split points evenly between Before / After
        half = max(1, len(points) // 2)
        left_pts = points[:half]
        right_pts = points[half:] or points[:half]

        # Left Column (Before / Limitation)
        draw.rounded_rectangle([left_x, y, left_x + col_w, y + col_h], radius=24, fill=theme["card"], outline=theme["card_border"], width=2)
        draw.rounded_rectangle([left_x, y, left_x + col_w, y + 72], radius=24, fill=theme["card_border"])
        draw.rectangle([left_x, y + 48, left_x + col_w, y + 72], fill=theme["card_border"])
        draw.text((left_x + 28, y + 20), "BEFORE / MANUAL", font=f_card_head, fill=theme["text"])

        ly = y + 100
        for pt in left_pts:
            head, body = _split_point(pt)
            if head:
                draw.text((left_x + 28, ly), f"• {head}", font=f_card_head, fill=theme["muted"])
                ly += 40
            for bl in _wrap_text(draw, body, f_card_body, col_w - 56)[:4]:
                draw.text((left_x + 28, ly), bl, font=f_card_body, fill=theme["text"])
                ly += 34
            ly += 24

        # Right Column (After / Smart Approach)
        draw.rounded_rectangle([right_x, y, right_x + col_w, y + col_h], radius=24, fill=theme["card"], outline=theme["accent"], width=3)
        draw.rounded_rectangle([right_x, y, right_x + col_w, y + 72], radius=24, fill=theme["accent"])
        draw.rectangle([right_x, y + 48, right_x + col_w, y + 72], fill=theme["accent"])
        draw.text((right_x + 28, y + 20), "WITH THIS APPROACH", font=f_card_head, fill=theme["badge_text"])

        ry = y + 100
        for pt in right_pts:
            head, body = _split_point(pt)
            if head:
                draw.text((right_x + 28, ry), f"✓ {head}", font=f_card_head, fill=theme["accent"])
                ry += 40
            for bl in _wrap_text(draw, body, f_card_body, col_w - 56)[:4]:
                draw.text((right_x + 28, ry), bl, font=f_card_body, fill=theme["text"])
                ry += 34
            ry += 24

    # ================= LAYOUT 3: EXPLAINER CARDS =================
    else:
        n = max(len(points), 1)
        gap = 22
        card_h = min(200, int((avail_h - gap * (n - 1)) / n))
        curr_y = y

        for idx, pt in enumerate(points, start=1):
            head, body = _split_point(pt)
            draw.rounded_rectangle(
                [72, curr_y, W - 72, curr_y + card_h],
                radius=22,
                fill=theme["card"],
                outline=theme["card_border"],
                width=2,
            )
            # Left Accent Bar inside card
            draw.rounded_rectangle([72, curr_y, 86, curr_y + card_h], radius=8, fill=theme["accent"])

            # Pill Number
            draw.rounded_rectangle([108, curr_y + 24, 166, curr_y + 68], radius=12, fill=theme["accent_soft"])
            draw.text((120, curr_y + 30), f"0{idx}", font=f_counter, fill=theme["accent"])

            tx = 188
            max_tw = W - 72 - tx - 28
            if head:
                draw.text((tx, curr_y + 24), head[:44], font=f_card_head, fill=theme["text"])
                blines = _wrap_text(draw, body, f_card_body, max_tw)[:3]
                by = curr_y + 70
                for bl in blines:
                    draw.text((tx, by), bl, font=f_card_body, fill=theme["muted"])
                    by += 33
            else:
                blines = _wrap_text(draw, body, f_card_body, max_tw)[:4]
                by = curr_y + max(24, (card_h - len(blines) * 35) // 2)
                for bl in blines:
                    draw.text((tx, by), bl, font=f_card_body, fill=theme["text"])
                    by += 35

            curr_y += card_h + gap

    # Footer
    draw.text((72, 1266), author_tag, font=f_footer_bold, fill=theme["text"])
    swipe_txt = "SWIPE FOR NEXT  →" if slide_index < total_slides else "SAVE & SHARE  ★"
    sb = draw.textbbox((0, 0), swipe_txt, font=f_footer_bold)
    draw.text((W - 72 - (sb[2] - sb[0]), 1266), swipe_txt, font=f_footer_bold, fill=theme["accent"])

    return img


def generate_linkedin_visual(
    title: str,
    key_points: list[str],
    filename: str = "visual.png",
    badge: str = "AI ENGINEERING",
    style_name: str = "obsidian_amber",
    layout_type: str = "cards",
    is_animated: bool = False,
    subtitle: str = "",
    slide_index: int = 1,
    total_slides: int = 5,
    author_tag: str = "Ahmar Wajahat  •  AI & Agentic Systems",
) -> str:
    """High-res 1080x1350 LinkedIn carousel slide (PNG ya optional GIF) generate karta hai."""
    out_dir = Path("data/visuals")
    out_dir.mkdir(parents=True, exist_ok=True)
    theme = THEMES.get(style_name, THEMES["obsidian_amber"])

    if is_animated and layout_type == "pipeline" and len(key_points) > 1:
        gif_name = Path(filename).with_suffix(".gif").name
        out_path = out_dir / gif_name
        frames = [
            _render_slide_frame(
                title=title,
                key_points=key_points,
                badge=badge,
                theme=theme,
                layout_type=layout_type,
                subtitle=subtitle,
                slide_index=slide_index,
                total_slides=total_slides,
                author_tag=author_tag,
                visible_count=step,
            )
            for step in range(1, min(len(key_points), 4) + 1)
        ]
        # Hold final frame longer
        durations = [900] * (len(frames) - 1) + [2600]
        frames[0].save(out_path, save_all=True, append_images=frames[1:], duration=durations, loop=0)
        return str(out_path)

    out_path = out_dir / Path(filename).with_suffix(".png").name
    img = _render_slide_frame(
        title=title,
        key_points=key_points,
        badge=badge,
        theme=theme,
        layout_type=layout_type,
        subtitle=subtitle,
        slide_index=slide_index,
        total_slides=total_slides,
        author_tag=author_tag,
    )
    img.save(out_path, format="PNG", optimize=True)
    return str(out_path)
