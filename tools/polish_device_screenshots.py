from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "market-assets" / "sailong-shichuang" / "device-raw"
OUT = ROOT / "market-assets" / "sailong-shichuang" / "device-polished"
ICON = ROOT / "assets" / "app_icon" / "app_icon.png"

FONT_REGULAR = Path(r"C:\Windows\Fonts\NotoSansSC-VF.ttf")
FONT_BOLD = Path(r"C:\Windows\Fonts\simhei.ttf")

APP_NAME = "赛隆视创"
TAGLINE = "一句话生成 AI 视频"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_BOLD if bold else FONT_REGULAR), size=size)


def gradient(size: tuple[int, int], top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    w, h = size
    im = Image.new("RGB", size)
    px = im.load()
    for y in range(h):
        t = y / max(1, h - 1)
        c = tuple(round(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        for x in range(w):
            px[x, y] = c
    return im


def round_rect_mask(size: tuple[int, int], radius: int) -> Image.Image:
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=radius, fill=255)
    return mask


def add_shadow(base: Image.Image, layer: Image.Image, xy: tuple[int, int], blur: int = 32, alpha: int = 70) -> None:
    shadow = Image.new("RGBA", layer.size, (0, 30, 64, alpha))
    shadow.putalpha(layer.getchannel("A"))
    shadow = shadow.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(shadow, (xy[0], xy[1] + 14))
    base.alpha_composite(layer, xy)


def crop_device_screen(path: Path) -> Image.Image:
    img = Image.open(path).convert("RGB")
    # Remove bottom Android navigation strip. Keep status bar because it proves true-device capture.
    return img.crop((0, 0, img.width, 2396))


def export_clean_raw(source: str, out_name: str) -> None:
    raw_out = OUT / "clean-raw"
    raw_out.mkdir(parents=True, exist_ok=True)
    img = crop_device_screen(SRC / source)
    # Scale to a widely accepted portrait screenshot size while preserving the real UI.
    img = img.resize((1080, 2121), Image.Resampling.LANCZOS)
    img.save(raw_out / out_name, quality=96)


def make_phone_layer(screen: Image.Image, width: int = 790) -> Image.Image:
    ratio = width / screen.width
    height = round(screen.height * ratio)
    screen = screen.resize((width, height), Image.Resampling.LANCZOS).convert("RGBA")
    layer = Image.new("RGBA", (width + 40, height + 40), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.rounded_rectangle((0, 0, layer.width - 1, layer.height - 1), radius=88, fill=(18, 31, 50, 255))
    mask = round_rect_mask((width, height), 76)
    layer.paste(screen, (20, 20), mask)
    return layer


def draw_wrapped(draw: ImageDraw.ImageDraw, text: str, xy: tuple[int, int], fnt: ImageFont.FreeTypeFont, fill, max_width: int, gap: int) -> int:
    x, y = xy
    line = ""
    lines: list[str] = []
    for ch in text:
        test = line + ch
        if draw.textbbox((0, 0), test, font=fnt)[2] > max_width and line:
            lines.append(line)
            line = ch
        else:
            line = test
    if line:
        lines.append(line)
    for item in lines:
        draw.text((x, y), item, font=fnt, fill=fill)
        y += draw.textbbox((0, 0), item, font=fnt)[3] + gap
    return y


def make_polished(index: int, source: str, headline: str, subline: str, out_name: str) -> None:
    canvas = gradient((1242, 2688), (245, 253, 255), (221, 244, 251)).convert("RGBA")
    draw = ImageDraw.Draw(canvas, "RGBA")
    draw.ellipse((-340, -300, 620, 640), fill=(26, 187, 223, 30))
    draw.ellipse((930, 420, 1570, 1040), fill=(38, 110, 224, 22))
    draw.ellipse((-180, 2100, 680, 2900), fill=(18, 177, 168, 18))

    icon = Image.open(ICON).convert("RGBA").resize((172, 172), Image.Resampling.LANCZOS)
    icon_mask = round_rect_mask(icon.size, 42)
    icon_round = Image.new("RGBA", icon.size, (0, 0, 0, 0))
    icon_round.paste(icon, mask=icon_mask)
    canvas.alpha_composite(icon_round, (86, 78))

    draw.text((300, 94), APP_NAME, font=font(56, True), fill=(15, 34, 58))
    draw.text((302, 166), TAGLINE, font=font(32), fill=(67, 94, 116))

    draw.text((86, 334), f"0{index}", font=font(46, True), fill=(19, 147, 199, 190))
    y = draw_wrapped(draw, headline, (86, 398), font(76, True), (14, 31, 54), 1030, 16)
    draw_wrapped(draw, subline, (86, y + 22), font(34), (67, 91, 114), 1010, 10)

    screen = crop_device_screen(SRC / source)
    phone = make_phone_layer(screen, width=768)
    add_shadow(canvas, phone, (236, 830), blur=34, alpha=74)

    footer = "真实手机截图，界面已更新为赛隆视创"
    draw.rounded_rectangle((88, 2512, 1154, 2598), radius=43, fill=(12, 143, 204, 255))
    fw = draw.textbbox((0, 0), footer, font=font(32, True))[2]
    draw.text(((1242 - fw) // 2, 2534), footer, font=font(32, True), fill=(255, 255, 255))
    canvas.convert("RGB").save(OUT / out_name, quality=96)


def make_square_icon_export() -> None:
    icon = Image.open(ICON).convert("RGBA").resize((1024, 1024), Image.Resampling.LANCZOS)
    icon.save(OUT / "store-icon-1024.png")
    icon.resize((512, 512), Image.Resampling.LANCZOS).save(OUT / "store-icon-512.png")


def make_feature() -> None:
    canvas = gradient((1024, 500), (7, 38, 78), (19, 168, 214)).convert("RGBA")
    draw = ImageDraw.Draw(canvas, "RGBA")
    draw.ellipse((720, -260, 1300, 330), fill=(105, 235, 255, 30))
    draw.ellipse((-300, 260, 320, 820), fill=(255, 255, 255, 26))
    icon = Image.open(ICON).convert("RGBA").resize((210, 210), Image.Resampling.LANCZOS)
    canvas.alpha_composite(icon, (82, 142))
    draw.text((348, 112), APP_NAME, font=font(70, True), fill=(255, 255, 255))
    draw.text((350, 208), TAGLINE, font=font(42, True), fill=(223, 253, 255))
    draw.text((352, 286), "文字、语音、图片、模板，轻松完成创作", font=font(26), fill=(220, 246, 255))
    canvas.convert("RGB").save(OUT / "feature-graphic-1024x500.png", quality=96)


def write_readme() -> None:
    names = "\n".join(f"- `{p.name}`" for p in sorted(OUT.glob("store-screenshot-*.png")))
    (OUT / "README.md").write_text(
        f"""# {APP_NAME} 真机截图应用市场素材

本目录素材基于已安装到真机的 `1.3.6 (10)` release 包截图生成。

## 图标

- `store-icon-1024.png`
- `store-icon-512.png`

## 横版宣传图

- `feature-graphic-1024x500.png`

## 应用截图

{names}

## 原始真机截图

原始截图位于 `../device-raw/`。这些截图来自设备 `25098PN5AC`，分辨率 `1220x2656`。
""",
        encoding="utf-8",
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    make_square_icon_export()
    make_feature()
    jobs = [
        (1, "screen-04-ai-top.png", "一句话开始 AI 创作", "输入内容，语音转文字、AI 校验和提示词生成一步完成。", "store-screenshot-01-ai-create.png"),
        (2, "screen-06-ai-lower.png", "图片与时长灵活组合", "上传参考图片，选择视频时长，快速发起生成任务。", "store-screenshot-02-materials.png"),
        (3, "screen-02-history.png", "历史任务自动保存", "生成后的视频任务会进入历史记录，方便查看和管理。", "store-screenshot-03-history.png"),
        (4, "screen-03-profile.png", "账号资产集中管理", "积分、邀请、下载管理和版本更新统一收纳。", "store-screenshot-04-profile.png"),
        (5, "screen-00-profile.png", "清晰展示版本与下载", "真机安装 1.3.6 版本，应用名称和图标已更新。", "store-screenshot-05-version.png"),
    ]
    for args in jobs:
        make_polished(*args)
    for _, source, _, _, out_name in jobs:
        export_clean_raw(source, out_name.replace("store-screenshot-", "clean-raw-"))
    write_readme()


if __name__ == "__main__":
    main()
