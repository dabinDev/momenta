import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class ModelProviderServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_fetch_provider_models_writes_discovered_rows_not_pool(self):
        from app.models.ai_model import AIProviderDiscoveredModel
        from app.services.model_provider import ModelProviderService

        service = ModelProviderService()
        provider = SimpleNamespace(
            id=7,
            name="KK test",
            base_url="https://provider.example",
            api_key="secret",
            protocol="openai_compatible",
            is_enabled=True,
            last_sync_at=None,
            last_error="",
            save=AsyncMock(),
        )
        discovered_rows = []

        async def fake_create(**payload):
            discovered_rows.append(payload)
            return SimpleNamespace(
                **payload,
                id=len(discovered_rows),
                to_dict=AsyncMock(return_value={**payload, "id": len(discovered_rows)}),
            )

        with (
            patch.object(service, "get_provider", new=AsyncMock(return_value=provider)),
            patch.object(
                service,
                "_fetch_remote_models",
                new=AsyncMock(
                    return_value=[
                        {"id": "gpt-5.4-mini", "object": "model", "owned_by": "mock"},
                        {"id": "gpt-image-1", "object": "model", "owned_by": "mock"},
                    ]
                ),
            ),
            patch.object(AIProviderDiscoveredModel, "filter") as discovered_filter,
            patch.object(AIProviderDiscoveredModel, "create", new=AsyncMock(side_effect=fake_create)),
            patch("app.services.model_provider.AIModelCatalog.create", new=AsyncMock()) as catalog_create,
        ):
            discovered_filter.return_value.first = AsyncMock(return_value=None)
            result = await service.fetch_provider_models(provider_id=7)

        self.assertEqual(["gpt-5.4-mini", "gpt-image-1"], [item["remote_model_id"] for item in result])
        self.assertEqual(["llm", "image"], [item["service_type"] for item in result])
        self.assertEqual(2, len(discovered_rows))
        catalog_create.assert_not_awaited()
        provider.save.assert_awaited_once()

    async def test_batch_test_discovered_models_records_success_and_failure(self):
        from app.services.model_provider import ModelProviderError, ModelProviderService

        service = ModelProviderService()
        provider = SimpleNamespace(id=7, base_url="https://provider.example", api_key="secret")
        ok = SimpleNamespace(
            id=1,
            provider_id=7,
            remote_model_id="gpt-5.4-mini",
            service_type="llm",
            test_status="",
            test_message=None,
            test_response=None,
            tested_at=None,
            save=AsyncMock(),
            to_dict=AsyncMock(
                return_value={
                    "id": 1,
                    "provider_id": 7,
                    "remote_model_id": "gpt-5.4-mini",
                    "service_type": "llm",
                }
            ),
        )
        bad = SimpleNamespace(
            id=2,
            provider_id=7,
            remote_model_id="bad-image",
            service_type="image",
            test_status="",
            test_message=None,
            test_response=None,
            tested_at=None,
            save=AsyncMock(),
            to_dict=AsyncMock(
                return_value={
                    "id": 2,
                    "provider_id": 7,
                    "remote_model_id": "bad-image",
                    "service_type": "image",
                }
            ),
        )

        async def fake_probe(*, provider, model_id, service_type):
            if model_id == "bad-image":
                raise ModelProviderError("provider returned 500")
            return "pong"

        query = MagicMock()
        query.order_by = AsyncMock(return_value=[ok, bad])

        with (
            patch.object(service, "get_provider", new=AsyncMock(return_value=provider)),
            patch.object(service, "_call_discovered_probe", new=AsyncMock(side_effect=fake_probe)),
            patch("app.services.model_provider.AIProviderDiscoveredModel.filter", return_value=query),
            patch("app.services.model_provider.AIModelCatalog.create", new=AsyncMock()) as catalog_create,
        ):
            result = await service.test_discovered_models(provider_id=7, discovered_model_ids=[1, 2])

        self.assertEqual({"gpt-5.4-mini": "success", "bad-image": "failed"}, {item["remote_model_id"]: item["test_status"] for item in result})
        self.assertTrue(all(isinstance(item["tested_at"], str) for item in result))
        self.assertEqual("provider returned 500", bad.test_message)
        self.assertEqual("provider returned 500", bad.test_response)
        ok.save.assert_awaited_once()
        bad.save.assert_awaited_once()
        catalog_create.assert_not_awaited()

    async def test_update_discovered_display_names_applies_admin_prefix(self):
        from app.services.model_provider import ModelProviderService

        service = ModelProviderService()
        provider = SimpleNamespace(id=7)
        first = SimpleNamespace(
            id=1,
            provider_id=7,
            remote_model_id="gpt-5.4-mini",
            service_type="llm",
            admin_display_name="gpt-5.4-mini",
            is_selected=False,
            save=AsyncMock(),
            to_dict=AsyncMock(
                return_value={
                    "id": 1,
                    "provider_id": 7,
                    "remote_model_id": "gpt-5.4-mini",
                    "service_type": "llm",
                }
            ),
        )
        second = SimpleNamespace(
            id=2,
            provider_id=7,
            remote_model_id="veo3-fast",
            service_type="video",
            admin_display_name="veo3-fast",
            is_selected=False,
            save=AsyncMock(),
            to_dict=AsyncMock(
                return_value={
                    "id": 2,
                    "provider_id": 7,
                    "remote_model_id": "veo3-fast",
                    "service_type": "video",
                }
            ),
        )
        query = MagicMock()
        query.order_by = AsyncMock(return_value=[first, second])

        with (
            patch.object(service, "get_provider", new=AsyncMock(return_value=provider)),
            patch("app.services.model_provider.AIProviderDiscoveredModel.filter", return_value=query),
        ):
            result = await service.update_discovered_display_names(
                provider_id=7,
                discovered_model_ids=[1, 2],
                prefix="KK-",
                suffix="-0.1折",
            )

        self.assertEqual(["KK-gpt-5.4-mini-0.1折", "KK-veo3-fast-0.1折"], [item["admin_display_name"] for item in result])
        self.assertTrue(first.is_selected)
        self.assertTrue(second.is_selected)
        first.save.assert_awaited_once()
        second.save.assert_awaited_once()

    async def test_add_discovered_models_to_pool_requires_successful_test(self):
        from app.services.model_provider import ModelProviderError, ModelProviderService

        service = ModelProviderService()
        provider = SimpleNamespace(id=7, name="KK", base_url="https://provider.example")
        ok = SimpleNamespace(
            id=1,
            provider_id=7,
            remote_model_id="gpt-5.4-mini",
            service_type="llm",
            owned_by="mock",
            admin_display_name="KK-gpt-5.4-mini",
            test_status="success",
            is_selected=True,
            is_added_to_pool=False,
            model_catalog_id=None,
            raw_payload={"id": "gpt-5.4-mini"},
            save=AsyncMock(),
            to_dict=AsyncMock(return_value={"id": 1, "provider_id": 7, "remote_model_id": "gpt-5.4-mini", "service_type": "llm"}),
        )
        failed = SimpleNamespace(
            id=2,
            provider_id=7,
            remote_model_id="bad-image",
            service_type="image",
            owned_by="mock",
            admin_display_name="KK-bad-image",
            test_status="failed",
            is_selected=True,
            is_added_to_pool=False,
            model_catalog_id=None,
            raw_payload={"id": "bad-image"},
            save=AsyncMock(),
            to_dict=AsyncMock(return_value={"id": 2, "provider_id": 7, "remote_model_id": "bad-image", "service_type": "image"}),
        )
        query = MagicMock()
        query.order_by = AsyncMock(return_value=[ok, failed])
        created_catalog = SimpleNamespace(
            id=88,
            provider_id=7,
            service_type="llm",
            model_id="gpt-5.4-mini",
            display_name="KK-gpt-5.4-mini",
            is_visible=True,
            is_active=True,
            to_dict=AsyncMock(return_value={"id": 88, "model_id": "gpt-5.4-mini", "display_name": "KK-gpt-5.4-mini"}),
        )

        async def fake_create(**payload):
            self.assertEqual("KK-gpt-5.4-mini", payload["display_name"])
            self.assertEqual("provider", payload["source_kind"])
            return created_catalog

        with (
            patch.object(service, "get_provider", new=AsyncMock(return_value=provider)),
            patch("app.services.model_provider.AIProviderDiscoveredModel.filter", return_value=query),
            patch("app.services.model_provider.AIModelCatalog.filter") as catalog_filter,
            patch("app.services.model_provider.AIModelCatalog.create", new=AsyncMock(side_effect=fake_create)) as create_mock,
        ):
            catalog_filter.return_value.first = AsyncMock(return_value=None)
            result = await service.add_discovered_models_to_pool(provider_id=7, discovered_model_ids=[1, 2])

        self.assertEqual([88], [item["id"] for item in result])
        self.assertEqual(88, ok.model_catalog_id)
        self.assertTrue(ok.is_added_to_pool)
        self.assertFalse(failed.is_added_to_pool)
        ok.save.assert_awaited_once()
        failed.save.assert_not_awaited()
        create_mock.assert_awaited_once()

        with (
            patch.object(service, "get_provider", new=AsyncMock(return_value=provider)),
            patch("app.services.model_provider.AIProviderDiscoveredModel.filter", return_value=query),
        ):
            query.order_by = AsyncMock(return_value=[failed])
            with self.assertRaises(ModelProviderError):
                await service.add_discovered_models_to_pool(provider_id=7, discovered_model_ids=[2])

    async def test_batch_test_pool_models_records_each_result(self):
        from app.services.model_provider import ModelProviderError, ModelProviderService

        service = ModelProviderService()
        provider = SimpleNamespace(id=7, base_url="https://provider.example", api_key="secret")
        ok = SimpleNamespace(
            id=88,
            provider_id=7,
            model_id="gpt-5.4-mini",
            service_type="llm",
            test_status="",
            test_message=None,
            tested_at=None,
            save=AsyncMock(),
            to_dict=AsyncMock(return_value={"id": 88, "provider_id": 7, "model_id": "gpt-5.4-mini", "service_type": "llm"}),
        )
        bad = SimpleNamespace(
            id=89,
            provider_id=7,
            model_id="bad-image",
            service_type="image",
            test_status="",
            test_message=None,
            tested_at=None,
            save=AsyncMock(),
            to_dict=AsyncMock(return_value={"id": 89, "provider_id": 7, "model_id": "bad-image", "service_type": "image"}),
        )
        query = MagicMock()
        query.order_by = AsyncMock(return_value=[ok, bad])

        async def fake_probe(*, provider, row):
            if row.model_id == "bad-image":
                raise ModelProviderError("provider returned 500")

        with (
            patch.object(service, "get_provider", new=AsyncMock(return_value=provider)),
            patch.object(service, "_call_model_probe", new=AsyncMock(side_effect=fake_probe)),
            patch("app.services.model_provider.AIModelCatalog.filter", return_value=query),
        ):
            result = await service.test_pool_models(model_catalog_ids=[88, 89])

        self.assertEqual({"gpt-5.4-mini": "success", "bad-image": "failed"}, {item["model_id"]: item["test_status"] for item in result})
        self.assertTrue(all(isinstance(item["tested_at"], str) for item in result))
        self.assertEqual("provider returned 500", bad.test_message)
        ok.save.assert_awaited_once()
        bad.save.assert_awaited_once()

    async def test_remove_pool_models_soft_deletes_and_unlinks_discovered_rows(self):
        from app.services.model_provider import ModelProviderService

        service = ModelProviderService()
        first = SimpleNamespace(
            id=88,
            provider_id=7,
            model_id="gpt-5.4-mini",
            service_type="llm",
            is_active=True,
            is_visible=True,
            is_recommended=True,
            save=AsyncMock(),
        )
        query = MagicMock()
        query.order_by = AsyncMock(return_value=[first])
        discovered_query = MagicMock()
        discovered_query.update = AsyncMock()

        with (
            patch("app.services.model_provider.AIModelCatalog.filter", return_value=query),
            patch("app.services.model_provider.AIProviderDiscoveredModel.filter", return_value=discovered_query),
        ):
            result = await service.remove_pool_models(model_catalog_ids=[88, 88])

        self.assertEqual({"removed_model_ids": [88]}, result)
        self.assertFalse(first.is_active)
        self.assertFalse(first.is_visible)
        self.assertFalse(first.is_recommended)
        first.save.assert_awaited_once()
        discovered_query.update.assert_awaited_once_with(is_added_to_pool=False, model_catalog_id=None)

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

    async def test_provider_serialization_includes_maintenance_summary(self):
        from datetime import datetime

        from app.services.model_provider import ModelProviderService

        service = ModelProviderService()
        provider = SimpleNamespace(
            id=7,
            name="KK",
            base_url="https://provider.example",
            api_key="sk-secret-value",
            protocol="openai_compatible",
            is_enabled=True,
            priority=10,
            notes="third party",
            last_sync_at=datetime(2026, 6, 17, 9, 30, 0),
            last_test_status="failed",
            last_error="provider returned 500",
            to_dict=AsyncMock(
                return_value={
                    "id": 7,
                    "name": "KK",
                    "base_url": "https://provider.example",
                    "api_key": "sk-secret-value",
                    "protocol": "openai_compatible",
                    "is_enabled": True,
                    "priority": 10,
                    "notes": "third party",
                    "last_sync_at": datetime(2026, 6, 17, 9, 30, 0),
                    "last_test_status": "failed",
                    "last_error": "provider returned 500",
                }
            ),
        )

        with patch("app.services.model_provider.AIModelCatalog.filter") as filter_mock:
            filter_mock.return_value.count = AsyncMock(side_effect=[12, 8])
            result = await service._serialize_provider(provider)

        self.assertEqual(result["last_sync_at"], "2026-06-17T09:30:00")
        self.assertEqual(result["last_test_status"], "failed")
        self.assertEqual(result["last_error"], "provider returned 500")
        self.assertEqual(result["maintenance_summary"], "failed: provider returned 500")
        self.assertEqual(result["model_count"], 12)
        self.assertEqual(result["visible_model_count"], 8)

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
