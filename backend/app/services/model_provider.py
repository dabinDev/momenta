from __future__ import annotations

from datetime import datetime
from typing import Any

import httpx

from app.models.ai_model import AIModelCatalog, AIProvider
from app.services.config_store import get_or_create_global_ai_config, normalize_service_type
from app.services.model_catalog import ModelCatalogError, ModelCatalogService


class ModelProviderError(Exception):
    pass


class ModelProviderService:
    default_timeout = httpx.Timeout(connect=20.0, read=60.0, write=60.0, pool=20.0)

    def __init__(self) -> None:
        self.catalog_helper = ModelCatalogService()

    async def list_providers(self) -> list[dict[str, Any]]:
        rows = await AIProvider.all().order_by("priority", "-updated_at", "id")
        return [await self._serialize_provider(row) for row in rows]

    async def upsert_provider(
        self,
        *,
        provider_id: int | None = None,
        name: str,
        base_url: str,
        api_key: str,
        protocol: str = "openai_compatible",
        is_enabled: bool = True,
        priority: int = 10,
        notes: str | None = None,
    ) -> dict[str, Any]:
        existing_provider = await self.get_provider(provider_id) if provider_id else None
        next_api_key = str(api_key or "").strip()
        if existing_provider is not None and not next_api_key:
            next_api_key = str(getattr(existing_provider, "api_key", "") or "").strip()

        payload = {
            "name": self._required(name, "供应商名称不能为空"),
            "base_url": self._required(base_url, "Base URL 不能为空").rstrip("/"),
            "api_key": next_api_key,
            "protocol": str(protocol or "openai_compatible").strip() or "openai_compatible",
            "is_enabled": bool(is_enabled),
            "priority": int(priority or 10),
            "notes": str(notes or "").strip() or None,
        }
        if provider_id:
            provider = existing_provider
            provider.update_from_dict(payload)
            await provider.save()
        else:
            provider = await AIProvider.create(**payload)
        return await self._serialize_provider(provider)

    async def delete_provider(self, provider_id: int) -> dict[str, Any]:
        provider = await self.get_provider(provider_id)
        await AIModelCatalog.filter(provider_id=provider.id).update(is_active=False, is_visible=False)
        await provider.delete()
        return {"id": provider_id}

    async def get_provider(self, provider_id: int) -> AIProvider:
        provider = await AIProvider.filter(id=provider_id).first()
        if provider is None:
            raise ModelProviderError("供应商不存在")
        return provider

    async def get_catalog_row(self, model_catalog_id: int) -> AIModelCatalog:
        row = await AIModelCatalog.filter(id=model_catalog_id, is_active=True).first()
        if row is None:
            raise ModelProviderError("模型不存在或已停用")
        return row

    async def sync_provider_models(self, *, provider_id: int) -> list[dict[str, Any]]:
        provider = await self.get_provider(provider_id)
        if not bool(getattr(provider, "is_enabled", True)):
            raise ModelProviderError("供应商已停用")
        remote_models = await self._fetch_remote_models(base_url=provider.base_url, api_key=provider.api_key)
        catalog_items = self._build_provider_catalog(provider=provider, remote_models=remote_models)
        rows: list[AIModelCatalog] = []
        for item in catalog_items:
            rows.append(await self._upsert_provider_catalog_entry(provider_obj=provider, item=item))

        model_keys = {(item["service_type"], item["model_id"]) for item in catalog_items}
        stale_query = AIModelCatalog.filter(provider_id=provider.id)
        if model_keys:
            active_ids = [row.id for row in rows]
            await stale_query.exclude(id__in=active_ids).update(is_active=False, is_recommended=False)
        else:
            await stale_query.update(is_active=False, is_recommended=False)

        provider.last_sync_at = datetime.now()
        provider.last_test_status = "success"
        provider.last_error = ""
        await provider.save()
        return [await self._serialize_model(row) for row in rows]

    async def list_provider_models(
        self,
        *,
        provider_id: int | None = None,
        service_type: str | None = None,
        visible_only: bool = False,
    ) -> list[dict[str, Any]]:
        query = AIModelCatalog.filter(is_active=True)
        if provider_id:
            query = query.filter(provider_id=provider_id)
        if service_type:
            query = query.filter(service_type=normalize_service_type(service_type))
        if visible_only:
            query = query.filter(is_visible=True)
        rows = await query.order_by("service_type", "-is_visible", "-capability_score", "model_id")
        return [await self._serialize_model(row) for row in rows]

    async def save_visible_models(self, *, provider_id: int, model_ids: list[int]) -> dict[str, Any]:
        selected_ids = sorted({int(item) for item in model_ids if int(item) > 0})
        await AIModelCatalog.filter(provider_id=provider_id, is_active=True).update(is_visible=False)
        if selected_ids:
            await AIModelCatalog.filter(provider_id=provider_id, id__in=selected_ids, is_active=True).update(is_visible=True)
        return {"provider_id": provider_id, "selected_model_ids": selected_ids}

    async def apply_provider_model(self, *, model_catalog_id: int) -> dict[str, Any]:
        row = await self.get_catalog_row(model_catalog_id)
        if not row.is_visible:
            raise ModelProviderError("模型未设为可选，不能启用")
        if not row.provider_id:
            raise ModelProviderError("模型未绑定供应商，不能启用")
        provider = await self.get_provider(int(row.provider_id))
        if not bool(getattr(provider, "is_enabled", True)):
            raise ModelProviderError("供应商已停用")

        config = await get_or_create_global_ai_config()
        service_type = normalize_service_type(row.service_type)
        setattr(config, f"{service_type}_base_url", provider.base_url)
        setattr(config, f"{service_type}_api_key", provider.api_key)
        setattr(config, f"{service_type}_model", row.model_id)
        if service_type == "llm":
            config.provider_base_url = provider.base_url
            config.provider_api_key = provider.api_key
        await config.save()
        return {
            "provider_id": provider.id,
            "model_catalog_id": row.id,
            "service_type": service_type,
            "model_id": row.model_id,
            "base_url": provider.base_url,
        }

    async def test_provider_model(self, *, model_catalog_id: int) -> dict[str, Any]:
        row = await self.get_catalog_row(model_catalog_id)
        if not row.provider_id:
            raise ModelProviderError("模型未绑定供应商")
        provider = await self.get_provider(int(row.provider_id))
        status = "success"
        message = "调用成功"
        try:
            await self._call_model_probe(provider=provider, row=row)
        except Exception as exc:  # noqa: BLE001 - expose provider error to admin.
            status = "failed"
            message = str(exc)[:240] or "调用失败"
        row.test_status = status
        row.test_message = message
        row.tested_at = datetime.now()
        await row.save()
        return await self._serialize_model(row)

    async def _fetch_remote_models(self, *, base_url: str, api_key: str) -> list[dict[str, Any]]:
        try:
            return await self.catalog_helper._fetch_remote_models(base_url=base_url, api_key=api_key)
        except ModelCatalogError as exc:
            raise ModelProviderError(str(exc)) from exc

    def _build_provider_catalog(self, *, provider: AIProvider, remote_models: list[dict[str, Any]]) -> list[dict[str, Any]]:
        results: dict[tuple[str, str], dict[str, Any]] = {}
        for service_type in ("llm", "image", "speech", "video"):
            for model in remote_models:
                normalized = self.catalog_helper._normalize_remote_model(
                    service_type=service_type,
                    base_url=provider.base_url,
                    model=model,
                    current_model="",
                )
                if normalized is None:
                    continue
                normalized.update(
                    {
                        "provider_id": provider.id,
                        "source_kind": "provider",
                        "is_visible": True,
                        "notes": f"{provider.name} 同步",
                    }
                )
                results[(service_type, normalized["model_id"])] = normalized
        return list(results.values())

    async def _upsert_provider_catalog_entry(self, *, provider_obj: AIProvider, item: dict[str, Any]) -> AIModelCatalog:
        payload = {key: value for key, value in item.items() if key != "current_model"}
        row = await AIModelCatalog.filter(
            provider_id=provider_obj.id,
            service_type=payload["service_type"],
            model_id=payload["model_id"],
        ).first()
        if row is None:
            return await AIModelCatalog.create(**payload)
        keep_visible = bool(getattr(row, "is_visible", True))
        row.update_from_dict(payload)
        row.is_visible = keep_visible
        await row.save()
        return row

    async def _call_model_probe(self, *, provider: AIProvider, row: AIModelCatalog) -> None:
        service_type = normalize_service_type(row.service_type)
        url = self.catalog_helper._build_url(provider.base_url, "/v1/chat/completions")
        payload: dict[str, Any] = {
            "model": row.model_id,
            "messages": [{"role": "user", "content": "ping"}],
            "max_tokens": 8,
        }
        if service_type == "image":
            url = self.catalog_helper._build_url(provider.base_url, "/v1/images/generations")
            payload = {"model": row.model_id, "prompt": "ping", "n": 1, "size": "256x256"}
        elif service_type == "speech":
            url = self.catalog_helper._build_url(provider.base_url, "/v1/models")
            payload = {}
        elif service_type == "video":
            url = self.catalog_helper._build_url(provider.base_url, "/v1/models")
            payload = {}

        headers = {"Authorization": f"Bearer {provider.api_key}", "Accept": "application/json"}
        async with httpx.AsyncClient(timeout=self.default_timeout, follow_redirects=True) as client:
            if payload:
                response = await client.post(url, headers=headers, json=payload)
            else:
                response = await client.get(url, headers=headers)
            response.raise_for_status()
            if not payload:
                self._ensure_model_list_contains(response=response, model_id=row.model_id)

    async def _serialize_provider(self, row: AIProvider, *, include_secret: bool = False) -> dict[str, Any]:
        payload = await row.to_dict()
        api_key = str(payload.get("api_key") or "")
        payload["api_key"] = api_key if include_secret else self._mask_secret(api_key)
        payload["has_api_key"] = bool(api_key)
        payload["model_count"] = await AIModelCatalog.filter(provider_id=row.id, is_active=True).count()
        payload["visible_model_count"] = await AIModelCatalog.filter(provider_id=row.id, is_active=True, is_visible=True).count()
        return payload

    async def _serialize_model(self, row: AIModelCatalog) -> dict[str, Any]:
        payload = await row.to_dict()
        provider_id = payload.get("provider_id")
        if provider_id:
            try:
                provider = await AIProvider.filter(id=provider_id).first()
            except Exception:  # noqa: BLE001 - serialization should not fail unit probes.
                provider = None
            payload["provider_name"] = provider.name if provider else ""
            payload["provider_base_url"] = provider.base_url if provider else payload.get("source_base_url", "")
        return payload

    @staticmethod
    def _required(value: str, message: str) -> str:
        normalized = str(value or "").strip()
        if not normalized:
            raise ModelProviderError(message)
        return normalized

    @staticmethod
    def _mask_secret(value: str) -> str:
        if not value:
            return ""
        if len(value) <= 8:
            return "****"
        return f"{value[:4]}...{value[-4:]}"

    @staticmethod
    def _ensure_model_list_contains(*, response: httpx.Response, model_id: str) -> None:
        try:
            payload = response.json()
        except ValueError as exc:
            raise ModelProviderError("模型列表响应不是有效 JSON") from exc
        data = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(data, list):
            raise ModelProviderError("模型列表响应缺少 data 数组")
        model_ids = {str(item.get("id") or "").strip() for item in data if isinstance(item, dict)}
        if str(model_id or "").strip() not in model_ids:
            raise ModelProviderError("模型列表中未找到该模型")


model_provider_service = ModelProviderService()
