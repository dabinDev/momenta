from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "market-assets" / "sailong-shichuang"
RAW = BASE / "device-raw"
OUT = BASE / "yingyongbao"
ICON = ROOT / "assets" / "app_icon" / "app_icon.png"

FONT_REGULAR = Path(r"C:\Windows\Fonts\NotoSansSC-VF.ttf")
FONT_BOLD = Path(r"C:\Windows\Fonts\simhei.ttf")

APP_NAME = "赛隆视创"
TAGLINE = "一句话生成 AI 视频"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_BOLD if bold else FONT_REGULAR), size=size)


def gradient(size: tuple[int, int], top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    w, h = size
    img = Image.new("RGB", size)
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        c = tuple(round(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        for x in range(w):
            px[x, y] = c
    return img


def crop_device(path: Path) -> Image.Image:
    img = Image.open(path).convert("RGB")
    # Remove Android navigation bar; keep actual app status bar inside phone screenshot.
    return img.crop((0, 0, img.width, 2396))


def round_mask(size: tuple[int, int], radius: int) -> Image.Image:
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=radius, fill=255)
    return mask


def paste_phone(canvas: Image.Image, screenshot: Image.Image, box: tuple[int, int, int, int]) -> None:
    x1, y1, x2, y2 = box
    target_w = x2 - x1
    target_h = y2 - y1
    src_ratio = screenshot.width / screenshot.height
    target_ratio = target_w / target_h
    if src_ratio > target_ratio:
        new_h = target_h
        new_w = round(new_h * src_ratio)
    else:
        new_w = target_w
        new_h = round(new_w / src_ratio)
    img = screenshot.resize((new_w, new_h), Image.Resampling.LANCZOS)
    left = max(0, (new_w - target_w) // 2)
    top = max(0, (new_h - target_h) // 2)
    img = img.crop((left, top, left + target_w, top + target_h)).convert("RGBA")

    frame = Image.new("RGBA", (target_w + 18, target_h + 18), (0, 0, 0, 0))
    draw = ImageDraw.Draw(frame)
    draw.rounded_rectangle((0, 0, frame.width - 1, frame.height - 1), radius=32, fill=(18, 31, 50))
    mask = round_mask((target_w, target_h), 26)
    frame.paste(img, (9, 9), mask)
    canvas.alpha_composite(frame, (x1 - 9, y1 - 9))


def text_fit(draw: ImageDraw.ImageDraw, text: str, xy: tuple[int, int], max_width: int, start: int, fill) -> int:
    size = start
    while size > 16:
        f = font(size, True)
        if draw.textbbox((0, 0), text, font=f)[2] <= max_width:
            break
        size -= 2
    draw.text(xy, text, font=font(size, True), fill=fill)
    return size


def make_screenshot(index: int, raw_name: str, title: str, subtitle: str, out_name: str) -> None:
    canvas = gradient((480, 800), (244, 253, 255), (221, 244, 251)).convert("RGBA")
    draw = ImageDraw.Draw(canvas, "RGBA")
    draw.ellipse((-150, -160, 300, 280), fill=(31, 190, 225, 35))
    draw.ellipse((330, 95, 650, 410), fill=(45, 112, 224, 25))
    draw.ellipse((-120, 650, 250, 980), fill=(17, 180, 170, 22))

    icon = Image.open(ICON).convert("RGBA").resize((58, 58), Image.Resampling.LANCZOS)
    canvas.alpha_composite(icon, (28, 26))
    draw.text((98, 28), APP_NAME, font=font(26, True), fill=(14, 31, 54))
    draw.text((98, 61), TAGLINE, font=font(15), fill=(69, 94, 115))

    draw.text((28, 112), f"0{index}", font=font(20, True), fill=(21, 144, 195))
    text_fit(draw, title, (28, 146), 420, 34, (14, 31, 54))
    draw.text((28, 193), subtitle, font=font(17), fill=(75, 99, 120))

    screenshot = crop_device(RAW / raw_name)
    paste_phone(canvas, screenshot, (88, 260, 392, 738))

    canvas.convert("RGB").save(OUT / out_name, optimize=True)


def make_icons() -> None:
    icon = Image.open(ICON).convert("RGBA")
    # 应用宝大图标：512x512，PNG，控制在 200KB 以内；使用白底直角画布。
    bg = Image.new("RGB", (512, 512), (255, 255, 255))
    resized = icon.resize((512, 512), Image.Resampling.LANCZOS)
    bg.paste(resized.convert("RGB"), (0, 0))
    bg.save(OUT / "icon-512.png", optimize=True)

    small = bg.resize((16, 16), Image.Resampling.LANCZOS)
    small.save(OUT / "icon-16.png", optimize=True)


def make_readme() -> None:
    rows = []
    for p in sorted(OUT.glob("*.png")):
        with Image.open(p) as im:
            rows.append(f"- `{p.name}`：{im.size[0]}x{im.size[1]}，{p.stat().st_size / 1024:.1f}KB")
    (OUT / "README.md").write_text(
        "# 应用宝上传素材\n\n"
        "按应用宝常见素材规格导出：图标 512x512 / 16x16，截图 480x800，PNG，截图单张小于 1MB。\n\n"
        + "\n".join(rows)
        + "\n",
        encoding="utf-8",
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    make_icons()
    jobs = [
        (1, "screen-04-ai-top.png", "一句话开始 AI 创作", "文字、语音与提示词一站完成", "screenshot-01-ai-create.png"),
        (2, "screen-06-ai-lower.png", "图片与时长灵活组合", "上传参考图，快速发起生成", "screenshot-02-materials.png"),
        (3, "screen-02-history.png", "历史任务自动保存", "生成任务集中查看管理", "screenshot-03-history.png"),
        (4, "screen-03-profile.png", "账号资产集中管理", "积分、邀请、下载统一收纳", "screenshot-04-profile.png"),
        (5, "screen-00-profile.png", "新版名称与图标已更新", "真机截图展示赛隆视创", "screenshot-05-version.png"),
    ]
    for args in jobs:
        make_screenshot(*args)
    make_readme()


if __name__ == "__main__":
    main()
