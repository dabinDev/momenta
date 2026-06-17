from fastapi import FastAPI
from fastapi.middleware import Middleware
from fastapi.middleware.cors import CORSMiddleware
from tortoise import Tortoise
from tortoise.expressions import Q

from app.api import api_router
from app.controllers.api import api_controller
from app.controllers.user import UserCreate, user_controller
from app.core.exceptions import (
    DoesNotExist,
    DoesNotExistHandle,
    HTTPException,
    HttpExcHandle,
    IntegrityError,
    IntegrityHandle,
    RequestValidationError,
    RequestValidationHandle,
    ResponseValidationError,
    ResponseValidationHandle,
)
from app.models.admin import Api, Menu, Role
from app.schemas.menus import MenuType
from app.settings.config import settings

from .middlewares import BackGroundTaskMiddleware, HttpAuditLogMiddleware


def make_middlewares():
    return [
        Middleware(
            CORSMiddleware,
            allow_origins=settings.CORS_ORIGINS,
            allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
            allow_methods=settings.CORS_ALLOW_METHODS,
            allow_headers=settings.CORS_ALLOW_HEADERS,
        ),
        Middleware(BackGroundTaskMiddleware),
        Middleware(
            HttpAuditLogMiddleware,
            methods=["GET", "POST", "PUT", "DELETE"],
            exclude_paths=[
                "/api/v1/base/access_token",
                "/docs",
                "/openapi.json",
                "/media",
            ],
        ),
    ]


def register_exceptions(app: FastAPI):
    app.add_exception_handler(DoesNotExist, DoesNotExistHandle)
    app.add_exception_handler(HTTPException, HttpExcHandle)
    app.add_exception_handler(IntegrityError, IntegrityHandle)
    app.add_exception_handler(RequestValidationError, RequestValidationHandle)
    app.add_exception_handler(ResponseValidationError, ResponseValidationHandle)


def register_routers(app: FastAPI, prefix: str = "/api"):
    app.include_router(api_router, prefix=prefix)


async def init_superuser():
    user_exists = await user_controller.model.exists()
    if not user_exists:
        await user_controller.create_user(
            UserCreate(
                username="admin",
                email="admin@admin.com",
                password="123456",
                is_active=True,
                is_superuser=True,
            )
        )


async def init_menus():
    legacy_parent = await Menu.filter(path="/system", parent_id=0).first()
    if legacy_parent:
        legacy_parent.name = "系统入口"
        legacy_parent.order = 99
        legacy_parent.icon = "carbon:gui-management"
        legacy_parent.is_hidden = True
        legacy_parent.component = "Layout"
        legacy_parent.keepalive = False
        legacy_parent.redirect = ""
        await legacy_parent.save()

    groups = [
        {
            "path": "/access",
            "name": "用户与权限",
            "order": 1,
            "icon": "material-symbols:admin-panel-settings-outline-rounded",
            "redirect": "/access/user",
            "children": [
                {
                    "path": "user",
                    "name": "用户管理",
                    "order": 1,
                    "icon": "material-symbols:person-outline-rounded",
                    "component": "/system/user",
                },
                {
                    "path": "invite-code",
                    "name": "邀请码管理",
                    "order": 2,
                    "icon": "material-symbols:key-outline-rounded",
                    "component": "/system/invite-code",
                },
                {
                    "path": "role",
                    "name": "角色管理",
                    "order": 3,
                    "icon": "carbon:user-role",
                    "component": "/system/role",
                },
                {
                    "path": "dept",
                    "name": "部门管理",
                    "order": 4,
                    "icon": "mingcute:department-line",
                    "component": "/system/dept",
                },
            ],
        },
        {
            "path": "/operation",
            "name": "运营与任务",
            "order": 2,
            "icon": "material-symbols:movie-info-outline-rounded",
            "redirect": "/operation/task",
            "children": [
                {
                    "path": "task",
                    "name": "视频任务",
                    "order": 1,
                    "icon": "material-symbols:movie-outline-rounded",
                    "component": "/system/task",
                },
                {
                    "path": "voice-log",
                    "name": "语音日志",
                    "order": 2,
                    "icon": "material-symbols:graphic-eq-rounded",
                    "component": "/system/voice-log",
                },
                {
                    "path": "point-ledger",
                    "name": "积分流水",
                    "order": 3,
                    "icon": "material-symbols:receipt-long-outline-rounded",
                    "component": "/system/point-ledger",
                },
                {
                    "path": "recharge-order",
                    "name": "充值订单",
                    "order": 4,
                    "icon": "material-symbols:payments-outline-rounded",
                    "component": "/system/recharge-order",
                },
                {
                    "path": "app-release",
                    "name": "版本发布",
                    "order": 5,
                    "icon": "material-symbols:system-update-alt-rounded",
                    "component": "/system/app-release",
                },
            ],
        },
        {
            "path": "/config",
            "name": "配置与审计",
            "order": 3,
            "icon": "material-symbols:tune-rounded",
            "redirect": "/config/app-config",
            "children": [
                {
                    "path": "app-config",
                    "name": "平台与计费",
                    "order": 1,
                    "icon": "material-symbols:hub-rounded",
                    "component": "/system/app-config",
                },
                {
                    "path": "model-center",
                    "name": "模型管理",
                    "order": 2,
                    "icon": "material-symbols:view-in-ar-outline-rounded",
                    "component": "/system/model-center",
                },
                {
                    "path": "menu",
                    "name": "菜单管理",
                    "order": 3,
                    "icon": "material-symbols:list-alt-outline",
                    "component": "/system/menu",
                },
                {
                    "path": "api",
                    "name": "接口管理",
                    "order": 4,
                    "icon": "ant-design:api-outlined",
                    "component": "/system/api",
                },
                {
                    "path": "auditlog",
                    "name": "审计日志",
                    "order": 5,
                    "icon": "ph:clipboard-text-bold",
                    "component": "/system/auditlog",
                },
                {
                    "path": "ai-debug",
                    "name": "AI 调试台",
                    "order": 6,
                    "icon": "material-symbols:experiment-outline-rounded",
                    "component": "/system/ai-debug",
                },
            ],
        },
    ]

    for group in groups:
        parent = await Menu.filter(path=group["path"], parent_id=0).first()
        if not parent:
            parent = await Menu.create(
                menu_type=MenuType.CATALOG,
                name=group["name"],
                path=group["path"],
                order=group["order"],
                parent_id=0,
                icon=group["icon"],
                is_hidden=False,
                component="Layout",
                keepalive=False,
                redirect=group["redirect"],
            )
        else:
            parent.name = group["name"]
            parent.order = group["order"]
            parent.icon = group["icon"]
            parent.is_hidden = False
            parent.component = "Layout"
            parent.keepalive = False
            parent.redirect = group["redirect"]
            await parent.save()

        for item in group["children"]:
            menu = await Menu.filter(component=item["component"]).first()
            if not menu:
                await Menu.create(
                    menu_type=MenuType.MENU,
                    name=item["name"],
                    path=item["path"],
                    order=item["order"],
                    parent_id=parent.id,
                    icon=item["icon"],
                    is_hidden=False,
                    component=item["component"],
                    keepalive=False,
                )
                continue

            menu.name = item["name"]
            menu.path = item["path"]
            menu.order = item["order"]
            menu.parent_id = parent.id
            menu.icon = item["icon"]
            menu.component = item["component"]
            menu.is_hidden = False
            menu.keepalive = False
            await menu.save()

    top_menu = await Menu.filter(path="/top-menu", parent_id=0).first()
    if not top_menu:
        await Menu.create(
            menu_type=MenuType.MENU,
            name="顶部菜单",
            path="/top-menu",
            order=10,
            parent_id=0,
            icon="material-symbols:featured-play-list-outline",
            is_hidden=False,
            component="/top-menu",
            keepalive=False,
            redirect="",
        )
    else:
        top_menu.name = "顶部菜单"
        top_menu.order = 10
        top_menu.icon = "material-symbols:featured-play-list-outline"
        top_menu.is_hidden = False
        top_menu.component = "/top-menu"
        top_menu.keepalive = False
        top_menu.redirect = ""
        await top_menu.save()


async def init_apis():
    await api_controller.refresh_api()


async def init_db():
    await Tortoise.init(config=settings.TORTOISE_ORM)
    await Tortoise.generate_schemas(safe=True)
    await ensure_runtime_schema()


async def ensure_runtime_schema():
    default_connection = settings.TORTOISE_ORM["apps"]["models"]["default_connection"]
    connection = Tortoise.get_connection(default_connection)
    dialect = connection.capabilities.dialect

    if dialect == "sqlite":
        await _ensure_sqlite_schema(connection)
        return

    if dialect == "mysql":
        await _ensure_mysql_schema(connection)


async def _ensure_sqlite_schema(connection):
    statements: list[str] = []

    platform_config_columns = await connection.execute_query_dict("PRAGMA table_info('platform_ai_config')")
    existing_platform_config_columns = {str(item.get("name") or "").strip() for item in platform_config_columns}
    platform_config_missing_columns = {
        "points_enabled": "INTEGER NOT NULL DEFAULT 1",
        "recharge_enabled": "INTEGER NOT NULL DEFAULT 1",
        "video_generation_cost": "INTEGER NOT NULL DEFAULT 10",
        "wechat_pay_enabled": "INTEGER NOT NULL DEFAULT 1",
        "alipay_pay_enabled": "INTEGER NOT NULL DEFAULT 0",
    }
    statements.extend(
        f'ALTER TABLE "platform_ai_config" ADD COLUMN "{column}" {definition};'
        for column, definition in platform_config_missing_columns.items()
        if column not in existing_platform_config_columns
    )

    app_config_columns = await connection.execute_query_dict("PRAGMA table_info('user_app_config')")
    existing_app_config_columns = {str(item.get("name") or "").strip() for item in app_config_columns}
    app_config_missing_columns = {
        "override_enabled": "INTEGER NOT NULL DEFAULT 0",
        "provider_base_url": "VARCHAR(255) NOT NULL DEFAULT ''",
        "provider_api_key": "VARCHAR(255) NOT NULL DEFAULT ''",
        "speech_base_url": "VARCHAR(255) NOT NULL DEFAULT ''",
        "speech_api_key": "VARCHAR(255) NOT NULL DEFAULT ''",
        "speech_model": "VARCHAR(120) NOT NULL DEFAULT ''",
        "image_base_url": "VARCHAR(255) NOT NULL DEFAULT ''",
        "image_api_key": "VARCHAR(255) NOT NULL DEFAULT ''",
        "image_model": "VARCHAR(120) NOT NULL DEFAULT ''",
    }
    statements.extend(
        f'ALTER TABLE "user_app_config" ADD COLUMN "{column}" {definition};'
        for column, definition in app_config_missing_columns.items()
        if column not in existing_app_config_columns
    )

    user_columns = await connection.execute_query_dict("PRAGMA table_info('user')")
    existing_user_columns = {str(item.get("name") or "").strip() for item in user_columns}
    user_missing_columns = {
        "registration_source": "VARCHAR(20) NOT NULL DEFAULT 'admin'",
        "invite_code_id": "BIGINT NULL",
        "allow_private_ai_override": "INTEGER NOT NULL DEFAULT 0",
        "points_balance": "INTEGER NOT NULL DEFAULT 0",
        "total_points_spent": "INTEGER NOT NULL DEFAULT 0",
        "total_points_recharged": "INTEGER NOT NULL DEFAULT 0",
        "completed_recharge_count": "INTEGER NOT NULL DEFAULT 0",
    }
    statements.extend(
        f'ALTER TABLE "user" ADD COLUMN "{column}" {definition};'
        for column, definition in user_missing_columns.items()
        if column not in existing_user_columns
    )

    video_task_columns = await connection.execute_query_dict("PRAGMA table_info('video_task')")
    existing_video_task_columns = {str(item.get("name") or "").strip() for item in video_task_columns}
    video_task_missing_columns = {
        "points_cost": "INTEGER NOT NULL DEFAULT 0",
        "points_charge_token": "VARCHAR(64) NULL",
        "points_refunded": "INTEGER NOT NULL DEFAULT 0",
        "points_refunded_at": "TIMESTAMP NULL",
        "remote_video_url": "VARCHAR(500) NULL",
        "cos_video_url": "VARCHAR(500) NULL",
    }
    statements.extend(
        f'ALTER TABLE "video_task" ADD COLUMN "{column}" {definition};'
        for column, definition in video_task_missing_columns.items()
        if column not in existing_video_task_columns
    )

    ai_provider_tables = await connection.execute_query_dict(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_provider'"
    )
    if not ai_provider_tables:
        statements.append(
            """
            CREATE TABLE "ai_provider" (
              "id" INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
              "name" VARCHAR(80) NOT NULL,
              "protocol" VARCHAR(40) NOT NULL DEFAULT 'openai_compatible',
              "base_url" VARCHAR(255) NOT NULL,
              "api_key" VARCHAR(255) NOT NULL DEFAULT '',
              "is_enabled" INTEGER NOT NULL DEFAULT 1,
              "priority" INTEGER NOT NULL DEFAULT 10,
              "notes" VARCHAR(255),
              "last_sync_at" TIMESTAMP,
              "last_test_status" VARCHAR(20) NOT NULL DEFAULT '',
              "last_error" TEXT,
              "created_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
              "updated_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

    ai_discovered_tables = await connection.execute_query_dict(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_provider_discovered_model'"
    )
    if not ai_discovered_tables:
        statements.append(
            """
            CREATE TABLE "ai_provider_discovered_model" (
              "id" INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
              "provider_id" BIGINT NOT NULL,
              "remote_model_id" VARCHAR(160) NOT NULL,
              "service_type" VARCHAR(20) NOT NULL DEFAULT 'llm',
              "owned_by" VARCHAR(120),
              "suggested_display_name" VARCHAR(180),
              "admin_display_name" VARCHAR(180),
              "test_status" VARCHAR(20) NOT NULL DEFAULT '',
              "test_message" VARCHAR(255),
              "test_response" TEXT,
              "tested_at" TIMESTAMP,
              "is_selected" INTEGER NOT NULL DEFAULT 0,
              "is_added_to_pool" INTEGER NOT NULL DEFAULT 0,
              "model_catalog_id" BIGINT,
              "raw_payload" JSON,
              "created_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
              "updated_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
              UNIQUE ("provider_id", "remote_model_id", "service_type")
            );
            """
        )

    ai_model_columns = await connection.execute_query_dict("PRAGMA table_info('ai_model_catalog')")
    existing_ai_model_columns = {str(item.get("name") or "").strip() for item in ai_model_columns}
    ai_model_missing_columns = {
        "provider_id": "BIGINT NULL",
        "is_visible": "INTEGER NOT NULL DEFAULT 1",
        "test_status": "VARCHAR(20) NOT NULL DEFAULT ''",
        "test_message": "VARCHAR(255) NULL",
        "tested_at": "TIMESTAMP NULL",
    }
    statements.extend(
        f'ALTER TABLE "ai_model_catalog" ADD COLUMN "{column}" {definition};'
        for column, definition in ai_model_missing_columns.items()
        if column not in existing_ai_model_columns
    )

    invite_code_tables = await connection.execute_query_dict(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='invite_code'"
    )
    if not invite_code_tables:
        statements.append(
            """
            CREATE TABLE "invite_code" (
              "id" INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
              "code" VARCHAR(64) NOT NULL UNIQUE,
              "remark" VARCHAR(255),
              "max_uses" INT NOT NULL DEFAULT 1,
              "used_count" INT NOT NULL DEFAULT 0,
              "is_active" INT NOT NULL DEFAULT 1,
              "expires_at" TIMESTAMP,
              "created_by_user_id" BIGINT,
              "owner_user_id" BIGINT,
              "created_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
              "updated_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
    else:
        invite_code_columns = await connection.execute_query_dict("PRAGMA table_info('invite_code')")
        existing_invite_code_columns = {str(item.get("name") or "").strip() for item in invite_code_columns}
        if "owner_user_id" not in existing_invite_code_columns:
            statements.append('ALTER TABLE "invite_code" ADD COLUMN "owner_user_id" BIGINT NULL;')

    point_ledger_tables = await connection.execute_query_dict(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='point_ledger'"
    )
    if not point_ledger_tables:
        statements.append(
            """
            CREATE TABLE "point_ledger" (
              "id" INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
              "user_id" BIGINT NOT NULL,
              "change_amount" INT NOT NULL,
              "balance_after" INT NOT NULL,
              "direction" VARCHAR(16) NOT NULL,
              "transaction_type" VARCHAR(40) NOT NULL,
              "title" VARCHAR(80) NOT NULL,
              "remark" VARCHAR(255),
              "related_user_id" BIGINT,
              "invite_code_id" BIGINT,
              "recharge_order_id" BIGINT,
              "task_id" BIGINT,
              "operator_user_id" BIGINT,
              "unique_key" VARCHAR(120) UNIQUE,
              "meta" JSON,
              "created_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
              "updated_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

    recharge_order_tables = await connection.execute_query_dict(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='recharge_order'"
    )
    if not recharge_order_tables:
        statements.append(
            """
            CREATE TABLE "recharge_order" (
              "id" INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
              "order_no" VARCHAR(40) NOT NULL UNIQUE,
              "user_id" BIGINT NOT NULL,
              "package_code" VARCHAR(40) NOT NULL,
              "package_name" VARCHAR(80) NOT NULL,
              "amount_fen" INT NOT NULL,
              "points_amount" INT NOT NULL,
              "pay_method" VARCHAR(20) NOT NULL,
              "status" VARCHAR(20) NOT NULL DEFAULT 'pending',
              "source" VARCHAR(20) NOT NULL DEFAULT 'app',
              "is_new_user_offer" INT NOT NULL DEFAULT 0,
              "paid_at" TIMESTAMP,
              "operator_user_id" BIGINT,
              "remark" VARCHAR(255),
              "meta" JSON,
              "created_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
              "updated_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

    wechat_identity_tables = await connection.execute_query_dict(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='wechat_identity'"
    )
    if not wechat_identity_tables:
        statements.append(
            """
            CREATE TABLE "wechat_identity" (
              "id" INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
              "openid" VARCHAR(128) NOT NULL UNIQUE,
              "unionid" VARCHAR(128),
              "user_id" BIGINT,
              "session_key" VARCHAR(255) NOT NULL DEFAULT '',
              "profile" JSON,
              "last_login_at" TIMESTAMP,
              "created_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
              "updated_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

    statements.extend(
        [
            'CREATE INDEX IF NOT EXISTS "idx_invite_code_code" ON "invite_code" ("code");',
            'CREATE INDEX IF NOT EXISTS "idx_invite_code_is_active" ON "invite_code" ("is_active");',
            'CREATE INDEX IF NOT EXISTS "idx_invite_code_owner_user_id" ON "invite_code" ("owner_user_id");',
            'CREATE INDEX IF NOT EXISTS "idx_video_task_points_charge_token" ON "video_task" ("points_charge_token");',
            'CREATE INDEX IF NOT EXISTS "idx_video_task_points_refunded" ON "video_task" ("points_refunded");',
            'CREATE INDEX IF NOT EXISTS "idx_point_ledger_user_id" ON "point_ledger" ("user_id");',
            'CREATE INDEX IF NOT EXISTS "idx_point_ledger_transaction_type" ON "point_ledger" ("transaction_type");',
            'CREATE INDEX IF NOT EXISTS "idx_point_ledger_task_id" ON "point_ledger" ("task_id");',
            'CREATE INDEX IF NOT EXISTS "idx_recharge_order_user_id" ON "recharge_order" ("user_id");',
            'CREATE INDEX IF NOT EXISTS "idx_recharge_order_status" ON "recharge_order" ("status");',
            'CREATE INDEX IF NOT EXISTS "idx_wechat_identity_openid" ON "wechat_identity" ("openid");',
            'CREATE INDEX IF NOT EXISTS "idx_wechat_identity_user_id" ON "wechat_identity" ("user_id");',
            'CREATE INDEX IF NOT EXISTS "idx_ai_provider_base_url" ON "ai_provider" ("base_url");',
            'CREATE INDEX IF NOT EXISTS "idx_ai_provider_is_enabled" ON "ai_provider" ("is_enabled");',
            'CREATE INDEX IF NOT EXISTS "idx_ai_model_catalog_provider_id" ON "ai_model_catalog" ("provider_id");',
            'CREATE INDEX IF NOT EXISTS "idx_ai_model_catalog_is_visible" ON "ai_model_catalog" ("is_visible");',
            'CREATE INDEX IF NOT EXISTS "idx_ai_model_catalog_test_status" ON "ai_model_catalog" ("test_status");',
            'CREATE INDEX IF NOT EXISTS "idx_ai_provider_discovered_provider_id" ON "ai_provider_discovered_model" ("provider_id");',
            'CREATE INDEX IF NOT EXISTS "idx_ai_provider_discovered_service_type" ON "ai_provider_discovered_model" ("service_type");',
            'CREATE INDEX IF NOT EXISTS "idx_ai_provider_discovered_test_status" ON "ai_provider_discovered_model" ("test_status");',
            'CREATE INDEX IF NOT EXISTS "idx_ai_provider_discovered_pool" ON "ai_provider_discovered_model" ("is_added_to_pool");',
        ]
    )

    if statements:
        await connection.execute_script("".join(statements))


async def _ensure_mysql_schema(connection):
    current_db = settings.DB_NAME

    platform_config_columns = await connection.execute_query_dict(
        f"""
        SELECT COLUMN_NAME AS name
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = '{current_db}' AND TABLE_NAME = 'platform_ai_config'
        """
    )
    existing_platform_config_columns = {str(item.get("name") or "").strip() for item in platform_config_columns}
    platform_config_missing_columns = {
        "points_enabled": "TINYINT(1) NOT NULL DEFAULT 1",
        "recharge_enabled": "TINYINT(1) NOT NULL DEFAULT 1",
        "video_generation_cost": "INT NOT NULL DEFAULT 10",
        "wechat_pay_enabled": "TINYINT(1) NOT NULL DEFAULT 1",
        "alipay_pay_enabled": "TINYINT(1) NOT NULL DEFAULT 0",
    }
    for column, definition in platform_config_missing_columns.items():
        if column not in existing_platform_config_columns:
            await connection.execute_script(f"ALTER TABLE `platform_ai_config` ADD COLUMN `{column}` {definition};")

    app_config_columns = await connection.execute_query_dict(
        f"""
        SELECT COLUMN_NAME AS name
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = '{current_db}' AND TABLE_NAME = 'user_app_config'
        """
    )
    existing_app_config_columns = {str(item.get("name") or "").strip() for item in app_config_columns}
    app_config_missing_columns = {
        "override_enabled": "TINYINT(1) NOT NULL DEFAULT 0",
        "provider_base_url": "VARCHAR(255) NOT NULL DEFAULT ''",
        "provider_api_key": "VARCHAR(255) NOT NULL DEFAULT ''",
        "speech_base_url": "VARCHAR(255) NOT NULL DEFAULT ''",
        "speech_api_key": "VARCHAR(255) NOT NULL DEFAULT ''",
        "speech_model": "VARCHAR(120) NOT NULL DEFAULT ''",
        "image_base_url": "VARCHAR(255) NOT NULL DEFAULT ''",
        "image_api_key": "VARCHAR(255) NOT NULL DEFAULT ''",
        "image_model": "VARCHAR(120) NOT NULL DEFAULT ''",
    }
    for column, definition in app_config_missing_columns.items():
        if column not in existing_app_config_columns:
            await connection.execute_script(f"ALTER TABLE `user_app_config` ADD COLUMN `{column}` {definition};")

    user_columns = await connection.execute_query_dict(
        f"""
        SELECT COLUMN_NAME AS name
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = '{current_db}' AND TABLE_NAME = 'user'
        """
    )
    existing_user_columns = {str(item.get("name") or "").strip() for item in user_columns}
    user_missing_columns = {
        "registration_source": "VARCHAR(20) NOT NULL DEFAULT 'admin'",
        "invite_code_id": "BIGINT NULL",
        "allow_private_ai_override": "TINYINT(1) NOT NULL DEFAULT 0",
        "points_balance": "INT NOT NULL DEFAULT 0",
        "total_points_spent": "INT NOT NULL DEFAULT 0",
        "total_points_recharged": "INT NOT NULL DEFAULT 0",
        "completed_recharge_count": "INT NOT NULL DEFAULT 0",
    }
    for column, definition in user_missing_columns.items():
        if column not in existing_user_columns:
            await connection.execute_script(f"ALTER TABLE `user` ADD COLUMN `{column}` {definition};")

    video_task_columns = await connection.execute_query_dict(
        f"""
        SELECT COLUMN_NAME AS name
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = '{current_db}' AND TABLE_NAME = 'video_task'
        """
    )
    existing_video_task_columns = {str(item.get("name") or "").strip() for item in video_task_columns}
    video_task_missing_columns = {
        "points_cost": "INT NOT NULL DEFAULT 0",
        "points_charge_token": "VARCHAR(64) NULL",
        "points_refunded": "TINYINT(1) NOT NULL DEFAULT 0",
        "points_refunded_at": "DATETIME NULL",
        "remote_video_url": "VARCHAR(500) NULL",
        "cos_video_url": "VARCHAR(500) NULL",
    }
    for column, definition in video_task_missing_columns.items():
        if column not in existing_video_task_columns:
            await connection.execute_script(f"ALTER TABLE `video_task` ADD COLUMN `{column}` {definition};")

    ai_provider_tables = await connection.execute_query_dict(
        f"""
        SELECT TABLE_NAME AS name
        FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = '{current_db}' AND TABLE_NAME = 'ai_provider'
        """
    )
    if not ai_provider_tables:
        await connection.execute_script(
            """
            CREATE TABLE `ai_provider` (
              `id` BIGINT NOT NULL AUTO_INCREMENT,
              `name` VARCHAR(80) NOT NULL,
              `protocol` VARCHAR(40) NOT NULL DEFAULT 'openai_compatible',
              `base_url` VARCHAR(255) NOT NULL,
              `api_key` VARCHAR(255) NOT NULL DEFAULT '',
              `is_enabled` TINYINT(1) NOT NULL DEFAULT 1,
              `priority` INT NOT NULL DEFAULT 10,
              `notes` VARCHAR(255) NULL,
              `last_sync_at` DATETIME NULL,
              `last_test_status` VARCHAR(20) NOT NULL DEFAULT '',
              `last_error` TEXT NULL,
              `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
              `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
              PRIMARY KEY (`id`),
              KEY `idx_ai_provider_base_url` (`base_url`),
              KEY `idx_ai_provider_is_enabled` (`is_enabled`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )

    ai_discovered_tables = await connection.execute_query_dict(
        f"""
        SELECT TABLE_NAME AS name
        FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = '{current_db}' AND TABLE_NAME = 'ai_provider_discovered_model'
        """
    )
    if not ai_discovered_tables:
        await connection.execute_script(
            """
            CREATE TABLE `ai_provider_discovered_model` (
              `id` BIGINT NOT NULL AUTO_INCREMENT,
              `provider_id` BIGINT NOT NULL,
              `remote_model_id` VARCHAR(160) NOT NULL,
              `service_type` VARCHAR(20) NOT NULL DEFAULT 'llm',
              `owned_by` VARCHAR(120) NULL,
              `suggested_display_name` VARCHAR(180) NULL,
              `admin_display_name` VARCHAR(180) NULL,
              `test_status` VARCHAR(20) NOT NULL DEFAULT '',
              `test_message` VARCHAR(255) NULL,
              `test_response` TEXT NULL,
              `tested_at` DATETIME NULL,
              `is_selected` TINYINT(1) NOT NULL DEFAULT 0,
              `is_added_to_pool` TINYINT(1) NOT NULL DEFAULT 0,
              `model_catalog_id` BIGINT NULL,
              `raw_payload` JSON NULL,
              `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
              `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
              PRIMARY KEY (`id`),
              UNIQUE KEY `uid_ai_provider_discovered_model` (`provider_id`, `remote_model_id`, `service_type`),
              KEY `idx_ai_provider_discovered_provider_id` (`provider_id`),
              KEY `idx_ai_provider_discovered_service_type` (`service_type`),
              KEY `idx_ai_provider_discovered_test_status` (`test_status`),
              KEY `idx_ai_provider_discovered_pool` (`is_added_to_pool`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )

    ai_model_columns = await connection.execute_query_dict(
        f"""
        SELECT COLUMN_NAME AS name
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = '{current_db}' AND TABLE_NAME = 'ai_model_catalog'
        """
    )
    existing_ai_model_columns = {str(item.get("name") or "").strip() for item in ai_model_columns}
    ai_model_missing_columns = {
        "provider_id": "BIGINT NULL",
        "is_visible": "TINYINT(1) NOT NULL DEFAULT 1",
        "test_status": "VARCHAR(20) NOT NULL DEFAULT ''",
        "test_message": "VARCHAR(255) NULL",
        "tested_at": "DATETIME NULL",
    }
    for column, definition in ai_model_missing_columns.items():
        if column not in existing_ai_model_columns:
            await connection.execute_script(f"ALTER TABLE `ai_model_catalog` ADD COLUMN `{column}` {definition};")

    invite_code_tables = await connection.execute_query_dict(
        f"""
        SELECT TABLE_NAME AS name
        FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = '{current_db}' AND TABLE_NAME = 'invite_code'
        """
    )
    if not invite_code_tables:
        await connection.execute_script(
            """
            CREATE TABLE `invite_code` (
              `id` BIGINT NOT NULL AUTO_INCREMENT,
              `code` VARCHAR(64) NOT NULL,
              `remark` VARCHAR(255) NULL,
              `max_uses` INT NOT NULL DEFAULT 1,
              `used_count` INT NOT NULL DEFAULT 0,
              `is_active` TINYINT(1) NOT NULL DEFAULT 1,
              `expires_at` DATETIME NULL,
              `created_by_user_id` BIGINT NULL,
              `owner_user_id` BIGINT NULL,
              `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
              `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
              PRIMARY KEY (`id`),
              UNIQUE KEY `uid_invite_code_code` (`code`),
              KEY `idx_invite_code_is_active` (`is_active`),
              KEY `idx_invite_code_owner_user_id` (`owner_user_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
    else:
        invite_code_columns = await connection.execute_query_dict(
            f"""
            SELECT COLUMN_NAME AS name
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = '{current_db}' AND TABLE_NAME = 'invite_code'
            """
        )
        existing_invite_code_columns = {str(item.get("name") or "").strip() for item in invite_code_columns}
        if "owner_user_id" not in existing_invite_code_columns:
            await connection.execute_script("ALTER TABLE `invite_code` ADD COLUMN `owner_user_id` BIGINT NULL;")

    point_ledger_tables = await connection.execute_query_dict(
        f"""
        SELECT TABLE_NAME AS name
        FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = '{current_db}' AND TABLE_NAME = 'point_ledger'
        """
    )
    if not point_ledger_tables:
        await connection.execute_script(
            """
            CREATE TABLE `point_ledger` (
              `id` BIGINT NOT NULL AUTO_INCREMENT,
              `user_id` BIGINT NOT NULL,
              `change_amount` INT NOT NULL,
              `balance_after` INT NOT NULL,
              `direction` VARCHAR(16) NOT NULL,
              `transaction_type` VARCHAR(40) NOT NULL,
              `title` VARCHAR(80) NOT NULL,
              `remark` VARCHAR(255) NULL,
              `related_user_id` BIGINT NULL,
              `invite_code_id` BIGINT NULL,
              `recharge_order_id` BIGINT NULL,
              `task_id` BIGINT NULL,
              `operator_user_id` BIGINT NULL,
              `unique_key` VARCHAR(120) NULL,
              `meta` JSON NULL,
              `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
              `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
              PRIMARY KEY (`id`),
              UNIQUE KEY `uid_point_ledger_unique_key` (`unique_key`),
              KEY `idx_point_ledger_user_id` (`user_id`),
              KEY `idx_point_ledger_transaction_type` (`transaction_type`),
              KEY `idx_point_ledger_task_id` (`task_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )

    recharge_order_tables = await connection.execute_query_dict(
        f"""
        SELECT TABLE_NAME AS name
        FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = '{current_db}' AND TABLE_NAME = 'recharge_order'
        """
    )
    if not recharge_order_tables:
        await connection.execute_script(
            """
            CREATE TABLE `recharge_order` (
              `id` BIGINT NOT NULL AUTO_INCREMENT,
              `order_no` VARCHAR(40) NOT NULL,
              `user_id` BIGINT NOT NULL,
              `package_code` VARCHAR(40) NOT NULL,
              `package_name` VARCHAR(80) NOT NULL,
              `amount_fen` INT NOT NULL,
              `points_amount` INT NOT NULL,
              `pay_method` VARCHAR(20) NOT NULL,
              `status` VARCHAR(20) NOT NULL DEFAULT 'pending',
              `source` VARCHAR(20) NOT NULL DEFAULT 'app',
              `is_new_user_offer` TINYINT(1) NOT NULL DEFAULT 0,
              `paid_at` DATETIME NULL,
              `operator_user_id` BIGINT NULL,
              `remark` VARCHAR(255) NULL,
              `meta` JSON NULL,
              `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
              `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
              PRIMARY KEY (`id`),
              UNIQUE KEY `uid_recharge_order_order_no` (`order_no`),
              KEY `idx_recharge_order_user_id` (`user_id`),
              KEY `idx_recharge_order_status` (`status`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )

    wechat_identity_tables = await connection.execute_query_dict(
        f"""
        SELECT TABLE_NAME AS name
        FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = '{current_db}' AND TABLE_NAME = 'wechat_identity'
        """
    )
    if not wechat_identity_tables:
        await connection.execute_script(
            """
            CREATE TABLE `wechat_identity` (
              `id` BIGINT NOT NULL AUTO_INCREMENT,
              `openid` VARCHAR(128) NOT NULL,
              `unionid` VARCHAR(128) NULL,
              `user_id` BIGINT NULL,
              `session_key` VARCHAR(255) NOT NULL DEFAULT '',
              `profile` JSON NULL,
              `last_login_at` DATETIME(6) NULL,
              `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
              `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
              PRIMARY KEY (`id`),
              UNIQUE KEY `uid_wechat_identity_openid` (`openid`),
              KEY `idx_wechat_identity_user_id` (`user_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )


async def init_roles():
    admin_role = await Role.filter(name="Admin").first()
    if not admin_role:
        admin_role = await Role.create(name="Admin", desc="Administrator")

    user_role = await Role.filter(name="User").first()
    if not user_role:
        user_role = await Role.create(name="User", desc="Regular user")

    all_apis = await Api.all()
    admin_api_ids = set(await admin_role.apis.all().values_list("id", flat=True))
    missing_admin_apis = [api for api in all_apis if api.id not in admin_api_ids]
    if missing_admin_apis:
        await admin_role.apis.add(*missing_admin_apis)

    all_menus = await Menu.all()
    admin_menu_ids = set(await admin_role.menus.all().values_list("id", flat=True))
    missing_admin_menus = [menu for menu in all_menus if menu.id not in admin_menu_ids]
    if missing_admin_menus:
        await admin_role.menus.add(*missing_admin_menus)

    if not await user_role.menus.all().exists():
        await user_role.menus.add(*all_menus)

    if not await user_role.apis.all().exists():
        basic_apis = await Api.filter(Q(method__in=["GET"]) | Q(tags__icontains="base"))
        if basic_apis:
            await user_role.apis.add(*basic_apis)


async def init_data():
    await init_db()
    await init_superuser()
    await init_menus()
    await init_apis()
    await init_roles()
