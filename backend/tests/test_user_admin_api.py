import json
import sys
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.api.v1.users.users import get_user, list_user


class AwaitableQuery:
    def __init__(self, result):
        self.result = result

    def order_by(self, *args):
        return self

    def __await__(self):
        async def _resolve():
            return self.result

        return _resolve().__await__()


def read_payload(response):
    return json.loads(response.body.decode("utf-8"))


class UserAdminApiTests(unittest.IsolatedAsyncioTestCase):
    async def test_list_user_returns_wechat_source_and_binding_summary(self):
        first_user = SimpleNamespace(
            to_dict=AsyncMock(
                return_value={
                    "id": 1,
                    "username": "wx_user_1",
                    "alias": "微信用户一号",
                    "email": "wx1@example.com",
                    "phone": "13800000000",
                    "is_active": True,
                    "is_superuser": False,
                    "registration_source": "wechat_invite",
                    "invite_code_id": 5,
                    "points_balance": 12,
                    "total_points_spent": 3,
                    "total_points_recharged": 15,
                    "completed_recharge_count": 1,
                    "dept_id": 9,
                    "roles": [],
                    "last_login": "2026-05-25 10:00:00",
                }
            )
        )
        second_user = SimpleNamespace(
            to_dict=AsyncMock(
                return_value={
                    "id": 2,
                    "username": "admin_user",
                    "alias": "后台用户",
                    "email": "admin@example.com",
                    "phone": "",
                    "is_active": True,
                    "is_superuser": False,
                    "registration_source": "admin",
                    "invite_code_id": None,
                    "points_balance": 0,
                    "total_points_spent": 0,
                    "total_points_recharged": 0,
                    "completed_recharge_count": 0,
                    "dept_id": None,
                    "roles": [],
                    "last_login": None,
                }
            )
        )
        dept = SimpleNamespace(id=9, to_dict=AsyncMock(return_value={"id": 9, "name": "运营部"}))
        invite_code = SimpleNamespace(id=5, to_dict=AsyncMock(return_value={"id": 5, "code": "INV123"}))
        wechat_identity = SimpleNamespace(
            id=11,
            user_id=1,
            openid="wx-openid-1234567890",
            unionid="wx-union-0987654321",
            profile={"nickname": "赛隆微信用户"},
            last_login_at=datetime(2026, 5, 25, 12, 30, 0),
        )

        with (
            patch("app.api.v1.users.users.user_controller.list", new=AsyncMock(return_value=(2, [first_user, second_user]))),
            patch(
                "app.api.v1.users.users.dept_controller.model.filter",
                return_value=AwaitableQuery([dept]),
            ),
            patch(
                "app.api.v1.users.users.invite_code_controller.model.filter",
                return_value=AwaitableQuery([invite_code]),
            ),
            patch(
                "app.api.v1.users.users.WechatIdentity.filter",
                return_value=AwaitableQuery([wechat_identity]),
            ),
        ):
            response = await list_user(page=1, page_size=10, username="", email="", dept_id=None)

        payload = read_payload(response)
        self.assertEqual(payload["total"], 2)

        first_row = payload["data"][0]
        self.assertEqual(first_row["registration_source_label"], "微信邀请注册")
        self.assertTrue(first_row["is_wechat_user"])
        self.assertTrue(first_row["wechat_bound"])
        self.assertEqual(first_row["dept"]["name"], "运营部")
        self.assertEqual(first_row["invite_code"]["code"], "INV123")
        self.assertEqual(first_row["wechat_identity"]["profile_nickname"], "赛隆微信用户")
        self.assertTrue(first_row["wechat_identity"]["openid_masked"])

        second_row = payload["data"][1]
        self.assertEqual(second_row["registration_source_label"], "后台创建")
        self.assertFalse(second_row["is_wechat_user"])
        self.assertFalse(second_row["wechat_bound"])
        self.assertEqual(second_row["wechat_identity"], {})

    async def test_get_user_returns_wechat_summary_fields(self):
        user_obj = SimpleNamespace(
            to_dict=AsyncMock(
                return_value={
                    "id": 3,
                    "username": "legacy_user",
                    "alias": "普通用户",
                    "email": "legacy@example.com",
                    "phone": "13900000000",
                    "is_active": True,
                    "is_superuser": False,
                    "registration_source": "register",
                    "invite_code_id": None,
                    "points_balance": 0,
                    "total_points_spent": 0,
                    "total_points_recharged": 0,
                    "completed_recharge_count": 0,
                    "dept_id": 4,
                    "roles": [],
                    "last_login": None,
                }
            )
        )
        dept = SimpleNamespace(id=4, to_dict=AsyncMock(return_value={"id": 4, "name": "内容部"}))
        wechat_identity = SimpleNamespace(
            id=18,
            user_id=3,
            openid="mini-openid-12345",
            unionid=None,
            profile={},
            last_login_at=None,
        )

        with (
            patch("app.api.v1.users.users.user_controller.get", new=AsyncMock(return_value=user_obj)),
            patch(
                "app.api.v1.users.users.dept_controller.model.filter",
                return_value=AwaitableQuery([dept]),
            ),
            patch(
                "app.api.v1.users.users.WechatIdentity.filter",
                return_value=AwaitableQuery([wechat_identity]),
            ),
        ):
            response = await get_user(user_id=3)

        payload = read_payload(response)
        data = payload["data"]
        self.assertEqual(data["registration_source_label"], "普通注册")
        self.assertTrue(data["wechat_bound"])
        self.assertEqual(data["dept"]["name"], "内容部")
        self.assertTrue(data["wechat_identity"]["openid_masked"])


if __name__ == "__main__":
    unittest.main()
