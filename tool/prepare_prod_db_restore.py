from __future__ import annotations

import datetime as dt
import shutil
import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DB = ROOT / "backend" / "db.sqlite3"
OUTPUT_DB = ROOT / "artifacts" / "prod-db-restore" / "db.sqlite3"


def main() -> None:
    OUTPUT_DB.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOURCE_DB, OUTPUT_DB)

    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(OUTPUT_DB)
    cur = conn.cursor()
    print("before_integrity", cur.execute("pragma integrity_check").fetchone())

    if not cur.execute(
        """
        select 1 from app_release
         where platform = 'android' and channel = 'lan' and build_number = 9
        """
    ).fetchone():
        cur.execute(
            """
            insert into app_release
              (platform, channel, version_name, build_number, title, release_notes,
               download_url, force_update, is_active, published_at, created_at, updated_at)
            values (?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?, ?)
            """,
            (
                "android",
                "lan",
                "1.3.5",
                9,
                "拾光视频 V1.3.5 正式版",
                "1. 更新客户端版本号到 1.3.5+9。\n"
                "2. 官网新增/更新 Android APK 下载入口。\n"
                "3. 同步极光蓝视觉版本与线上安装包下载地址。",
                "https://file.cylonai.cn/api/app/releases/files/V1.3.5.apk",
                "2026-05-14 03:39:38",
                "2026-05-14 03:39:38",
                now,
            ),
        )

    cur.execute(
        """
        update app_release
           set is_active = 0, updated_at = ?
         where platform = 'android' and channel = 'lan'
        """,
        (now,),
    )

    release_notes = (
        "1. 全端品牌升级为赛隆视创。\n"
        "2. 更新 App 图标、H5 网站 Logo 与管理后台 Logo。\n"
        "3. 同步发布 Android 1.3.6+10 安装包与版本更新记录。"
    )
    release_payload = (
        "1.3.6",
        "赛隆视创 V1.3.6 正式版",
        release_notes,
        "https://file.cylonai.cn/api/app/releases/files/V1.3.6.apk",
        now,
        now,
    )
    if cur.execute(
        """
        select 1 from app_release
         where platform = 'android' and channel = 'lan' and build_number = 10
        """
    ).fetchone():
        cur.execute(
            """
            update app_release
               set version_name = ?, title = ?, release_notes = ?, download_url = ?,
                   force_update = 0, is_active = 1, published_at = ?, updated_at = ?
             where platform = 'android' and channel = 'lan' and build_number = 10
            """,
            release_payload,
        )
    else:
        cur.execute(
            """
            insert into app_release
              (platform, channel, version_name, build_number, title, release_notes,
               download_url, force_update, is_active, published_at, created_at, updated_at)
            values (?, ?, ?, ?, ?, ?, ?, 0, 1, ?, ?, ?)
            """,
            (
                "android",
                "lan",
                "1.3.6",
                10,
                "赛隆视创 V1.3.6 正式版",
                release_notes,
                "https://file.cylonai.cn/api/app/releases/files/V1.3.6.apk",
                now,
                now,
                now,
            ),
        )

    conn.commit()
    print("after_integrity", cur.execute("pragma integrity_check").fetchone())
    for row in cur.execute(
        """
        select id, version_name, build_number, title, download_url, is_active
          from app_release
         order by build_number desc
         limit 4
        """
    ):
        print(repr(row))
    conn.close()
    print(OUTPUT_DB)


if __name__ == "__main__":
    main()
