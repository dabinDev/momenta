from pathlib import Path

from PIL import Image, ImageDraw


ASSET_DIR = Path(r"E:\FlutterProject\momenta\momenta-mini\assets\tab")
SIZE = 162
STROKE = 8

DEFAULT_STROKE = "#6F86A5"
DEFAULT_ACCENT = "#9FB4D0"
ACTIVE_PRIMARY = "#1F6FFF"
ACTIVE_SECONDARY = "#42D7FF"
ACTIVE_GLOW = "#DFF5FF"


def create_canvas():
    return Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))


def vertical_gradient(size, top_color, bottom_color):
    width, height = size
    base = Image.new("RGBA", size, (0, 0, 0, 0))
    pixels = base.load()
    top = hex_to_rgba(top_color)
    bottom = hex_to_rgba(bottom_color)
    for y in range(height):
        ratio = y / max(1, height - 1)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * ratio) for i in range(4))
        for x in range(width):
            pixels[x, y] = color
    return base


def hex_to_rgba(value, alpha=255):
    value = value.lstrip("#")
    if len(value) != 6:
        raise ValueError(f"invalid color {value}")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4)) + (alpha,)


def composite_shape(mask, top_color=ACTIVE_SECONDARY, bottom_color=ACTIVE_PRIMARY):
    gradient = vertical_gradient((SIZE, SIZE), top_color, bottom_color)
    output = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    output.paste(gradient, (0, 0), mask)
    return output


def draw_create_default():
    image = create_canvas()
    draw = ImageDraw.Draw(image)
    outline = [26, 34, 136, 128]
    draw.rounded_rectangle(outline, radius=24, outline=DEFAULT_STROKE, width=STROKE)
    draw.line((46, 60, 116, 60), fill=DEFAULT_STROKE, width=STROKE)
    draw.line((46, 82, 106, 82), fill=DEFAULT_STROKE, width=STROKE)
    draw.line((46, 104, 94, 104), fill=DEFAULT_STROKE, width=STROKE)
    draw.ellipse((108, 98, 142, 132), outline=DEFAULT_STROKE, width=STROKE)
    draw.line((125, 90, 125, 140), fill=DEFAULT_STROKE, width=STROKE)
    draw.line((100, 115, 150, 115), fill=DEFAULT_STROKE, width=STROKE)
    return image


def draw_create_active():
    mask = create_canvas()
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((26, 34, 120, 128), radius=24, fill=(255, 255, 255, 255))
    draw.rounded_rectangle((34, 44, 112, 118), radius=18, fill=(0, 0, 0, 0))
    draw.rounded_rectangle((38, 52, 108, 114), radius=14, fill=(255, 255, 255, 255))
    draw.rectangle((52, 66, 94, 74), fill=(255, 255, 255, 0))
    draw.rectangle((52, 86, 90, 94), fill=(255, 255, 255, 0))
    draw.rectangle((52, 106, 82, 114), fill=(255, 255, 255, 0))
    icon = composite_shape(mask)
    overlay = ImageDraw.Draw(icon)
    overlay.ellipse((104, 96, 146, 138), fill=hex_to_rgba(ACTIVE_PRIMARY))
    overlay.line((125, 86, 125, 148), fill=hex_to_rgba(ACTIVE_SECONDARY), width=8)
    overlay.line((94, 117, 156, 117), fill=hex_to_rgba(ACTIVE_SECONDARY), width=8)
    overlay.ellipse((109, 101, 141, 133), outline=hex_to_rgba(ACTIVE_GLOW), width=3)
    return icon


def draw_history_default():
    image = create_canvas()
    draw = ImageDraw.Draw(image)
    draw.arc((30, 28, 132, 130), start=28, end=336, fill=DEFAULT_STROKE, width=STROKE)
    draw.line((82, 32, 98, 20), fill=DEFAULT_STROKE, width=STROKE)
    draw.line((82, 80, 82, 52), fill=DEFAULT_STROKE, width=STROKE)
    draw.line((82, 80, 106, 94), fill=DEFAULT_STROKE, width=STROKE)
    draw.arc((20, 76, 60, 116), start=220, end=350, fill=DEFAULT_ACCENT, width=6)
    return image


def draw_history_active():
    mask = create_canvas()
    draw = ImageDraw.Draw(mask)
    draw.ellipse((28, 28, 134, 134), fill=(255, 255, 255, 255))
    draw.ellipse((42, 42, 120, 120), fill=(0, 0, 0, 0))
    draw.pieslice((14, 76, 62, 124), start=210, end=350, fill=(255, 255, 255, 255))
    icon = composite_shape(mask)
    overlay = ImageDraw.Draw(icon)
    overlay.line((81, 80, 81, 51), fill=hex_to_rgba(ACTIVE_GLOW), width=8)
    overlay.line((81, 80, 104, 94), fill=hex_to_rgba(ACTIVE_GLOW), width=8)
    overlay.ellipse((74, 73, 88, 87), fill=hex_to_rgba(ACTIVE_GLOW))
    return icon


def draw_settings_default():
    image = create_canvas()
    draw = ImageDraw.Draw(image)
    draw.ellipse((50, 28, 112, 90), outline=DEFAULT_STROKE, width=STROKE)
    draw.arc((30, 72, 132, 144), start=200, end=340, fill=DEFAULT_STROKE, width=STROKE)
    draw.arc((22, 92, 140, 156), start=210, end=330, fill=DEFAULT_ACCENT, width=6)
    return image


def draw_settings_active():
    mask = create_canvas()
    draw = ImageDraw.Draw(mask)
    draw.ellipse((50, 28, 112, 90), fill=(255, 255, 255, 255))
    draw.pieslice((26, 72, 136, 150), start=198, end=342, fill=(255, 255, 255, 255))
    draw.pieslice((18, 92, 144, 158), start=210, end=330, fill=(255, 255, 255, 160))
    icon = composite_shape(mask)
    overlay = ImageDraw.Draw(icon)
    overlay.ellipse((60, 38, 102, 80), fill=hex_to_rgba(ACTIVE_GLOW, 230))
    return icon


def save(image, name):
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    image.save(ASSET_DIR / name, "PNG")


def main():
    save(draw_create_default(), "create.png")
    save(draw_create_active(), "create-active.png")
    save(draw_history_default(), "history.png")
    save(draw_history_active(), "history-active.png")
    save(draw_settings_default(), "settings.png")
    save(draw_settings_active(), "settings-active.png")


if __name__ == "__main__":
    main()
