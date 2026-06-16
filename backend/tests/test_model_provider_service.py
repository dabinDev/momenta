import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class ModelProviderServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_sync_provider_models_classifies_all_supported_service_types(self):
        from app.services.model_provider import ModelProviderService

        service = ModelProviderService()
        provider = SimpleNamespace(
            id=7,
            name="OpenAI Compatible",
            base_url="https://provider.example",
            api_key="secret",
            protocol="openai_compatible",
            last_sync_at=None,
            last_error="",
            save=AsyncMock(),
        )
        created_rows = []

        async def fake_upsert(*, provider_obj, item):
            created_rows.append((provider_obj.id, item))
            return SimpleNamespace(**item, id=len(created_rows), to_dict=AsyncMock(return_value=item))

        with (
            patch.object(service, "get_provider", new=AsyncMock(return_value=provider)),
            patch.object(
                service,
                "_fetch_remote_models",
                new=AsyncMock(
                    return_value=[
                        {"id": "gpt-4.1-mini", "supported_endpoint_types": ["chat"]},
                        {"id": "gpt-image-1", "supported_endpoint_types": ["images"]},
                        {"id": "whisper-1", "supported_endpoint_types": ["audio/transcriptions"]},
                        {"id": "veo3.1-fast", "supported_endpoint_types": ["video"]},
                    ]
                ),
            ),
            patch.object(service, "_upsert_provider_catalog_entry", new=AsyncMock(side_effect=fake_upsert)),
            patch("app.services.model_provider.AIModelCatalog.filter") as filter_mock,
        ):
            filter_mock.return_value.exclude.return_value.update = AsyncMock()
            result = await service.sync_provider_models(provider_id=7)

        self.assertEqual({"llm", "image", "speech", "video"}, {item["service_type"] for item in result})
        self.assertTrue(all(provider_id == 7 for provider_id, _ in created_rows))
        provider.save.assert_awaited_once()

    async def test_save_visible_models_updates_selected_rows_only(self):
        from app.services.model_provider import ModelProviderService

        service = ModelProviderService()
        query = MagicMock()
        query.update = AsyncMock()
        selected_query = MagicMock()
        selected_query.update = AsyncMock()

        with patch("app.services.model_provider.AIModelCatalog.filter", side_effect=[query, selected_query]):
            result = await service.save_visible_models(provider_id=7, model_ids=[2, 3, 3])

        query.update.assert_awaited_once_with(is_visible=False)
        selected_query.update.assert_awaited_once_with(is_visible=True)
        self.assertEqual(result["selected_model_ids"], [2, 3])

    async def test_upsert_provider_keeps_existing_secret_when_update_key_is_blank(self):
        from app.services.model_provider import ModelProviderService

        service = ModelProviderService()
        provider = SimpleNamespace(
            id=7,
            name="Existing",
            base_url="https://old.example",
            api_key="old-secret",
            protocol="openai_compatible",
            is_enabled=True,
            priority=10,
            notes=None,
            update_from_dict=MagicMock(),
            save=AsyncMock(),
            to_dict=AsyncMock(
                return_value={
                    "id": 7,
                    "name": "Updated",
                    "base_url": "https://new.example",
                    "api_key": "old-secret",
                    "protocol": "openai_compatible",
                    "is_enabled": True,
                    "priority": 10,
                    "notes": None,
                }
            ),
        )

        with (
            patch.object(service, "get_provider", new=AsyncMock(return_value=provider)),
            patch("app.services.model_provider.AIModelCatalog.filter") as filter_mock,
        ):
            filter_mock.return_value.count = AsyncMock(return_value=0)
            await service.upsert_provider(
                provider_id=7,
                name="Updated",
                base_url="https://new.example",
                api_key="",
            )

        payload = provider.update_from_dict.call_args.args[0]
        self.assertEqual(payload["api_key"], "old-secret")

    async def test_upsert_provider_response_masks_secret(self):
        from app.services.model_provider import ModelProviderService

        service = ModelProviderService()
        provider = SimpleNamespace(
            id=7,
            update_from_dict=MagicMock(),
            save=AsyncMock(),
            to_dict=AsyncMock(
                return_value={
                    "id": 7,
                    "name": "Provider",
                    "base_url": "https://provider.example",
                    "api_key": "sk-secret-value",
                    "protocol": "openai_compatible",
                    "is_enabled": True,
                    "priority": 10,
                    "notes": None,
                }
            ),
        )

        with (
            patch.object(service, "get_provider", new=AsyncMock(return_value=provider)),
            patch("app.services.model_provider.AIModelCatalog.filter") as filter_mock,
        ):
            filter_mock.return_value.count = AsyncMock(return_value=0)
            result = await service.upsert_provider(
                provider_id=7,
                name="Provider",
                base_url="https://provider.example",
                api_key="sk-secret-value",
            )

        self.assertEqual(result["api_key"], "sk-s...alue")
        self.assertTrue(result["has_api_key"])

    async def test_model_probe_requires_model_to_exist_for_catalog_only_services(self):
        import httpx

        from app.services.model_provider import ModelProviderError, ModelProviderService

        class FakeClient:
            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc, tb):
                return None

            async def get(self, *args, **kwargs):
                return httpx.Response(
                    200,
                    json={"data": [{"id": "other-video-model"}]},
                    request=httpx.Request("GET", "https://provider.example/v1/models"),
                )

        service = ModelProviderService()
        provider = SimpleNamespace(base_url="https://provider.example", api_key="secret")
        row = SimpleNamespace(service_type="video", model_id="veo3.1-fast")

        with patch("app.services.model_provider.httpx.AsyncClient", return_value=FakeClient()):
            with self.assertRaises(ModelProviderError):
                await service._call_model_probe(provider=provider, row=row)

    async def test_apply_provider_model_writes_provider_endpoint_to_global_config(self):
        from app.services.model_provider import ModelProviderService

        service = ModelProviderService()
        provider = SimpleNamespace(id=7, base_url="https://provider.example", api_key="secret")
        row = SimpleNamespace(
            id=3,
            provider_id=7,
            service_type="image",
            model_id="gpt-image-1",
            is_visible=True,
        )
        config = SimpleNamespace(save=AsyncMock())

        with (
            patch.object(service, "get_provider", new=AsyncMock(return_value=provider)),
            patch.object(service, "get_catalog_row", new=AsyncMock(return_value=row)),
            patch("app.services.model_provider.get_or_create_global_ai_config", new=AsyncMock(return_value=config)),
        ):
            result = await service.apply_provider_model(model_catalog_id=3)

        self.assertEqual(config.image_base_url, "https://provider.example")
        self.assertEqual(config.image_api_key, "secret")
        self.assertEqual(config.image_model, "gpt-image-1")
        config.save.assert_awaited_once()
        self.assertEqual(result["service_type"], "image")


if __name__ == "__main__":
    unittest.main()
