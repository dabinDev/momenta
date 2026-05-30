import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi.exceptions import HTTPException

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.controllers.user import UserController
from app.controllers.wechat_auth import WechatAuthController
from app.schemas.users import RegisterRequest
from app.schemas.wechat_auth import WechatLoginRequest, WechatPhoneBindRequest


class WechatAuthControllerTests(unittest.IsolatedAsyncioTestCase):
    async def test_login_with_code_authenticates_existing_user_from_wechat_openid(self):
        controller = WechatAuthController()
        identity = SimpleNamespace(
            user_id=12,
            session_key="old-session-key",
            unionid=None,
            profile={},
            last_login_at=None,
            save=AsyncMock(),
        )
        user = SimpleNamespace(
            id=12,
            username="wx_bound_user",
            is_superuser=False,
            to_dict=AsyncMock(return_value={"id": 12, "username": "wx_bound_user"}),
        )

        with (
            patch.object(
                controller,
                "_exchange_code_for_session",
                new=AsyncMock(
                    return_value={
                        "openid": "wx-openid-001",
                        "session_key": "fresh-session-key",
                        "unionid": "wx-union-001",
                    }
                ),
            ),
            patch("app.controllers.wechat_auth.WechatIdentity.filter") as identity_filter_mock,
            patch("app.controllers.wechat_auth.User.filter") as user_filter_mock,
            patch.object(controller, "_create_user_token", return_value="jwt-token"),
        ):
            identity_filter_mock.return_value.first = AsyncMock(return_value=identity)
            user_filter_mock.return_value.first = AsyncMock(return_value=user)

            data = await controller.login_with_code(
                code="wx-code-existing",
                profile={"nickname": "老用户"},
                invite_code=None,
            )

        self.assertEqual(data["status"], "authenticated")
        self.assertEqual(data["access_token"], "jwt-token")
        self.assertEqual(data["user"]["username"], "wx_bound_user")
        self.assertEqual(identity.session_key, "fresh-session-key")
        self.assertEqual(identity.unionid, "wx-union-001")
        self.assertEqual(identity.profile, {"nickname": "老用户"})
        identity.save.assert_awaited()

    async def test_login_with_code_auto_registers_when_invite_code_exists(self):
        controller = WechatAuthController()
        invite_user = SimpleNamespace(
            id=18,
            username="wx_A1B2C3",
            is_superuser=False,
            to_dict=AsyncMock(return_value={"id": 18, "username": "wx_A1B2C3"}),
        )

        with (
            patch.object(
                controller,
                "_exchange_code_for_session",
                new=AsyncMock(
                    return_value={
                        "openid": "mock-openid-wx-code-1",
                        "session_key": "session-key-1",
                        "unionid": None,
                    }
                ),
            ),
            patch("app.controllers.wechat_auth.WechatIdentity.filter") as filter_mock,
            patch.object(controller, "_activate_new_user_by_invite", new=AsyncMock(return_value=invite_user)) as activate_mock,
            patch.object(controller, "_create_user_token", return_value="jwt-token"),
        ):
            filter_mock.return_value.first = AsyncMock(return_value=None)

            data = await controller.login_with_code(
                code="wx-code-1",
                profile={"nickname": "新用户"},
                invite_code="INV123",
            )

        self.assertEqual(data["status"], "authenticated")
        self.assertEqual(data["access_token"], "jwt-token")
        self.assertEqual(data["user"]["username"], "wx_A1B2C3")
        activate_mock.assert_awaited_once_with(
            openid="mock-openid-wx-code-1",
            unionid=None,
            session_key="session-key-1",
            invite_code="INV123",
            profile={"nickname": "新用户"},
            alias=None,
            phone=None,
        )

    def test_wechat_login_request_accepts_invite_code(self):
        payload = WechatLoginRequest(code="wx-code-2", invite_code="INV999")
        self.assertEqual(payload.invite_code, "INV999")

    def test_wechat_phone_bind_request_accepts_authorization_code(self):
        payload = WechatPhoneBindRequest(
            session_token="session-3",
            code="phone-code-1",
        )
        self.assertEqual(payload.code, "phone-code-1")
        self.assertIsNone(payload.phone_number)

    async def test_activate_new_user_by_invite_uses_valid_email_domain(self):
        controller = WechatAuthController()
        created_user = SimpleNamespace(id=25, username="wx_D3E4F5")

        with (
            patch.object(controller, "_generate_wechat_username", new=AsyncMock(return_value="wx_D3E4F5")),
            patch.object(controller, "_bind_identity_to_user", new=AsyncMock()) as bind_mock,
            patch(
                "app.controllers.wechat_auth.user_controller.register_user_with_invite",
                new=AsyncMock(return_value=(created_user, {})),
            ) as register_mock,
        ):
            result = await controller._activate_new_user_by_invite(
                openid="mock-openid-ABCDEF",
                unionid="union-abc",
                session_key="session-abc",
                invite_code="INV888",
                profile={"nickname": "微信新用户"},
                alias=None,
                phone=None,
            )

        self.assertIs(result, created_user)
        register_mock.assert_awaited_once()
        user_input = register_mock.await_args.kwargs["user_input"]
        self.assertEqual(user_input.email, "wechat_abcdef@cylonai.cn")
        self.assertEqual(user_input.alias, "微信新用户")
        bind_mock.assert_awaited_once_with(
            openid="mock-openid-ABCDEF",
            unionid="union-abc",
            session_key="session-abc",
            user_id=25,
            profile={"nickname": "微信新用户"},
        )

    async def test_activate_by_invite_allows_missing_invite_code_without_reward_binding(self):
        controller = WechatAuthController()
        created_user = SimpleNamespace(id=31, username="wx_NOINVITE", save=AsyncMock())

        with (
            patch.object(controller, "_generate_wechat_username", new=AsyncMock(return_value="wx_NOINVITE")),
            patch.object(controller, "_bind_identity_to_user", new=AsyncMock()) as bind_mock,
            patch(
                "app.controllers.wechat_auth.user_controller.register_user_without_invite",
                new=AsyncMock(return_value=(created_user, {})),
            ) as register_without_invite_mock,
            patch(
                "app.controllers.wechat_auth.user_controller.register_user_with_invite",
                new=AsyncMock(),
            ) as register_with_invite_mock,
        ):
            result = await controller._activate_new_user_by_invite(
                openid="mock-openid-noinvite",
                unionid=None,
                session_key="session-noinvite",
                invite_code="",
                profile={},
                alias="微信用户",
                phone="13800000000",
            )

        self.assertIs(result, created_user)
        register_without_invite_mock.assert_awaited_once()
        register_with_invite_mock.assert_not_awaited()
        user_input = register_without_invite_mock.await_args.kwargs["user_input"]
        self.assertEqual(user_input.alias, "微信用户")
        self.assertEqual(user_input.phone, "13800000000")
        bind_mock.assert_awaited_once_with(
            openid="mock-openid-noinvite",
            unionid=None,
            session_key="session-noinvite",
            user_id=31,
            profile={},
        )

    async def test_activate_by_invite_falls_back_to_quick_registration_when_invite_is_invalid(self):
        controller = WechatAuthController()
        created_user = SimpleNamespace(id=32, username="wx_BADINVITE")

        with (
            patch.object(controller, "_generate_wechat_username", new=AsyncMock(return_value="wx_BADINVITE")),
            patch.object(controller, "_bind_identity_to_user", new=AsyncMock()) as bind_mock,
            patch(
                "app.controllers.wechat_auth.user_controller.register_user_with_invite",
                new=AsyncMock(side_effect=HTTPException(status_code=400, detail="invalid invite")),
            ) as register_with_invite_mock,
            patch(
                "app.controllers.wechat_auth.user_controller.register_user_without_invite",
                new=AsyncMock(return_value=(created_user, {})),
            ) as register_without_invite_mock,
        ):
            result = await controller._activate_new_user_by_invite(
                openid="mock-openid-invalid-invite",
                unionid=None,
                session_key="session-invalid-invite",
                invite_code="BAD999",
                profile={},
                alias="微信用户",
                phone="13800000000",
            )

        self.assertIs(result, created_user)
        register_with_invite_mock.assert_awaited_once()
        register_without_invite_mock.assert_awaited_once()
        self.assertEqual(
            register_without_invite_mock.await_args.kwargs["registration_source"],
            "wechat_quick",
        )
        bind_mock.assert_awaited_once_with(
            openid="mock-openid-invalid-invite",
            unionid=None,
            session_key="session-invalid-invite",
            user_id=32,
            profile={},
        )

    async def test_update_session_phone_stores_authorized_phone_number(self):
        controller = WechatAuthController()
        identity = SimpleNamespace(
            user_id=12,
            profile={},
            session_key="mock-session-key",
            last_login_at=None,
            save=AsyncMock(),
        )
        user = SimpleNamespace(
            id=12,
            phone="",
            save=AsyncMock(),
            to_dict=AsyncMock(return_value={"id": 12, "username": "wx_user", "phone": "13800000000"}),
        )

        with (
            patch.object(controller, "_decode_session_token", return_value={"openid": "mock-openid-phone", "profile": {"nickname": "微信用户"}}),
            patch("app.controllers.wechat_auth.WechatIdentity.filter") as filter_mock,
            patch("app.controllers.wechat_auth.User.filter") as user_filter_mock,
        ):
            filter_mock.return_value.first = AsyncMock(return_value=identity)
            user_filter_mock.return_value.first = AsyncMock(return_value=user)

            data = await controller.update_session_phone(
                session_token="session-1",
                phone_number="13800000000",
            )

        self.assertEqual(data["status"], "phone_bound")
        self.assertEqual(data["phone_number"], "13800000000")
        self.assertEqual(user.phone, "13800000000")
        user.save.assert_awaited()
        identity.save.assert_awaited()

    async def test_update_session_phone_uses_wechat_authorization_code_when_available(self):
        controller = WechatAuthController()
        identity = SimpleNamespace(
            user_id=15,
            profile={},
            session_key="mock-session-key",
            last_login_at=None,
            save=AsyncMock(),
        )
        user = SimpleNamespace(
            id=15,
            phone="",
            save=AsyncMock(),
            to_dict=AsyncMock(return_value={"id": 15, "username": "wx_phone", "phone": "13911112222"}),
        )

        with (
            patch.object(
                controller,
                "_decode_session_token",
                return_value={"openid": "mock-openid-phone-code", "profile": {"nickname": "微信用户"}},
            ),
            patch.object(controller, "_resolve_phone_number", new=AsyncMock(return_value="13911112222")) as resolve_mock,
            patch("app.controllers.wechat_auth.WechatIdentity.filter") as filter_mock,
            patch("app.controllers.wechat_auth.User.filter") as user_filter_mock,
        ):
            filter_mock.return_value.first = AsyncMock(return_value=identity)
            user_filter_mock.return_value.first = AsyncMock(return_value=user)

            data = await controller.update_session_phone(
                session_token="session-3",
                code="phone-code-9",
                phone_number=None,
            )

        self.assertEqual(data["status"], "phone_bound")
        self.assertEqual(data["phone_number"], "13911112222")
        resolve_mock.assert_awaited_once_with(code="phone-code-9", phone_number=None)
        self.assertEqual(user.phone, "13911112222")
        user.save.assert_awaited()


class UserControllerRegistrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_register_user_delegates_to_shared_invite_registration_flow(self):
        controller = UserController()
        register_request = RegisterRequest(
            username="demo_user",
            email="demo@example.com",
            password="secret123",
            invite_code="INV456",
            alias="演示用户",
            phone="13800000000",
        )
        created_user = SimpleNamespace(id=7, username="demo_user", email="demo@example.com")
        reward_summary = {"personal_invite_code": {"id": 3, "code": "SELF123"}}

        with (
            patch.object(controller, "get_by_email_or_username", new=AsyncMock(return_value=(None, None))),
            patch.object(
                controller,
                "register_user_with_invite",
                new=AsyncMock(return_value=(created_user, reward_summary)),
            ) as register_mock,
        ):
            user_obj, summary = await controller.register_user(register_request)

        self.assertIs(user_obj, created_user)
        self.assertEqual(summary, reward_summary)
        register_mock.assert_awaited_once()
        kwargs = register_mock.await_args.kwargs
        self.assertEqual(kwargs["invite_code"], "INV456")
        self.assertEqual(kwargs["registration_source"], "invite")
        self.assertEqual(kwargs["user_input"].username, "demo_user")
        self.assertEqual(kwargs["user_input"].email, "demo@example.com")
        self.assertEqual(kwargs["user_input"].alias, "演示用户")

    async def test_register_user_allows_missing_invite_code_for_legacy_compat_flow(self):
        controller = UserController()
        register_request = RegisterRequest(
            username="legacy_user",
            email="legacy@example.com",
            password="secret123",
            invite_code=None,
            alias="legacy alias",
            phone="13900000000",
        )
        created_user = SimpleNamespace(id=8, username="legacy_user", email="legacy@example.com")
        reward_summary = {"personal_invite_code": {"id": 9, "code": "SELF999"}}

        with (
            patch.object(controller, "get_by_email_or_username", new=AsyncMock(return_value=(None, None))),
            patch.object(
                controller,
                "register_user_without_invite",
                new=AsyncMock(return_value=(created_user, reward_summary)),
            ) as register_mock,
        ):
            user_obj, summary = await controller.register_user(register_request)

        self.assertIs(user_obj, created_user)
        self.assertEqual(summary, reward_summary)
        register_mock.assert_awaited_once()
        kwargs = register_mock.await_args.kwargs
        self.assertEqual(kwargs["registration_source"], "register")
        self.assertEqual(kwargs["user_input"].username, "legacy_user")


if __name__ == "__main__":
    unittest.main()
