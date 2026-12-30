import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUTPUT_DIR = Path("data/generated_visuals")


def _load_font(size: int, bold: bool = False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def generate_linkedin_visual(
    title: str,
    key_points: list[str],
    author: str = "Ahmar Wajahat | AI & ML Developer",
    filename: str = "post_visual.png",
) -> str:
    """
    1200x628 technical infographic card with a detailed neural network diagram
    on the left and structured key insights on the right.
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / filename

    W, H = 1200, 628
    img = Image.new("RGB", (W, H), color=(15, 23, 42))  # Deep Slate Navy
    draw = ImageDraw.Draw(img)

    # Top accent glowing strip
    draw.rectangle([(0, 0), (W, 10)], fill=(56, 189, 248))

    # Fonts
    font_badge = _load_font(18, bold=True)
    font_title = _load_font(34, bold=True)
    font_body = _load_font(21, bold=False)
    font_label = _load_font(16, bold=True)
    font_sub_label = _load_font(13, bold=False)
    font_footer = _load_font(18, bold=True)

    # Left Column: Realistic Neural Network / Architecture Diagram (X: 50 to 520)
    # Background glass container for diagram
    draw.rounded_rectangle([(45, 45), (535, H - 45)], radius=16, fill=(30, 41, 59), outline=(51, 65, 85), width=2)
    draw.text((65, 60), "ARCHITECTURE DIAGRAM", font=font_badge, fill=(56, 189, 248))

    # Diagram Step 1: Input Image & Patches (Bottom)
    img_y = H - 150
    draw.rounded_rectangle([(70, img_y), (190, img_y + 80)], radius=6, fill=(15, 23, 42), outline=(56, 189, 248), width=1)
    # Draw patch grid
    for i in range(3):
        for j in range(3):
            px, py = 75 + i * 38, img_y + 5 + j * 24
            draw.rectangle([(px, py), (px + 34, py + 20)], fill=(38, 79, 114), outline=(56, 189, 248), width=1)
    draw.text((70, img_y + 85), "Input Image (Patchified)", font=font_sub_label, fill=(148, 163, 184))

    # Arrow from patches to linear projection
    draw.line([(220, img_y + 40), (245, img_y + 40)], fill=(56, 189, 248), width=2)
    draw.polygon([(245, img_y + 36), (253, img_y + 40), (245, img_y + 44)], fill=(56, 189, 248))

    # Step 2: Linear Projection & Embeddings
    emb_x, emb_y = 260, img_y
    draw.rounded_rectangle([(emb_x, emb_y), (510, emb_y + 60)], radius=8, fill=(15, 23, 42), outline=(14, 165, 233), width=2)
    draw.text((emb_x + 15, emb_y + 10), "Linear Projection", font=font_label, fill=(248, 250, 252))
    draw.text((emb_x + 15, emb_y + 32), "+ Positional Embeddings [CLS, 1..N]", font=font_sub_label, fill=(125, 211, 252))

    # Arrow upwards to Transformer Encoder
    draw.line([(385, img_y), (385, img_y - 25)], fill=(56, 189, 248), width=2)
    draw.polygon([(381, img_y - 25), (385, img_y - 33), (389, img_y - 25)], fill=(56, 189, 248))

    # Step 3: Transformer Encoder Stack (Middle)
    enc_y = H - 345
    draw.rounded_rectangle([(70, enc_y), (510, enc_y + 150)], radius=12, fill=(15, 23, 42), outline=(139, 92, 246), width=2)
    draw.text((85, enc_y + 12), "TRANSFORMER ENCODER BLOCK (x L)", font=font_label, fill=(167, 139, 250))

    # Sub-blocks inside encoder
    draw.rounded_rectangle([(85, enc_y + 38), (495, enc_y + 70)], radius=6, fill=(30, 41, 59), outline=(56, 189, 248), width=1)
    draw.text((100, enc_y + 45), "Multi-Head Self-Attention (MHSA)", font=font_label, fill=(248, 250, 252))

    draw.rounded_rectangle([(85, enc_y + 76), (495, enc_y + 108)], radius=6, fill=(30, 41, 59), outline=(139, 92, 246), width=1)
    draw.text((100, enc_y + 83), "Layer Normalization & Residuals", font=font_label, fill=(248, 250, 252))

    draw.rounded_rectangle([(85, enc_y + 114), (495, enc_y + 142)], radius=6, fill=(30, 41, 59), outline=(236, 72, 153), width=1)
    draw.text((100, enc_y + 120), "MLP / Feed-Forward Network", font=font_label, fill=(248, 250, 252))

    # Arrow upwards to MLP Head
    draw.line([(290, enc_y), (290, enc_y - 25)], fill=(139, 92, 246), width=2)
    draw.polygon([(286, enc_y - 25), (290, enc_y - 33), (294, enc_y - 25)], fill=(139, 92, 246))

    # Step 4: MLP Head & Output (Top)
    head_y = 100
    draw.rounded_rectangle([(140, head_y), (440, head_y + 55)], radius=8, fill=(30, 41, 59), outline=(236, 72, 153), width=2)
    draw.text((160, head_y + 10), "MLP Classification Head", font=font_label, fill=(248, 250, 252))
    draw.text((160, head_y + 32), "[CLS] Token Prediction → Class Labels", font=font_sub_label, fill=(244, 114, 182))

    # ----------------------------------------------------
    # Right Column: Key Takeaways & Topic Details (X: 560 to 1150)
    badge_text = "WEEKLY ML / AI INSIGHT"
    draw.rounded_rectangle([(560, 50), (810, 82)], radius=6, fill=(30, 41, 59), outline=(56, 189, 248), width=1)
    draw.text((575, 56), badge_text, font=font_badge, fill=(56, 189, 248))

    # Title
    title_y = 105
    for line in textwrap.wrap(title, width=32)[:2]:
        draw.text((560, title_y), line, font=font_title, fill=(255, 255, 255))
        title_y += 45

    draw.line([(560, title_y + 10), (1150, title_y + 10)], fill=(51, 65, 85), width=2)
    bullet_y = title_y + 28

    # Bullet points
    for pt in key_points[:4]:
        draw.ellipse([(565, bullet_y + 10), (575, bullet_y + 20)], fill=(56, 189, 248))
        wrapped = textwrap.wrap(pt, width=48)
        for line in wrapped[:2]:
            draw.text((590, bullet_y), line, font=font_body, fill=(226, 232, 240))
            bullet_y += 28
        bullet_y += 12

    # Highlight Callout Box
    draw.rounded_rectangle([(560, bullet_y), (1150, bullet_y + 58)], radius=8, fill=(23, 37, 84), outline=(29, 78, 216), width=1)
    draw.text((575, bullet_y + 10), "Key Takeaway:", font=font_label, fill=(147, 197, 253))
    draw.text((575, bullet_y + 32), "Computer vision modeled as a pure sequence processing problem.", font=font_sub_label, fill=(191, 219, 254))

    # Footer
    draw.line([(45, H - 40), (W - 45, H - 40)], fill=(51, 65, 85), width=1)
    draw.text((65, H - 32), author, font=font_footer, fill=(56, 189, 248))
    draw.text((W - 300, H - 32), "Agentic Career & Branding System", font=font_footer, fill=(148, 163, 184))

    img.save(out_path)
    return str(out_path)
