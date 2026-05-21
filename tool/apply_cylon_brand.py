from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
SOURCE_LOGO = Path(r"E:\windows\Desktop\微信图片_20260515215212_968_293.png")
BRAND_NAME = "赛隆视创"
APP_VERSION = "1.3.6"
APP_BUILD = 10


TEXT_FILES = [
    "pubspec.yaml",
    "lib/app/constants.dart",
    "lib/core/utils/video_save_helper.dart",
    "lib/core/services/download_manager_service.dart",
    "lib/presentation/create/create_controller.dart",
    "lib/presentation/auth/login_page.dart",
    "android/app/src/main/res/values/strings.xml",
    "ios/Runner/Info.plist",
    "macos/Runner/Configs/AppInfo.xcconfig",
    "linux/runner/my_application.cc",
    "windows/runner/Runner.rc",
    "windows/runner/main.cpp",
    "web/manifest.json",
    "elderly-video-app/index.html",
    "elderly-video-app/src/pages/AppShellPage.vue",
    "elderly-video-app/src/components/AuthHero.vue",
    "elderly-video-app/src/pages/HistoryPage.vue",
    "elderly-video-app/src/pages/CreatePage.vue",
    "elderly-video-app/src/utils/events.js",
    "elderly-video-app/src/utils/storage.js",
    "elderly-video-app/README.md",
    "frontend/i18n/messages/cn.json",
    "frontend/i18n/messages/en.json",
    "frontend/src/layout/components/sidebar/components/SideLogo.vue",
    "frontend/src/views/login/index.vue",
    "backend/app/settings/config.py",
    "backend/app/core/openapi.py",
]

REPLACEMENTS = {
    "拾光视频管理后台": "赛隆视创管理后台",
    "拾光视频后台": "赛隆视创后台",
    "拾光视频服务端": "赛隆视创服务端",
    "拾光视频统一服务端接口": "赛隆视创统一服务端接口",
    "拾光视频 App": "赛隆视创 App",
    "拾光视频 H5": "赛隆视创 H5",
    "拾光视频": BRAND_NAME,
    "银龄 AI 短视频助手": "赛隆视创 AI 视频创作平台",
    "更适合长辈使用的 AI 视频创作工具": "面向高效创作的 AI 视频生成平台",
    "更适合长辈使用的简洁创作助手": "面向高效创作的简洁视频助手",
    "更适合长辈观看": "更适合目标受众观看",
    "shiguang-app-tab-reselect": "cylon-app-tab-reselect",
    "shiguang-app-recharge-request": "cylon-app-recharge-request",
    "sg_video_auth_token": "cylon_video_auth_token",
    "sg_video_auth_user": "cylon_video_auth_user",
}


def trim_logo(image: Image.Image) -> Image.Image:
    rgba = image.convert("RGBA")
    pixels = rgba.load()
    width, height = rgba.size
    xs: list[int] = []
    ys: list[int] = []
    for y in range(height):
        for x in range(width):
            r, g, b, a = pixels[x, y]
            if a > 0 and not (r > 245 and g > 245 and b > 245):
                xs.append(x)
                ys.append(y)
    if not xs or not ys:
        return rgba
    pad = 16
    box = (
        max(min(xs) - pad, 0),
        max(min(ys) - pad, 0),
        min(max(xs) + pad, width),
        min(max(ys) + pad, height),
    )
    return rgba.crop(box)


def rounded_rect_mask(size: int, radius: int) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((0, 0, size, size), radius=radius, fill=255)
    return mask


def make_icon(size: int) -> Image.Image:
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    base = Image.new("RGBA", (size, size), (255, 255, 255, 255))
    mask = rounded_rect_mask(size, max(1, int(size * 0.21)))
    canvas.alpha_composite(Image.composite(base, Image.new("RGBA", (size, size), (0, 0, 0, 0)), mask))

    logo = trim_logo(Image.open(SOURCE_LOGO))
    target_w = int(size * 0.78)
    target_h = int(size * 0.58)
    scale = min(target_w / logo.width, target_h / logo.height)
    next_size = (max(1, int(logo.width * scale)), max(1, int(logo.height * scale)))
    logo = logo.resize(next_size, Image.Resampling.LANCZOS)
    x = (size - logo.width) // 2
    y = (size - logo.height) // 2
    canvas.alpha_composite(logo, (x, y))
    return canvas


def make_logo(width: int, height: int) -> Image.Image:
    canvas = Image.new("RGBA", (width, height), (255, 255, 255, 0))
    logo = trim_logo(Image.open(SOURCE_LOGO))
    scale = min((width * 0.92) / logo.width, (height * 0.82) / logo.height)
    next_size = (max(1, int(logo.width * scale)), max(1, int(logo.height * scale)))
    logo = logo.resize(next_size, Image.Resampling.LANCZOS)
    canvas.alpha_composite(logo, ((width - logo.width) // 2, (height - logo.height) // 2))
    return canvas


def save_png(path: str, image: Image.Image) -> None:
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target)


def apply_text_replacements() -> None:
    for rel in TEXT_FILES:
        path = ROOT / rel
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        original = text
        for old, new in REPLACEMENTS.items():
            text = text.replace(old, new)
        text = text.replace("version: 1.3.5+9", f"version: {APP_VERSION}+{APP_BUILD}")
        text = text.replace('VERSION: str = "1.3.5"', f'VERSION: str = "{APP_VERSION}"')
        text = text.replace("current_version: '1.3.5'", f"current_version: '{APP_VERSION}'")
        text = text.replace("current_build_number: '9'", f"current_build_number: '{APP_BUILD}'")
        if text != original:
            path.write_text(text, encoding="utf-8")


def update_json_files() -> None:
    manifest_path = ROOT / "web/manifest.json"
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    data["name"] = BRAND_NAME
    data["short_name"] = BRAND_NAME
    data["description"] = "赛隆视创 AI 视频创作平台"
    manifest_path.write_text(json.dumps(data, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")


def copy_web_icons() -> None:
    icon512 = make_icon(512)
    icon192 = make_icon(192)
    icon64 = make_icon(64)
    logo512 = make_logo(512, 512)
    save_png("assets/app_icon/app_icon.png", make_icon(1024))
    save_png("web/icons/Icon-512.png", icon512)
    save_png("web/icons/Icon-192.png", icon192)
    save_png("web/icons/Icon-maskable-512.png", icon512)
    save_png("web/icons/Icon-maskable-192.png", icon192)
    save_png("web/favicon.png", icon64)
    save_png("elderly-video-app/public/shiguang-icon.png", icon512)
    save_png("elderly-video-app/public/cylon-icon.png", icon512)
    save_png("frontend/public/shiguang-icon.png", icon512)
    save_png("frontend/public/cylon-icon.png", icon512)
    save_png("cylon.jpg", Image.open(SOURCE_LOGO).convert("RGB"))


def main() -> None:
    copy_web_icons()
    apply_text_replacements()
    update_json_files()


if __name__ == "__main__":
    main()
