import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# Cohesive Designer Themes (Default: obsidian_amber — exact dark-slate + amber/teal look)
THEMES = {
    "obsidian_amber": {
        "bg": (14, 19, 31),
        "card": (22, 30, 46),
        "card_border": (45, 58, 82),
        "accent": (245, 166, 35),      # Warm Amber
        "accent_2": (20, 184, 166),    # Crisp Teal
        "accent_soft": (24, 52, 58),   # Soft Teal tint for "After" header
        "text": (248, 250, 252),
        "muted": (156, 169, 191),
        "badge_text": (14, 19, 31),
        "danger": (239, 68, 68),
    },
    "royal_gold": {
        "bg": (16, 22, 38),
        "card": (26, 35, 58),
        "card_border": (54, 68, 102),
        "accent": (234, 179, 8),
        "accent_2": (96, 165, 250),
        "accent_soft": (28, 48, 82),
        "text": (248, 250, 252),
        "muted": (168, 182, 208),
        "badge_text": (16, 22, 38),
        "danger": (248, 113, 113),
    },
    "emerald_ivory": {
        "bg": (246, 248, 245),
        "card": (255, 255, 255),
        "card_border": (214, 226, 218),
        "accent": (13, 122, 95),
        "accent_2": (217, 119, 6),
        "accent_soft": (225, 244, 237),
        "text": (20, 32, 28),
        "muted": (82, 100, 94),
        "badge_text": (255, 255, 255),
        "danger": (220, 38, 38),
    },
    "sunset_coral": {
        "bg": (253, 247, 244),
        "card": (255, 255, 255),
        "card_border": (238, 216, 208),
        "accent": (224, 90, 71),
        "accent_2": (30, 64, 175),
        "accent_soft": (253, 232, 228),
        "text": (30, 24, 24),
        "muted": (105, 92, 90),
        "badge_text": (255, 255, 255),
        "danger": (220, 38, 38),
    },
    "terracotta_cream": {
        "bg": (249, 244, 236),
        "card": (255, 253, 250),
        "card_border": (228, 214, 198),
        "accent": (194, 84, 52),
        "accent_2": (31, 111, 120),
        "accent_soft": (246, 226, 218),
        "text": (38, 28, 24),
        "muted": (110, 94, 84),
        "badge_text": (255, 255, 255),
        "danger": (220, 38, 38),
    },
    "forest_peach": {
        "bg": (15, 30, 27),
        "card": (24, 45, 40),
        "card_border": (48, 78, 70),
        "accent": (251, 146, 108),
        "accent_2": (52, 211, 153),
        "accent_soft": (28, 62, 54),
        "text": (245, 250, 248),
        "muted": (166, 190, 182),
        "badge_text": (15, 30, 27),
        "danger": (248, 113, 113),
    },
    "swiss_crimson": {
        "bg": (247, 247, 245),
        "card": (255, 255, 255),
        "card_border": (222, 222, 218),
        "accent": (200, 35, 51),
        "accent_2": (24, 24, 27),
        "accent_soft": (250, 226, 228),
        "text": (20, 20, 22),
        "muted": (96, 96, 104),
        "badge_text": (255, 255, 255),
        "danger": (200, 35, 51),
    },
    "rose_slate": {
        "bg": (20, 21, 32),
        "card": (32, 34, 49),
        "card_border": (60, 64, 90),
        "accent": (244, 114, 156),
        "accent_2": (56, 189, 248),
        "accent_soft": (32, 56, 78),
        "text": (248, 248, 252),
        "muted": (176, 180, 202),
        "badge_text": (20, 21, 32),
        "danger": (248, 113, 113),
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
        if len(head.strip()) <= 40 and body.strip():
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
    W, H = 1600, 1000  # Ultra-crisp 16:10 Designer Card
    img = Image.new("RGB", (W, H), theme["bg"])
    draw = ImageDraw.Draw(img)

    # Fonts
    f_badge = _load_font(22, bold=True)
    f_counter = _load_font(24, bold=True)
    f_title = _load_font(62, bold=True)
    f_sub = _load_font(27, bold=False)
    f_num = _load_font(34, bold=True)
    f_card_head = _load_font(28, bold=True)
    f_card_body = _load_font(22, bold=False)
    f_col_head = _load_font(24, bold=True)
    f_footer = _load_font(22, bold=False)
    f_footer_bold = _load_font(22, bold=True)

    # Top Accent Bar (Amber + Teal split)
    accent_color = theme["accent_2"] if layout_type == "pipeline" else theme["accent"]
    draw.rectangle([0, 0, W, 10], fill=accent_color)
    draw.rectangle([int(W * 0.72), 0, W, 10], fill=theme["accent_2"] if accent_color == theme["accent"] else theme["accent"])

    # Header: Pill Badge (Left) + Slide Counter (Right)
    badge_text = (badge or "AI ENGINEERING").upper().replace("ANIMATED", "").strip()
    bb = draw.textbbox((0, 0), badge_text, font=f_badge)
    bw = (bb[2] - bb[0]) + 44
    draw.rounded_rectangle([76, 56, 76 + bw, 102], radius=22, fill=accent_color)
    draw.text((98, 66), badge_text, font=f_badge, fill=theme["badge_text"])

    counter_text = f"{slide_index:02d} / {max(total_slides, slide_index):02d}"
    cb = draw.textbbox((0, 0), counter_text, font=f_counter)
    draw.text((W - 76 - (cb[2] - cb[0]), 64), counter_text, font=f_counter, fill=theme["muted"])

    # Title (Max 2 lines)
    y = 132
    for line in _wrap_text(draw, title, f_title, W - 152)[:2]:
        draw.text((76, y), line, font=f_title, fill=theme["text"])
        y += 74

    # Subtitle (Max 2 lines)
    if subtitle:
        y += 6
        for line in _wrap_text(draw, subtitle, f_sub, W - 180)[:2]:
            draw.text((76, y), line, font=f_sub, fill=theme["muted"])
            y += 38

    content_top = max(y + 34, 345)
    content_bottom = 865
    avail_h = content_bottom - content_top

    points = key_points[:4] if key_points else ["Core engineering insight."]
    if visible_count is not None:
        points = points[:visible_count]

    # ================= LAYOUT 1: HORIZONTAL PIPELINE (FLOWCHART) =================
    if layout_type == "pipeline":
        n = max(len(points), 1)
        arrow_w = 44
        total_w = W - 152
        box_w = int((total_w - arrow_w * (n - 1)) / n)
        box_h = min(410, avail_h)
        curr_x = 76
        box_y = content_top + (avail_h - box_h) // 2

        for idx, pt in enumerate(points, start=1):
            head, body = _split_point(pt)
            draw.rounded_rectangle(
                [curr_x, box_y, curr_x + box_w, box_y + box_h],
                radius=20,
                fill=theme["card"],
                outline=theme["accent_2"] if idx == n else theme["card_border"],
                width=2,
            )
            # Centered Step Tag [1]
            step_lbl = f"[{idx}]"
            sb = draw.textbbox((0, 0), step_lbl, font=f_num)
            draw.text(
                (curr_x + (box_w - (sb[2] - sb[0])) // 2, box_y + 32),
                step_lbl,
                font=f_num,
                fill=theme["accent_2"],
            )

            # Heading
            ty = box_y + 94
            if head:
                for hl in _wrap_text(draw, head, f_card_head, box_w - 36)[:2]:
                    hb = draw.textbbox((0, 0), hl, font=f_card_head)
                    draw.text((curr_x + (box_w - (hb[2] - hb[0])) // 2, ty), hl, font=f_card_head, fill=theme["text"])
                    ty += 36
                ty += 12

            # Body
            for bl in _wrap_text(draw, body, f_card_body, box_w - 36)[:5]:
                blb = draw.textbbox((0, 0), bl, font=f_card_body)
                draw.text((curr_x + (box_w - (blb[2] - blb[0])) // 2, ty), bl, font=f_card_body, fill=theme["muted"])
                ty += 31

            # Horizontal Arrow to Next Box
            if idx < n:
                ax1 = curr_x + box_w + 8
                ax2 = curr_x + box_w + arrow_w - 8
                ay = box_y + box_h // 2
                draw.line([(ax1, ay), (ax2 - 8, ay)], fill=theme["accent_2"], width=4)
                draw.polygon([(ax2 - 12, ay - 9), (ax2 - 12, ay + 9), (ax2, ay)], fill=theme["accent_2"])

            curr_x += box_w + arrow_w

    # ================= LAYOUT 2: 2-COLUMN COMPARISON (BEFORE VS AFTER) =================
    elif layout_type == "comparison":
        gap = 36
        col_w = (W - 152 - gap) // 2
        col_h = min(460, avail_h)
        left_x = 76
        right_x = 76 + col_w + gap
        col_y = content_top + (avail_h - col_h) // 2

        half = max(1, len(points) // 2)
        left_pts = points[:half]
        right_pts = points[half:] or points[:half]

        # Left Box (Manual / Traditional)
        draw.rounded_rectangle([left_x, col_y, left_x + col_w, col_y + col_h], radius=20, fill=theme["card"], outline=theme["card_border"], width=2)
        draw.text((left_x + 32, col_y + 28), "✕  MANUAL / TRADITIONAL", font=f_col_head, fill=theme["danger"])
        draw.line([(left_x + 32, col_y + 72), (left_x + col_w - 32, col_y + 72)], fill=theme["card_border"], width=2)

        ly = col_y + 96
        for pt in left_pts:
            head, body = _split_point(pt)
            text_line = f"• {head}: {body}" if head else f"• {body}"
            for bl in _wrap_text(draw, text_line, f_card_body, col_w - 64)[:3]:
                draw.text((left_x + 32, ly), bl, font=f_card_body, fill=theme["text"])
                ly += 34
            ly += 18

        # Right Box (Automated / Smart Approach)
        draw.rounded_rectangle([right_x, col_y, right_x + col_w, col_y + col_h], radius=20, fill=theme["accent_soft"], outline=theme["accent_2"], width=2)
        draw.text((right_x + 32, col_y + 28), "✓  WITH THIS APPROACH", font=f_col_head, fill=theme["accent_2"])
        draw.line([(right_x + 32, col_y + 72), (right_x + col_w - 32, col_y + 72)], fill=theme["accent_2"], width=2)

        ry = col_y + 96
        for pt in right_pts:
            head, body = _split_point(pt)
            text_line = f"• {head}: {body}" if head else f"• {body}"
            for bl in _wrap_text(draw, text_line, f_card_body, col_w - 64)[:3]:
                draw.text((right_x + 32, ry), bl, font=f_card_body, fill=theme["text"])
                ry += 34
            ry += 18

    # ================= LAYOUT 3: 3-COLUMN HORIZONTAL CARDS =================
    else:
        cards = points[:3]  # Clean 3-column bento row
        n = max(len(cards), 1)
        gap = 28
        card_w = (W - 152 - gap * (n - 1)) // n
        card_h = min(430, avail_h)
        curr_x = 76
        card_y = content_top + (avail_h - card_h) // 2

        for idx, pt in enumerate(cards, start=1):
            head, body = _split_point(pt)
            draw.rounded_rectangle(
                [curr_x, card_y, curr_x + card_w, card_y + card_h],
                radius=20,
                fill=theme["card"],
                outline=theme["card_border"],
                width=2,
            )
            # Top Number Tag [01]
            draw.text((curr_x + 30, card_y + 30), f"[0{idx}]", font=f_num, fill=theme["accent"])

            ty = card_y + 96
            if head:
                for hl in _wrap_text(draw, head, f_card_head, card_w - 60)[:2]:
                    draw.text((curr_x + 30, ty), hl, font=f_card_head, fill=theme["text"])
                    ty += 38
                ty += 12

            for bl in _wrap_text(draw, body, f_card_body, card_w - 60)[:6]:
                draw.text((curr_x + 30, ty), bl, font=f_card_body, fill=theme["muted"])
                ty += 32

            curr_x += card_w + gap

    # Footer Divider + Author + Swipe CTA
    draw.line([(76, 905), (W - 76, 905)], fill=theme["card_border"], width=2)
    draw.text((76, 928), author_tag, font=f_footer, fill=theme["muted"])

    swipe_txt = "SWIPE FOR MORE  →" if slide_index < total_slides else "SAVE & SHARE  ★"
    sb = draw.textbbox((0, 0), swipe_txt, font=f_footer_bold)
    draw.text((W - 76 - (sb[2] - sb[0]), 928), swipe_txt, font=f_footer_bold, fill=theme["accent"])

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
    """High-res 1600x1000 LinkedIn carousel slide generate karta hai."""
    out_dir = Path("data/visuals")
    out_dir.mkdir(parents=True, exist_ok=True)
    theme = THEMES.get(style_name, THEMES["obsidian_amber"])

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
