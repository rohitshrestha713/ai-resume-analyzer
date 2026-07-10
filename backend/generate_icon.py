import os
from PIL import Image, ImageDraw, ImageFont

def generate_medox_icons():
    size = 2048
    img = Image.new("RGBA", (size, size), (11, 15, 25, 255))
    draw = ImageDraw.Draw(img)

    # 1. Subtle radial background gradient / glow
    for r in range(size // 2, 0, -8):
        alpha = int(180 * (1 - (r / (size / 2))))
        # teal radial glow around center
        color = (13, 148, 136, int(alpha * 0.15))
        draw.ellipse([size//2 - r, size//2 - r - 100, size//2 + r, size//2 + r - 100], fill=color)

    # 2. Outer border box / rounded rectangle icon badge effect
    margin = 80
    radius = 420
    draw.rounded_rectangle([margin, margin, size - margin, size - margin], radius=radius, outline=(20, 184, 166, 180), width=16)
    draw.rounded_rectangle([margin+16, margin+16, size - margin - 16, size - margin - 16], radius=radius-16, outline=(16, 185, 129, 90), width=8)

    # 3. Futuristic Resume Document icon in center
    doc_w = 760
    doc_h = 1000
    doc_x = (size - doc_w) // 2
    doc_y = (size - doc_h) // 2 - 140

    # Document shadow
    draw.rounded_rectangle([doc_x+25, doc_y+25, doc_x + doc_w + 25, doc_y + doc_h + 25], radius=60, fill=(0, 0, 0, 160))
    # Document background gradient simulation (layers)
    for i in range(doc_h, 0, -4):
        g = int(24 + (i / doc_h) * 15)
        draw.rounded_rectangle([doc_x, doc_y, doc_x + doc_w, doc_y + i], radius=60, fill=(18, g, 40, 255))

    # Document glowing outline
    draw.rounded_rectangle([doc_x, doc_y, doc_x + doc_w, doc_y + doc_h], radius=60, outline=(45, 212, 191, 230), width=18)

    # Document header bar & AI nodes
    draw.rounded_rectangle([doc_x + 80, doc_y + 100, doc_x + doc_w - 80, doc_y + 200], radius=30, fill=(13, 148, 136, 220))
    # Lines representing structured resume sections
    for i, lw in enumerate([500, 420, 520, 350, 460]):
        ly = doc_y + 280 + i * 110
        color = (45, 212, 191, 200) if i % 2 == 0 else (16, 185, 129, 160)
        draw.rounded_rectangle([doc_x + 80, ly, doc_x + 80 + lw, ly + 36], radius=18, fill=color)

    # AI Circuit / Star Accent in top right of doc
    cx = doc_x + doc_w - 140
    cy = doc_y + 150
    draw.ellipse([cx-35, cy-35, cx+35, cy+35], fill=(251, 191, 36, 255))
    draw.ellipse([cx-18, cy-18, cx+18, cy+18], fill=(255, 255, 255, 255))

    # 4. MEDOX badge right at the bottom inside the icon
    badge_w = 1200
    badge_h = 240
    badge_x = (size - badge_w) // 2
    badge_y = size - margin - badge_h - 70

    # Glowing pill for MEDOX
    draw.rounded_rectangle([badge_x, badge_y, badge_x + badge_w, badge_y + badge_h], radius=120, fill=(13, 148, 136, 245), outline=(255, 255, 255, 220), width=12)
    draw.rounded_rectangle([badge_x+10, badge_y+10, badge_x + badge_w - 10, badge_y + badge_h - 10], radius=110, outline=(16, 185, 129, 180), width=6)

    # Try loading a clean font, fallback to default scaled
    try:
        # Check standard linux/docker fonts
        font_paths = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/ubuntu/Ubuntu-B.ttf"
        ]
        font = None
        for fp in font_paths:
            if os.path.exists(fp):
                font = ImageFont.truetype(fp, 135)
                break
        if not font:
            font = ImageFont.load_default()
    except Exception:
        font = ImageFont.load_default()

    text = "M E D O X"
    # Get text bounding box
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = badge_x + (badge_w - tw) // 2
    ty = badge_y + (badge_h - th) // 2 - 15

    # Text shadow & text
    draw.text((tx+5, ty+5), text, font=font, fill=(0, 0, 0, 220))
    draw.text((tx, ty), text, font=font, fill=(255, 255, 255, 255))

    # Save 512x512 and 192x192
    img_512 = img.resize((512, 512), Image.Resampling.LANCZOS)
    img_192 = img.resize((192, 192), Image.Resampling.LANCZOS)

    img_512.save("/app/icon-512.png")
    img_192.save("/app/icon-192.png")
    print("Successfully generated ultra-sharp MEDOX app icons (512x512 & 192x192) inside /app!")

if __name__ == "__main__":
    generate_medox_icons()
