from __future__ import annotations

import math
from pathlib import Path
from textwrap import wrap

from PIL import Image, ImageDraw, ImageFilter, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "market-assets" / "sailong-shichuang"
REFERENCE_LOGO = Path(r"E:\windows\Desktop\微信图片_20260515215212_968_293.png")

FONT_REGULAR = Path(r"C:\Windows\Fonts\NotoSansSC-VF.ttf")
FONT_BOLD = Path(r"C:\Windows\Fonts\simhei.ttf")

APP_NAME = "赛隆视创"
TAGLINE = "一句话生成 AI 视频"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    target = FONT_BOLD if bold else FONT_REGULAR
    return ImageFont.truetype(str(target), size=size)


def rounded_mask(size: tuple[int, int], radius: int) -> Image.Image:
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=radius, fill=255)
    return mask


def vertical_gradient(size: tuple[int, int], top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    width, height = size
    img = Image.new("RGB", size, top)
    px = img.load()
    for y in range(height):
        t = y / max(1, height - 1)
        color = tuple(round(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        for x in range(width):
            px[x, y] = color
    return img


def add_noise(img: Image.Image, opacity: int = 12) -> Image.Image:
    width, height = img.size
    noise = Image.effect_noise((width, height), 28).convert("L")
    alpha = noise.point(lambda p: opacity if p > 140 else 0)
    overlay = Image.new("RGB", img.size, (255, 255, 255))
    return Image.composite(overlay, img, alpha)


def paste_shadow(base: Image.Image, layer: Image.Image, xy: tuple[int, int], blur: int = 24, alpha: int = 80) -> None:
    shadow = Image.new("RGBA", layer.size, (0, 23, 62, alpha))
    mask = layer.getchannel("A") if layer.mode == "RGBA" else Image.new("L", layer.size, 255)
    shadow.putalpha(mask)
    shadow = shadow.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(shadow, (xy[0], xy[1] + 10))
    base.alpha_composite(layer, xy)


def crop_reference_logo() -> Image.Image:
    source = Image.open(REFERENCE_LOGO).convert("RGBA")
    # Drop pure white margins, preserving the glossy AI mark.
    bg = Image.new("RGBA", source.size, (255, 255, 255, 255))
    diff = Image.alpha_composite(bg, source).convert("RGB")
    mask = Image.new("L", source.size, 0)
    src = diff.load()
    m = mask.load()
    for y in range(source.height):
        for x in range(source.width):
            r, g, b = src[x, y]
            if min(abs(r - 255), abs(g - 255), abs(b - 255)) > 8 and (r < 246 or g < 246 or b < 246):
                m[x, y] = 255
    bbox = mask.getbbox()
    if not bbox:
        return source
    pad = 24
    left = max(0, bbox[0] - pad)
    top = max(0, bbox[1] - pad)
    right = min(source.width, bbox[2] + pad)
    bottom = min(source.height, bbox[3] + pad)
    return source.crop((left, top, right, bottom))


def make_app_icon() -> None:
    logo = crop_reference_logo()
    icon_size = 1024
    bg = vertical_gradient((icon_size, icon_size), (250, 254, 255), (214, 244, 252)).convert("RGBA")
    bg = add_noise(bg.convert("RGB"), 5).convert("RGBA")
    draw = ImageDraw.Draw(bg, "RGBA")

    # Soft light arcs for a polished market icon without competing with the mark.
    for idx, radius in enumerate((980, 760, 560)):
        draw.ellipse(
            (icon_size - radius + idx * 38, -radius // 3, icon_size + radius // 4, radius),
            outline=(18, 170, 218, 42 - idx * 8),
            width=12,
        )
    draw.ellipse((-260, 650, 420, 1280), fill=(14, 154, 207, 18))
    draw.rounded_rectangle((52, 52, icon_size - 52, icon_size - 52), radius=188, outline=(23, 158, 211, 120), width=8)

    logo_w = 820
    logo_h = round(logo.height * logo_w / logo.width)
    logo = logo.resize((logo_w, logo_h), Image.Resampling.LANCZOS)

    # Add a subtle white backing to make the mark read well on blue.
    logo_card = Image.new("RGBA", (logo_w + 64, logo_h + 64), (255, 255, 255, 0))
    card_draw = ImageDraw.Draw(logo_card, "RGBA")
    card_draw.rounded_rectangle((0, 0, logo_card.width - 1, logo_card.height - 1), radius=72, fill=(255, 255, 255, 246))
    logo_card.alpha_composite(logo, (32, 32))
    pos = ((icon_size - logo_card.width) // 2, (icon_size - logo_card.height) // 2)
    paste_shadow(bg, logo_card, pos, blur=22, alpha=54)

    mask = rounded_mask((icon_size, icon_size), 220)
    rounded = Image.new("RGBA", (icon_size, icon_size), (0, 0, 0, 0))
    rounded.paste(bg, mask=mask)

    rounded.save(OUT / "icon-1024.png")
    rounded.resize((512, 512), Image.Resampling.LANCZOS).save(OUT / "icon-512.png")
    rounded.resize((216, 216), Image.Resampling.LANCZOS).save(OUT / "icon-216.png")


def draw_multiline(
    draw: ImageDraw.ImageDraw,
    text: str,
    xy: tuple[int, int],
    fnt: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int] | tuple[int, int, int],
    max_width: int,
    line_gap: int = 12,
) -> int:
    x, y = xy
    lines: list[str] = []
    current = ""
    for char in text:
        candidate = current + char
        width = draw.textbbox((0, 0), candidate, font=fnt)[2]
        if width > max_width and current:
            lines.append(current)
            current = char
        else:
            current = candidate
    if current:
        lines.append(current)
    for line in lines:
        draw.text((x, y), line, font=fnt, fill=fill)
        y += draw.textbbox((0, 0), line, font=fnt)[3] + line_gap
    return y


def pill(text: str, fill: tuple[int, int, int, int], color: tuple[int, int, int, int], icon: str | None = None) -> Image.Image:
    f = font(32, bold=True)
    label = f"{icon} {text}" if icon else text
    tmp = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    bbox = d.textbbox((0, 0), label, font=f)
    w = bbox[2] + 60
    h = 64
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=32, fill=fill)
    d.text((30, 11), label, font=f, fill=color)
    return img


def phone_frame() -> Image.Image:
    w, h = 832, 1760
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rounded_rectangle((0, 0, w - 1, h - 1), radius=88, fill=(18, 31, 50, 255))
    draw.rounded_rectangle((18, 18, w - 19, h - 19), radius=76, fill=(245, 250, 255, 255))
    draw.rounded_rectangle((310, 38, 522, 76), radius=19, fill=(18, 31, 50, 255))
    return img


def draw_status_bar(draw: ImageDraw.ImageDraw, x: int, y: int, width: int) -> None:
    small = font(26, bold=True)
    draw.text((x + 42, y + 32), "9:41", font=small, fill=(24, 38, 64))
    draw.rounded_rectangle((x + width - 166, y + 36, x + width - 80, y + 62), radius=10, outline=(24, 38, 64, 180), width=3)
    draw.rounded_rectangle((x + width - 159, y + 42, x + width - 104, y + 56), radius=6, fill=(24, 38, 64, 190))
    draw.rectangle((x + width - 76, y + 44, x + width - 70, y + 54), fill=(24, 38, 64, 180))


def app_shell(title: str, subtitle: str, accent: tuple[int, int, int]) -> Image.Image:
    shell = phone_frame()
    draw = ImageDraw.Draw(shell, "RGBA")
    x0, y0 = 18, 18
    content_w = shell.width - 36
    draw_status_bar(draw, x0, y0, content_w)
    draw.rounded_rectangle((42, 116, shell.width - 42, 290), radius=42, fill=(*accent, 235))
    draw.text((82, 148), title, font=font(50, bold=True), fill=(255, 255, 255))
    draw.text((82, 214), subtitle, font=font(28), fill=(230, 252, 255))
    return shell


def draw_bottom_nav(draw: ImageDraw.ImageDraw, w: int, h: int, active: int) -> None:
    y = h - 174
    draw.rounded_rectangle((58, y, w - 58, y + 110), radius=36, fill=(255, 255, 255, 245), outline=(210, 226, 236), width=2)
    items = [("AI", "●"), ("历史", "◴"), ("我的", "◎")]
    for i, (label, icon) in enumerate(items):
        cx = 170 + i * 246
        color = (13, 143, 196) if i == active else (94, 112, 132)
        draw.text((cx - 18, y + 18), icon, font=font(30, bold=True), fill=color)
        draw.text((cx - 26, y + 58), label, font=font(26, bold=True), fill=color)


def card(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], fill=(255, 255, 255, 240), outline=(216, 229, 238), radius=30) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=2)


def draw_phone_content(kind: str) -> Image.Image:
    accent = {
        "create": (18, 169, 217),
        "modes": (37, 112, 224),
        "templates": (19, 154, 197),
        "history": (47, 126, 216),
        "profile": (15, 163, 181),
    }[kind]
    shell = app_shell(
        {
            "create": "AI 创作",
            "modes": "便捷创作",
            "templates": "模板与素材",
            "history": "历史记录",
            "profile": "个人中心",
        }[kind],
        {
            "create": "输入一句话，快速生成视频",
            "modes": "文字、语音、图片都能开工",
            "templates": "选择模板，复用常见场景",
            "history": "任务进度、预览和下载",
            "profile": "账号、积分和下载管理",
        }[kind],
        accent,
    )
    draw = ImageDraw.Draw(shell, "RGBA")
    w, h = shell.size

    if kind == "create":
        card(draw, (58, 330, w - 58, 680))
        draw.text((92, 366), "一句话描述你的想法", font=font(34, bold=True), fill=(18, 31, 50))
        draw.rounded_rectangle((92, 430, w - 92, 612), radius=28, fill=(239, 248, 252), outline=(207, 226, 238), width=2)
        draw.text((122, 462), "帮我生成一条新品介绍短视频，", font=font(30), fill=(73, 91, 112))
        draw.text((122, 506), "画面清爽，节奏轻快。", font=font(30), fill=(73, 91, 112))
        draw.rounded_rectangle((92, 640, 332, 706), radius=33, fill=(16, 153, 209))
        draw.text((138, 655), "AI 校准", font=font(28, bold=True), fill=(255, 255, 255))
        draw.rounded_rectangle((360, 640, w - 92, 706), radius=33, fill=(232, 247, 255))
        draw.text((414, 655), "生成提示词", font=font(28, bold=True), fill=(18, 129, 184))

        card(draw, (58, 740, w - 58, 1186))
        draw.text((92, 776), "素材与生成", font=font(34, bold=True), fill=(18, 31, 50))
        for i, label in enumerate(["上传图片", "选择时长", "参考链接"]):
            y = 848 + i * 96
            draw.rounded_rectangle((92, y, w - 92, y + 70), radius=22, fill=(242, 248, 252))
            draw.text((122, y + 16), label, font=font(28, bold=True), fill=(36, 57, 81))
            draw.text((w - 158, y + 15), "设置", font=font(26), fill=(28, 139, 190))
        draw.rounded_rectangle((92, 1100, w - 92, 1172), radius=36, fill=(13, 139, 207))
        draw.text((294, 1116), "生成视频", font=font(32, bold=True), fill=(255, 255, 255))
        draw_bottom_nav(draw, w, h, 0)

    elif kind == "modes":
        for i, (title, desc, color) in enumerate([
            ("快速创作", "输入一句话，直接生成", (16, 153, 209)),
            ("链接入门", "参考公开视频节奏", (38, 112, 224)),
            ("自定义创作", "模板、图片、视频组合", (8, 177, 168)),
        ]):
            y = 340 + i * 230
            card(draw, (58, y, w - 58, y + 186))
            draw.rounded_rectangle((92, y + 38, 176, y + 122), radius=28, fill=(*color, 255))
            draw.text((112, y + 56), str(i + 1), font=font(38, bold=True), fill=(255, 255, 255))
            draw.text((210, y + 36), title, font=font(36, bold=True), fill=(18, 31, 50))
            draw.text((210, y + 91), desc, font=font(28), fill=(83, 104, 125))
            draw.text((w - 184, y + 70), "开始", font=font(27, bold=True), fill=color)
        card(draw, (58, 1070, w - 58, 1268), fill=(232, 248, 255, 245))
        draw.text((92, 1112), "创作流程更简单", font=font(34, bold=True), fill=(18, 31, 50))
        draw.text((92, 1166), "输入内容 → 选择素材 → 等待生成 → 下载视频", font=font(27), fill=(62, 84, 105))
        draw_bottom_nav(draw, w, h, 0)

    elif kind == "templates":
        card(draw, (58, 330, w - 58, 540))
        draw.text((92, 368), "热门模板", font=font(34, bold=True), fill=(18, 31, 50))
        for i, label in enumerate(["商品展示", "节日祝福", "活动宣传"]):
            p = pill(label, (224, 247, 255, 255), (15, 125, 180, 255))
            shell.alpha_composite(p, (92 + i * 212, 442))
        for i, (title, desc) in enumerate([
            ("轻快宣传片", "适合新品、门店、活动"),
            ("温暖祝福片", "适合节日、生日、家庭分享"),
            ("图文成片", "多张图片自动组织画面"),
        ]):
            y = 590 + i * 230
            card(draw, (58, y, w - 58, y + 188))
            draw.rounded_rectangle((92, y + 36, 246, y + 152), radius=26, fill=(19, 154, 197, 255))
            draw.ellipse((128, y + 58, 210, y + 140), fill=(240, 254, 255, 70))
            draw.text((282, y + 42), title, font=font(34, bold=True), fill=(18, 31, 50))
            draw.text((282, y + 94), desc, font=font(27), fill=(83, 104, 125))
            draw.text((w - 182, y + 116), "应用", font=font(27, bold=True), fill=(15, 125, 180))
        draw_bottom_nav(draw, w, h, 0)

    elif kind == "history":
        card(draw, (58, 330, w - 58, 486), fill=(235, 249, 255, 245))
        draw.text((92, 366), "今日已生成", font=font(30), fill=(73, 91, 112))
        draw.text((92, 406), "12 条视频", font=font(46, bold=True), fill=(18, 31, 50))
        for i, (title, status, color) in enumerate([
            ("新品介绍短视频", "已完成", (10, 159, 125)),
            ("节日祝福视频", "生成中", (35, 126, 218)),
            ("活动宣传片", "可重新生成", (236, 127, 44)),
            ("图文展示视频", "已下载", (10, 159, 125)),
        ]):
            y = 540 + i * 196
            card(draw, (58, y, w - 58, y + 156))
            draw.text((92, y + 34), title, font=font(32, bold=True), fill=(18, 31, 50))
            draw.text((92, y + 84), "查看预览、下载或重新生成", font=font(25), fill=(92, 112, 132))
            draw.rounded_rectangle((w - 214, y + 48, w - 92, y + 100), radius=26, fill=(*color, 30))
            draw.text((w - 188, y + 58), status, font=font(24, bold=True), fill=color)
        draw_bottom_nav(draw, w, h, 1)

    elif kind == "profile":
        draw.ellipse((90, 342, 202, 454), fill=(13, 139, 207, 255))
        draw.text((232, 354), "创作者账号", font=font(38, bold=True), fill=(18, 31, 50))
        draw.text((232, 410), "积分、邀请与下载统一管理", font=font(26), fill=(83, 104, 125))
        card(draw, (58, 510, w - 58, 732), fill=(232, 248, 255, 245))
        draw.text((92, 552), "当前积分", font=font(30), fill=(73, 91, 112))
        draw.text((92, 598), "2,480", font=font(58, bold=True), fill=(18, 31, 50))
        draw.rounded_rectangle((w - 270, 592, w - 92, 654), radius=31, fill=(13, 139, 207))
        draw.text((w - 222, 606), "去充值", font=font(27, bold=True), fill=(255, 255, 255))
        for i, (label, value) in enumerate([
            ("我的邀请", "查看邀请码和邀请记录"),
            ("下载管理", "查看本地下载视频"),
            ("版本更新", "检查最新安装包"),
            ("个人信息", "账号资料与安全设置"),
        ]):
            y = 790 + i * 142
            card(draw, (58, y, w - 58, y + 108))
            draw.text((92, y + 28), label, font=font(30, bold=True), fill=(18, 31, 50))
            draw.text((292, y + 31), value, font=font(25), fill=(83, 104, 125))
        draw_bottom_nav(draw, w, h, 2)

    return shell


def make_market_screenshot(index: int, headline: str, subline: str, kind: str, filename: str) -> None:
    canvas = vertical_gradient((1242, 2688), (244, 252, 255), (217, 242, 250)).convert("RGBA")
    canvas = add_noise(canvas.convert("RGB"), 6).convert("RGBA")
    draw = ImageDraw.Draw(canvas, "RGBA")
    draw.ellipse((-360, -280, 580, 640), fill=(32, 198, 232, 24))
    draw.ellipse((920, 360, 1540, 980), fill=(31, 105, 225, 22))
    draw.ellipse((-160, 2080, 620, 2860), fill=(23, 183, 174, 22))

    icon = Image.open(OUT / "icon-216.png").convert("RGBA")
    canvas.alpha_composite(icon, (84, 84))
    draw.text((330, 104), APP_NAME, font=font(58, bold=True), fill=(14, 35, 62))
    draw.text((330, 178), TAGLINE, font=font(34), fill=(55, 88, 112))

    draw.text((84, 360), f"0{index}", font=font(48, bold=True), fill=(20, 146, 199, 190))
    y = draw_multiline(draw, headline, (84, 426), font(78, bold=True), (13, 31, 54), 1000, 18)
    y = draw_multiline(draw, subline, (84, y + 24), font(34), (65, 89, 112), 1020, 10)

    phone = draw_phone_content(kind)
    phone = phone.resize((790, 1672), Image.Resampling.LANCZOS)
    paste_shadow(canvas, phone, (226, 900), blur=38, alpha=70)

    draw.rounded_rectangle((84, 2508, 1158, 2594), radius=43, fill=(12, 143, 204, 255))
    footer = "赛隆AIGC创作平台旗下 AI 视频创作工具"
    fw = draw.textbbox((0, 0), footer, font=font(32, bold=True))[2]
    draw.text(((1242 - fw) // 2, 2530), footer, font=font(32, bold=True), fill=(255, 255, 255))
    canvas.convert("RGB").save(OUT / filename, quality=96)


def make_raw_screenshot(kind: str, filename: str) -> None:
    """Create a near-store screenshot without marketing headline chrome."""
    raw_dir = OUT / "raw-screenshots"
    raw_dir.mkdir(parents=True, exist_ok=True)
    shell = draw_phone_content(kind).convert("RGBA")
    # Crop away the simulated black device frame and resize to a common 1080x2400 store screenshot.
    crop = shell.crop((18, 18, shell.width - 18, shell.height - 18))
    crop = crop.resize((1080, 2400), Image.Resampling.LANCZOS)
    crop.convert("RGB").save(raw_dir / filename, quality=96)


def make_feature_graphic() -> None:
    canvas = vertical_gradient((1024, 500), (7, 38, 78), (19, 168, 214)).convert("RGBA")
    draw = ImageDraw.Draw(canvas, "RGBA")
    draw.ellipse((720, -260, 1300, 330), fill=(105, 235, 255, 30))
    draw.ellipse((-300, 260, 320, 820), fill=(255, 255, 255, 26))
    icon = Image.open(OUT / "icon-216.png").convert("RGBA")
    canvas.alpha_composite(icon, (82, 142))
    draw.text((348, 112), APP_NAME, font=font(70, bold=True), fill=(255, 255, 255))
    draw.text((350, 208), "一句话生成 AI 视频", font=font(42, bold=True), fill=(223, 253, 255))
    draw.text((352, 286), "文字、语音、图片、模板，轻松完成创作", font=font(26), fill=(220, 246, 255))
    canvas.convert("RGB").save(OUT / "feature-graphic-1024x500.png", quality=96)


def make_readme() -> None:
    text = f"""# {APP_NAME} 应用市场素材

生成时间：2026-05-22

## 图标

- `icon-1024.png`：应用市场 1024x1024 图标
- `icon-512.png`：512x512 图标
- `icon-216.png`：216x216 图标

## 宣传图

- `feature-graphic-1024x500.png`：横版应用市场宣传图

## 应用截图

### 宣传版截图

- `screenshot-01-create.png`：一句话生成 AI 视频
- `screenshot-02-modes.png`：多种方式便捷创作
- `screenshot-03-templates.png`：模板与素材
- `screenshot-04-history.png`：历史记录与下载
- `screenshot-05-profile.png`：账号与下载管理

### 纯截图版

- `raw-screenshots/raw-01-create.png`
- `raw-screenshots/raw-02-modes.png`
- `raw-screenshots/raw-03-templates.png`
- `raw-screenshots/raw-04-history.png`
- `raw-screenshots/raw-05-profile.png`

## 文案定位

应用名称：{APP_NAME}
副标题：{TAGLINE}
定位：便捷的 AI 视频创作工具。

注意：这些是应用市场展示素材包，当前脚本没有修改 Flutter 工程内的正式 App 图标和应用名称。
"""
    (OUT / "README.md").write_text(text, encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    make_app_icon()
    make_feature_graphic()
    screenshots = [
        (1, "一句话生成 AI 视频", "输入想法，选择素材，快速完成短视频创作。", "create", "screenshot-01-create.png"),
        (2, "多种方式便捷创作", "文字、语音、图片和链接都可以成为创作素材。", "modes", "screenshot-02-modes.png"),
        (3, "模板让成片更轻松", "常用场景模板，适合宣传、祝福和展示。", "templates", "screenshot-03-templates.png"),
        (4, "生成进度清晰可见", "历史任务自动保存，随时预览、下载和管理。", "history", "screenshot-04-history.png"),
        (5, "账号资产统一管理", "积分、邀请、下载和版本更新集中处理。", "profile", "screenshot-05-profile.png"),
    ]
    for args in screenshots:
        make_market_screenshot(*args)
    for kind, filename in [
        ("create", "raw-01-create.png"),
        ("modes", "raw-02-modes.png"),
        ("templates", "raw-03-templates.png"),
        ("history", "raw-04-history.png"),
        ("profile", "raw-05-profile.png"),
    ]:
        make_raw_screenshot(kind, filename)
    make_readme()


if __name__ == "__main__":
    main()
