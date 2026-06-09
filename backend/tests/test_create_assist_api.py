import json
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi import HTTPException

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def read_payload(response):
    return json.loads(response.body.decode("utf-8"))


class CreateAssistApiTests(unittest.IsolatedAsyncioTestCase):
    async def test_create_copy_calls_business_gateway_and_records_history(self):
        from app.api.tasks import CTX_USER_ID
        from app.api.tasks import create_copy
        from app.schemas.video_task import CopyCreateIn

        token = CTX_USER_ID.set(42)
        with (
            patch(
                "app.api.tasks.business_gateway_service.create_copy",
                new=AsyncMock(return_value={"text": "generated copy", "template_key": "sales"}),
            ) as create_copy_mock,
            patch(
                "app.api.tasks.task_controller.create_task",
                new=AsyncMock(return_value=None),
            ) as create_history_mock,
        ):
            try:
                response = await create_copy(CopyCreateIn(text="tea cup", template_key="sales"))
            finally:
                CTX_USER_ID.reset(token)

        create_copy_mock.assert_awaited_once_with(
            user_id=42,
            text="tea cup",
            template_key="sales",
        )
        create_history_mock.assert_awaited_once()
        history_kwargs = create_history_mock.await_args.kwargs
        self.assertEqual(history_kwargs["user_id"], 42)
        self.assertEqual(history_kwargs["task_type"], "copywriting")
        self.assertEqual(history_kwargs["input_text"], "tea cup")
        self.assertEqual(history_kwargs["prompt"], "generated copy")
        self.assertEqual(history_kwargs["provider_payload"]["data"]["status"], "completed")

        payload = read_payload(response)
        self.assertEqual(payload["data"]["text"], "generated copy")
        self.assertEqual(payload["data"]["template_key"], "sales")

    async def test_create_copy_does_not_reserve_points(self):
        from app.api.tasks import CTX_USER_ID
        from app.api.tasks import create_copy
        from app.schemas.video_task import CopyCreateIn

        token = CTX_USER_ID.set(42)
        with (
            patch(
                "app.api.tasks.business_gateway_service.create_copy",
                new=AsyncMock(return_value={"text": "generated copy"}),
            ),
            patch(
                "app.api.tasks.task_controller.create_task",
                new=AsyncMock(return_value=None),
            ),
            patch(
                "app.api.tasks.points_controller.reserve_image_generation_points",
                new=AsyncMock(),
            ) as reserve_image_mock,
        ):
            try:
                await create_copy(CopyCreateIn(text="tea cup", template_key="sales"))
            finally:
                CTX_USER_ID.reset(token)

        reserve_image_mock.assert_not_awaited()

    async def test_generate_image_requires_prompt_or_images(self):
        from app.api.tasks import CTX_USER_ID
        from app.api.tasks import generate_image
        from app.schemas.video_task import ImageGenerateIn

        token = CTX_USER_ID.set(42)
        try:
            with self.assertRaises(HTTPException) as context:
                await generate_image(ImageGenerateIn(prompt="", images=[]))
        finally:
            CTX_USER_ID.reset(token)

        self.assertEqual(context.exception.status_code, 400)

    async def test_generate_image_returns_gateway_payload_and_records_history(self):
        from app.api.tasks import CTX_USER_ID
        from app.api.tasks import generate_image
        from app.schemas.video_task import ImageGenerateIn

        payload = {
            "image_url": "https://example.com/generated.png",
            "images": ["https://example.com/generated.png"],
        }
        token = CTX_USER_ID.set(42)
        with (
            patch(
                "app.api.tasks.business_gateway_service.generate_image",
                new=AsyncMock(return_value=payload),
            ) as generate_image_mock,
            patch(
                "app.api.tasks.task_controller.create_task",
                new=AsyncMock(return_value=None),
            ) as create_history_mock,
            patch(
                "app.api.tasks.points_controller.reserve_image_generation_points",
                new=AsyncMock(
                    return_value={
                        "charge_token": "image-token",
                        "points_cost": 1,
                        "points_balance": 9,
                        "ledger_id": 12,
                        "charged": True,
                    }
                ),
            ) as reserve_points_mock,
        ):
            try:
                response = await generate_image(
                    ImageGenerateIn(prompt="warm tea cup", images=["/media/reference.png"])
                )
            finally:
                CTX_USER_ID.reset(token)

        reserve_points_mock.assert_awaited_once_with(user_id=42, task_source="h5")
        generate_image_mock.assert_awaited_once_with(
            user_id=42,
            prompt="warm tea cup",
            images=["/media/reference.png"],
        )
        create_history_mock.assert_awaited_once()
        history_kwargs = create_history_mock.await_args.kwargs
        self.assertEqual(history_kwargs["user_id"], 42)
        self.assertEqual(history_kwargs["task_type"], "image_generation")
        self.assertEqual(history_kwargs["prompt"], "warm tea cup")
        self.assertEqual(history_kwargs["points_cost"], 1)
        self.assertEqual(history_kwargs["points_charge_token"], "image-token")
        self.assertEqual(history_kwargs["provider_payload"]["data"]["cover_image_url"], payload["image_url"])

        response_payload = read_payload(response)
        self.assertEqual(response_payload["data"]["image_url"], payload["image_url"])
        self.assertEqual(response_payload["data"]["points_cost"], 1)
        self.assertEqual(response_payload["data"]["points_balance"], 9)

    async def test_generate_image_refunds_points_when_gateway_fails(self):
        from app.api.tasks import CTX_USER_ID
        from app.api.tasks import generate_image
        from app.services.image_gateway import ImageGatewayError
        from app.schemas.video_task import ImageGenerateIn

        token = CTX_USER_ID.set(42)
        with (
            patch(
                "app.api.tasks.points_controller.reserve_image_generation_points",
                new=AsyncMock(
                    return_value={
                        "charge_token": "image-token",
                        "points_cost": 1,
                        "points_balance": 9,
                        "ledger_id": 12,
                        "charged": True,
                    }
                ),
            ),
            patch(
                "app.api.tasks.business_gateway_service.generate_image",
                new=AsyncMock(side_effect=ImageGatewayError("image failed")),
            ),
            patch(
                "app.api.tasks.points_controller.refund_image_generation_points",
                new=AsyncMock(),
            ) as refund_mock,
        ):
            try:
                with self.assertRaises(HTTPException) as context:
                    await generate_image(ImageGenerateIn(prompt="warm tea cup", images=[]))
            finally:
                CTX_USER_ID.reset(token)

        self.assertEqual(context.exception.status_code, 502)
        refund_mock.assert_awaited_once_with(
            user_id=42,
            charge_token="image-token",
        )

    async def test_list_tasks_passes_type_filter(self):
        from app.api.tasks import CTX_USER_ID
        from app.api.tasks import list_tasks

        token = CTX_USER_ID.set(42)
        with (
            patch(
                "app.api.tasks.task_controller.list_user_tasks",
                new=AsyncMock(return_value=(0, [])),
            ) as list_mock,
            patch(
                "app.api.tasks.task_controller.sync_tasks_for_list",
                new=AsyncMock(return_value=[]),
            ),
            patch("app.api.tasks.task_controller.schedule_tasks_for_list"),
        ):
            try:
                await list_tasks(page=2, limit=8, filter="completed", type="image")
            finally:
                CTX_USER_ID.reset(token)

        list_mock.assert_awaited_once_with(
            user_id=42,
            page=2,
            page_size=8,
            status="completed",
            creation_type="image",
        )


if __name__ == "__main__":
    unittest.main()
