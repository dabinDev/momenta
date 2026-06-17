# Dynamic Model Pool Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rework model provider management so fetched provider models land in a staging discovery list, tested and selected models are explicitly added to the official model pool, and runtime generation only uses pool entries.

**Architecture:** Keep `AIProvider` for credentials, add `AIProviderDiscoveredModel` for fetched-but-not-approved models, and keep `AIModelCatalog` as the official runtime model pool. Provider fetch and test operate on discovered rows; add-to-pool copies selected passing discovered rows into `AIModelCatalog`; pool apply writes the selected pool model's provider credentials into global config.

**Tech Stack:** FastAPI, Tortoise ORM, SQLite/MySQL runtime schema helpers, Pydantic schemas, httpx, Vue 3, Naive UI, pytest.

---

## File Structure

- Modify `backend/app/models/ai_model.py`
  - Add `AIProviderDiscoveredModel`.
  - Keep `AIProvider` and `AIModelCatalog`.
- Modify `backend/app/core/init_app.py`
  - Add SQLite/MySQL runtime schema creation for `ai_provider_discovered_model`.
  - Add indexes for provider, service type, test status, and pool link.
- Modify `backend/app/schemas/model_catalog.py`
  - Add request schemas for discovered model list/test/display-name/add-to-pool and pool batch operations.
- Modify `backend/app/services/model_provider.py`
  - Change provider fetch to write discovered rows only.
  - Add discovered list, batch test, display name update, add-to-pool, pool list, pool batch test, pool remove, pool display-name, and pool apply operations.
- Modify `backend/app/api/v1/model_catalogs/model_catalogs.py`
  - Add new discovery/pool endpoints.
  - Keep old provider endpoints where useful, but do not let fetch/sync populate the official pool.
- Modify `frontend/src/api/index.js`
  - Add new discovery and pool API calls.
- Replace/modify `frontend/src/views/system/model-center/index.vue`
  - Show provider form, discovered staging table, and official model pool table.
- Modify `backend/tests/test_model_provider_service.py`
  - Update previous provider tests to the new staged workflow.
  - Add tests for no auto-pool writes, batch add, pool remove, naming, and apply.

---

### Task 1: Add Discovered Model Persistence

**Files:**
- Modify: `backend/app/models/ai_model.py`
- Modify: `backend/app/core/init_app.py`
- Test: `backend/tests/test_model_provider_service.py`

- [ ] **Step 1: Write failing tests for discovered model persistence**

Add these imports and tests to `backend/tests/test_model_provider_service.py`:

```python
from app.models.ai_model import AIModelCatalog, AIProvider, AIProviderDiscoveredModel
from app.services.model_provider import model_provider_service


async def test_fetch_provider_models_writes_discovered_rows_not_pool(monkeypatch):
    provider = await AIProvider.create(
        name="KK-test",
        protocol="openai_compatible",
        base_url="https://provider.example",
        api_key="sk-test",
    )

    async def fake_fetch_remote_models(*, base_url: str, api_key: str):
        return [
            {"id": "gpt-5.4-mini", "object": "model", "owned_by": "mock"},
            {"id": "gpt-image-1", "object": "model", "owned_by": "mock"},
        ]

    monkeypatch.setattr(model_provider_service, "_fetch_remote_models", fake_fetch_remote_models)

    rows = await model_provider_service.fetch_provider_models(provider_id=provider.id)

    assert [row["remote_model_id"] for row in rows] == ["gpt-5.4-mini", "gpt-image-1"]
    assert await AIProviderDiscoveredModel.filter(provider_id=provider.id).count() == 2
    assert await AIModelCatalog.filter(provider_id=provider.id).count() == 0
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
python -m pytest backend\tests\test_model_provider_service.py -q
```

Expected: FAIL because `AIProviderDiscoveredModel` or `fetch_provider_models` does not exist.

- [ ] **Step 3: Add `AIProviderDiscoveredModel`**

In `backend/app/models/ai_model.py`, add this model between `AIProvider` and `AIModelCatalog`:

```python
class AIProviderDiscoveredModel(BaseModel, TimestampMixin):
    provider_id = fields.BigIntField(description="AI provider ID", index=True)
    remote_model_id = fields.CharField(max_length=160, description="Provider model ID", index=True)
    service_type = fields.CharField(max_length=20, default="llm", description="Service type", index=True)
    owned_by = fields.CharField(max_length=120, null=True, description="Provider owner")
    suggested_display_name = fields.CharField(max_length=180, null=True, description="Suggested display name")
    admin_display_name = fields.CharField(max_length=180, null=True, description="Admin display name")
    test_status = fields.CharField(max_length=20, default="", description="Last test status", index=True)
    test_message = fields.CharField(max_length=255, null=True, description="Last test message")
    test_response = fields.TextField(null=True, description="Truncated provider test response")
    tested_at = fields.DatetimeField(null=True, description="Last test time")
    is_selected = fields.BooleanField(default=False, description="Admin selected", index=True)
    is_added_to_pool = fields.BooleanField(default=False, description="Added to official pool", index=True)
    model_catalog_id = fields.BigIntField(null=True, description="Linked model catalog ID", index=True)
    raw_payload = fields.JSONField(null=True, description="Raw provider payload")

    class Meta:
        table = "ai_provider_discovered_model"
        unique_together = (("provider_id", "remote_model_id", "service_type"),)
```

- [ ] **Step 4: Add runtime schema helpers**

In `_ensure_sqlite_schema` in `backend/app/core/init_app.py`, after the `ai_provider` table creation block, add:

```python
    discovered_tables = await connection.execute_query_dict(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='ai_provider_discovered_model'"
    )
    if not discovered_tables:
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
```

In the SQLite index list, add:

```python
            'CREATE INDEX IF NOT EXISTS "idx_ai_discovered_provider_id" ON "ai_provider_discovered_model" ("provider_id");',
            'CREATE INDEX IF NOT EXISTS "idx_ai_discovered_service_type" ON "ai_provider_discovered_model" ("service_type");',
            'CREATE INDEX IF NOT EXISTS "idx_ai_discovered_test_status" ON "ai_provider_discovered_model" ("test_status");',
            'CREATE INDEX IF NOT EXISTS "idx_ai_discovered_pool" ON "ai_provider_discovered_model" ("is_added_to_pool");',
            'CREATE INDEX IF NOT EXISTS "idx_ai_discovered_catalog_id" ON "ai_provider_discovered_model" ("model_catalog_id");',
```

In `_ensure_mysql_schema`, after the `ai_provider` table creation block, add:

```python
    discovered_tables = await connection.execute_query_dict(
        f"""
        SELECT TABLE_NAME AS name
        FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = '{current_db}' AND TABLE_NAME = 'ai_provider_discovered_model'
        """
    )
    if not discovered_tables:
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
              UNIQUE KEY `uniq_ai_discovered_model` (`provider_id`, `remote_model_id`, `service_type`),
              KEY `idx_ai_discovered_provider_id` (`provider_id`),
              KEY `idx_ai_discovered_service_type` (`service_type`),
              KEY `idx_ai_discovered_test_status` (`test_status`),
              KEY `idx_ai_discovered_pool` (`is_added_to_pool`),
              KEY `idx_ai_discovered_catalog_id` (`model_catalog_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
        )
```

- [ ] **Step 5: Add minimal service fetch implementation**

In `backend/app/services/model_provider.py`, import the new model:

```python
from app.models.ai_model import AIModelCatalog, AIProvider, AIProviderDiscoveredModel
```

Add this method to `ModelProviderService`:

```python
    async def fetch_provider_models(self, *, provider_id: int) -> list[dict[str, Any]]:
        provider = await self.get_provider(provider_id)
        if not bool(getattr(provider, "is_enabled", True)):
            raise ModelProviderError("供应商已停用")
        remote_models = await self._fetch_remote_models(base_url=provider.base_url, api_key=provider.api_key)
        rows: list[AIProviderDiscoveredModel] = []
        for model in remote_models:
            remote_model_id = str(model.get("id") or "").strip()
            if not remote_model_id:
                continue
            service_type = self._infer_service_type(remote_model_id)
            display_name = remote_model_id
            row = await AIProviderDiscoveredModel.filter(
                provider_id=provider.id,
                remote_model_id=remote_model_id,
                service_type=service_type,
            ).first()
            payload = {
                "provider_id": provider.id,
                "remote_model_id": remote_model_id,
                "service_type": service_type,
                "owned_by": str(model.get("owned_by") or "").strip() or None,
                "suggested_display_name": display_name,
                "admin_display_name": display_name,
                "raw_payload": model,
            }
            if row is None:
                row = await AIProviderDiscoveredModel.create(**payload)
            else:
                row.update_from_dict(payload)
                await row.save()
            rows.append(row)
        provider.last_sync_at = datetime.now()
        provider.last_test_status = "success"
        provider.last_error = ""
        await provider.save()
        return [await self._serialize_discovered_model(row) for row in rows]
```

Add this helper:

```python
    def _infer_service_type(self, model_id: str) -> str:
        value = str(model_id or "").lower()
        if any(token in value for token in ("image", "dall-e", "flux", "grok-imagine", "banana")):
            return "image"
        if any(token in value for token in ("whisper", "audio", "transcribe", "tts", "speech")):
            return "speech"
        if any(token in value for token in ("veo", "video", "i2v", "t2v", "seedance", "happyhorse", "runway", "kling")):
            return "video"
        return "llm"
```

Add this serializer:

```python
    async def _serialize_discovered_model(self, row: AIProviderDiscoveredModel) -> dict[str, Any]:
        payload = await row.to_dict()
        provider = await AIProvider.filter(id=row.provider_id).first()
        payload["provider_name"] = provider.name if provider else ""
        payload["base_url"] = provider.base_url if provider else ""
        return payload
```

- [ ] **Step 6: Run test to verify it passes**

Run:

```powershell
python -m pytest backend\tests\test_model_provider_service.py::test_fetch_provider_models_writes_discovered_rows_not_pool -q
```

Expected: PASS.

---

### Task 2: Add Discovered Model Batch Testing

**Files:**
- Modify: `backend/app/services/model_provider.py`
- Modify: `backend/tests/test_model_provider_service.py`

- [ ] **Step 1: Write failing tests for batch discovered tests**

Add:

```python
async def test_batch_test_discovered_models_records_success_and_failure(monkeypatch):
    provider = await AIProvider.create(
        name="KK-test",
        protocol="openai_compatible",
        base_url="https://provider.example",
        api_key="sk-test",
    )
    ok = await AIProviderDiscoveredModel.create(
        provider_id=provider.id,
        remote_model_id="gpt-5.4-mini",
        service_type="llm",
        admin_display_name="KK-gpt-5.4-mini",
        raw_payload={"id": "gpt-5.4-mini"},
    )
    bad = await AIProviderDiscoveredModel.create(
        provider_id=provider.id,
        remote_model_id="bad-image",
        service_type="image",
        admin_display_name="KK-bad-image",
        raw_payload={"id": "bad-image"},
    )

    async def fake_probe(*, provider, model_id, service_type):
        if model_id == "bad-image":
            raise ModelProviderError("provider returned 500")

    monkeypatch.setattr(model_provider_service, "_call_discovered_probe", fake_probe)

    result = await model_provider_service.test_discovered_models(
        provider_id=provider.id,
        discovered_model_ids=[ok.id, bad.id],
    )

    statuses = {item["remote_model_id"]: item["test_status"] for item in result}
    assert statuses == {"gpt-5.4-mini": "success", "bad-image": "failed"}
    refreshed_bad = await AIProviderDiscoveredModel.get(id=bad.id)
    assert refreshed_bad.test_message == "provider returned 500"
    assert await AIModelCatalog.filter(provider_id=provider.id).count() == 0
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
python -m pytest backend\tests\test_model_provider_service.py::test_batch_test_discovered_models_records_success_and_failure -q
```

Expected: FAIL because `test_discovered_models` is missing.

- [ ] **Step 3: Implement discovered model batch testing**

In `ModelProviderService`, add:

```python
    async def get_discovered_model(self, discovered_model_id: int) -> AIProviderDiscoveredModel:
        row = await AIProviderDiscoveredModel.filter(id=discovered_model_id).first()
        if row is None:
            raise ModelProviderError("发现模型不存在")
        return row

    async def list_discovered_models(
        self,
        *,
        provider_id: int | None = None,
        service_type: str | None = None,
        test_status: str | None = None,
        added_to_pool: bool | None = None,
    ) -> list[dict[str, Any]]:
        query = AIProviderDiscoveredModel.all()
        if provider_id:
            query = query.filter(provider_id=provider_id)
        if service_type:
            query = query.filter(service_type=normalize_service_type(service_type))
        if test_status:
            query = query.filter(test_status=str(test_status).strip())
        if added_to_pool is not None:
            query = query.filter(is_added_to_pool=bool(added_to_pool))
        rows = await query.order_by("service_type", "remote_model_id")
        return [await self._serialize_discovered_model(row) for row in rows]

    async def test_discovered_models(
        self,
        *,
        provider_id: int,
        discovered_model_ids: list[int],
    ) -> list[dict[str, Any]]:
        provider = await self.get_provider(provider_id)
        ids = sorted({int(item) for item in discovered_model_ids if int(item) > 0})
        rows = await AIProviderDiscoveredModel.filter(provider_id=provider.id, id__in=ids).order_by("service_type", "remote_model_id")
        results: list[dict[str, Any]] = []
        for row in rows:
            status = "success"
            message = "调用成功"
            response_text = ""
            try:
                response_text = await self._call_discovered_probe(
                    provider=provider,
                    model_id=row.remote_model_id,
                    service_type=row.service_type,
                )
            except Exception as exc:  # noqa: BLE001 - admin needs provider failures.
                status = "failed"
                message = str(exc)[:240] or "调用失败"
                response_text = message
            row.test_status = status
            row.test_message = message
            row.test_response = str(response_text or "")[:4000]
            row.tested_at = datetime.now()
            await row.save()
            results.append(await self._serialize_discovered_model(row))
        return results
```

Add probe helper:

```python
    async def _call_discovered_probe(self, *, provider: AIProvider, model_id: str, service_type: str) -> str:
        fake_row = type("DiscoveredProbeRow", (), {"model_id": model_id, "service_type": service_type})()
        await self._call_model_probe(provider=provider, row=fake_row)
        return "调用成功"
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```powershell
python -m pytest backend\tests\test_model_provider_service.py::test_batch_test_discovered_models_records_success_and_failure -q
```

Expected: PASS.

---

### Task 3: Add Display Name Updates And Add-To-Pool

**Files:**
- Modify: `backend/app/services/model_provider.py`
- Modify: `backend/tests/test_model_provider_service.py`

- [ ] **Step 1: Write failing tests**

Add:

```python
async def test_display_prefix_and_add_selected_successful_discovered_models_to_pool():
    provider = await AIProvider.create(
        name="KK-test",
        protocol="openai_compatible",
        base_url="https://provider.example",
        api_key="sk-test",
    )
    ok = await AIProviderDiscoveredModel.create(
        provider_id=provider.id,
        remote_model_id="gpt-5.4-mini",
        service_type="llm",
        admin_display_name="gpt-5.4-mini",
        test_status="success",
        test_message="调用成功",
        raw_payload={"id": "gpt-5.4-mini"},
    )
    bad = await AIProviderDiscoveredModel.create(
        provider_id=provider.id,
        remote_model_id="bad-image",
        service_type="image",
        admin_display_name="bad-image",
        test_status="failed",
        test_message="provider returned 500",
        raw_payload={"id": "bad-image"},
    )

    renamed = await model_provider_service.update_discovered_display_names(
        discovered_model_ids=[ok.id, bad.id],
        prefix="KK-",
        suffix="-0.1-discount",
    )
    assert {item["remote_model_id"]: item["admin_display_name"] for item in renamed} == {
        "gpt-5.4-mini": "KK-gpt-5.4-mini-0.1-discount",
        "bad-image": "KK-bad-image-0.1-discount",
    }

    added = await model_provider_service.add_discovered_models_to_pool(discovered_model_ids=[ok.id])

    assert len(added) == 1
    assert added[0]["display_name"] == "KK-gpt-5.4-mini-0.1-discount"
    assert added[0]["model_id"] == "gpt-5.4-mini"
    assert await AIModelCatalog.filter(provider_id=provider.id).count() == 1
    refreshed_ok = await AIProviderDiscoveredModel.get(id=ok.id)
    assert refreshed_ok.is_added_to_pool is True
    assert refreshed_ok.model_catalog_id == added[0]["id"]
```

Add:

```python
async def test_failed_discovered_model_cannot_be_added_to_pool():
    provider = await AIProvider.create(
        name="KK-test",
        protocol="openai_compatible",
        base_url="https://provider.example",
        api_key="sk-test",
    )
    bad = await AIProviderDiscoveredModel.create(
        provider_id=provider.id,
        remote_model_id="bad-image",
        service_type="image",
        admin_display_name="KK-bad-image",
        test_status="failed",
        test_message="provider returned 500",
    )

    with pytest.raises(ModelProviderError, match="测试通过"):
        await model_provider_service.add_discovered_models_to_pool(discovered_model_ids=[bad.id])
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```powershell
python -m pytest backend\tests\test_model_provider_service.py::test_display_prefix_and_add_selected_successful_discovered_models_to_pool backend\tests\test_model_provider_service.py::test_failed_discovered_model_cannot_be_added_to_pool -q
```

Expected: FAIL because methods are missing.

- [ ] **Step 3: Implement display name update and add-to-pool**

In `ModelProviderService`, add:

```python
    async def update_discovered_display_names(
        self,
        *,
        discovered_model_ids: list[int],
        prefix: str = "",
        suffix: str = "",
        names: dict[int, str] | None = None,
    ) -> list[dict[str, Any]]:
        ids = sorted({int(item) for item in discovered_model_ids if int(item) > 0})
        rows = await AIProviderDiscoveredModel.filter(id__in=ids).order_by("service_type", "remote_model_id")
        explicit_names = names or {}
        results: list[dict[str, Any]] = []
        for row in rows:
            explicit = str(explicit_names.get(int(row.id), "") or "").strip()
            row.admin_display_name = explicit or f"{prefix}{row.remote_model_id}{suffix}"
            await row.save()
            results.append(await self._serialize_discovered_model(row))
        return results

    async def add_discovered_models_to_pool(self, *, discovered_model_ids: list[int]) -> list[dict[str, Any]]:
        ids = sorted({int(item) for item in discovered_model_ids if int(item) > 0})
        rows = await AIProviderDiscoveredModel.filter(id__in=ids).order_by("service_type", "remote_model_id")
        results: list[dict[str, Any]] = []
        for row in rows:
            if row.test_status != "success":
                raise ModelProviderError(f"{row.remote_model_id} 未测试通过，不能添加到模型池")
            display_name = str(row.admin_display_name or row.suggested_display_name or row.remote_model_id or "").strip()
            if not display_name:
                raise ModelProviderError(f"{row.remote_model_id} 缺少显示名称")
            provider = await self.get_provider(int(row.provider_id))
            existing = await AIModelCatalog.filter(
                provider_id=provider.id,
                service_type=normalize_service_type(row.service_type),
                model_id=row.remote_model_id,
            ).first()
            payload = {
                "provider_id": provider.id,
                "service_type": normalize_service_type(row.service_type),
                "model_id": row.remote_model_id,
                "display_name": display_name,
                "owned_by": row.owned_by,
                "source_kind": "provider",
                "source_base_url": provider.base_url,
                "is_active": True,
                "is_visible": True,
                "test_status": row.test_status,
                "test_message": row.test_message,
                "tested_at": row.tested_at,
                "raw_payload": row.raw_payload,
                "notes": f"{provider.name} 模型池",
            }
            if existing is None:
                catalog = await AIModelCatalog.create(**payload)
            else:
                existing.update_from_dict(payload)
                await existing.save()
                catalog = existing
            row.is_added_to_pool = True
            row.model_catalog_id = catalog.id
            await row.save()
            results.append(await self._serialize_model(catalog))
        return results
```

- [ ] **Step 4: Run tests to verify they pass**

Run:

```powershell
python -m pytest backend\tests\test_model_provider_service.py::test_display_prefix_and_add_selected_successful_discovered_models_to_pool backend\tests\test_model_provider_service.py::test_failed_discovered_model_cannot_be_added_to_pool -q
```

Expected: PASS.

---

### Task 4: Add Official Pool Batch Operations

**Files:**
- Modify: `backend/app/services/model_provider.py`
- Modify: `backend/tests/test_model_provider_service.py`

- [ ] **Step 1: Write failing tests for pool remove and apply**

Add:

```python
async def test_pool_remove_soft_deactivates_selected_models():
    provider = await AIProvider.create(
        name="KK-test",
        protocol="openai_compatible",
        base_url="https://provider.example",
        api_key="sk-test",
    )
    row = await AIModelCatalog.create(
        provider_id=provider.id,
        service_type="llm",
        model_id="gpt-5.4-mini",
        display_name="KK-gpt-5.4-mini",
        source_kind="provider",
        source_base_url=provider.base_url,
        is_active=True,
        is_visible=True,
    )

    result = await model_provider_service.remove_pool_models(model_catalog_ids=[row.id])

    assert result == {"removed_model_catalog_ids": [row.id]}
    refreshed = await AIModelCatalog.get(id=row.id)
    assert refreshed.is_active is False
    assert refreshed.is_visible is False
```

Add:

```python
async def test_pool_apply_uses_provider_credentials():
    provider = await AIProvider.create(
        name="KK-test",
        protocol="openai_compatible",
        base_url="https://provider.example",
        api_key="sk-test",
    )
    row = await AIModelCatalog.create(
        provider_id=provider.id,
        service_type="llm",
        model_id="gpt-5.4-mini",
        display_name="KK-gpt-5.4-mini",
        source_kind="provider",
        source_base_url=provider.base_url,
        is_active=True,
        is_visible=True,
    )

    applied = await model_provider_service.apply_pool_model(model_catalog_id=row.id)

    assert applied["model_id"] == "gpt-5.4-mini"
    config = await get_or_create_global_ai_config()
    assert config.llm_model == "gpt-5.4-mini"
    assert config.llm_base_url == "https://provider.example"
    assert config.llm_api_key == "sk-test"
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```powershell
python -m pytest backend\tests\test_model_provider_service.py::test_pool_remove_soft_deactivates_selected_models backend\tests\test_model_provider_service.py::test_pool_apply_uses_provider_credentials -q
```

Expected: FAIL because pool methods are missing.

- [ ] **Step 3: Implement pool methods**

In `ModelProviderService`, add:

```python
    async def list_pool_models(
        self,
        *,
        service_type: str | None = None,
        visible_only: bool = False,
    ) -> list[dict[str, Any]]:
        query = AIModelCatalog.filter(is_active=True)
        if service_type:
            query = query.filter(service_type=normalize_service_type(service_type))
        if visible_only:
            query = query.filter(is_visible=True)
        rows = await query.order_by("service_type", "-is_visible", "display_name", "model_id")
        return [await self._serialize_model(row) for row in rows]

    async def remove_pool_models(self, *, model_catalog_ids: list[int]) -> dict[str, Any]:
        ids = sorted({int(item) for item in model_catalog_ids if int(item) > 0})
        await AIModelCatalog.filter(id__in=ids, is_active=True).update(is_active=False, is_visible=False)
        await AIProviderDiscoveredModel.filter(model_catalog_id__in=ids).update(is_added_to_pool=False, model_catalog_id=None)
        return {"removed_model_catalog_ids": ids}

    async def update_pool_display_names(
        self,
        *,
        model_catalog_ids: list[int],
        prefix: str = "",
        suffix: str = "",
        names: dict[int, str] | None = None,
    ) -> list[dict[str, Any]]:
        ids = sorted({int(item) for item in model_catalog_ids if int(item) > 0})
        rows = await AIModelCatalog.filter(id__in=ids, is_active=True).order_by("service_type", "model_id")
        explicit_names = names or {}
        results: list[dict[str, Any]] = []
        for row in rows:
            explicit = str(explicit_names.get(int(row.id), "") or "").strip()
            row.display_name = explicit or f"{prefix}{row.model_id}{suffix}"
            await row.save()
            results.append(await self._serialize_model(row))
        return results

    async def test_pool_models(self, *, model_catalog_ids: list[int]) -> list[dict[str, Any]]:
        ids = sorted({int(item) for item in model_catalog_ids if int(item) > 0})
        rows = await AIModelCatalog.filter(id__in=ids, is_active=True).order_by("service_type", "model_id")
        results: list[dict[str, Any]] = []
        for row in rows:
            results.append(await self.test_provider_model(model_catalog_id=int(row.id)))
        return results

    async def apply_pool_model(self, *, model_catalog_id: int) -> dict[str, Any]:
        return await self.apply_provider_model(model_catalog_id=model_catalog_id)
```

- [ ] **Step 4: Run tests to verify they pass**

Run:

```powershell
python -m pytest backend\tests\test_model_provider_service.py::test_pool_remove_soft_deactivates_selected_models backend\tests\test_model_provider_service.py::test_pool_apply_uses_provider_credentials -q
```

Expected: PASS.

---

### Task 5: Add API Schemas And Routes

**Files:**
- Modify: `backend/app/schemas/model_catalog.py`
- Modify: `backend/app/api/v1/model_catalogs/model_catalogs.py`
- Test: `backend/tests/test_model_provider_service.py`

- [ ] **Step 1: Add schemas**

In `backend/app/schemas/model_catalog.py`, add:

```python
class DiscoveredModelListIn(BaseModel):
    provider_id: int | None = Field(default=None, description="Provider ID")
    service_type: str | None = Field(default=None, description="Service type")
    test_status: str | None = Field(default=None, description="Test status")
    added_to_pool: bool | None = Field(default=None, description="Added to pool")


class DiscoveredModelBatchIn(BaseModel):
    provider_id: int = Field(description="Provider ID")
    discovered_model_ids: list[int] = Field(default_factory=list, description="Discovered model IDs")


class DisplayNameBatchIn(BaseModel):
    discovered_model_ids: list[int] = Field(default_factory=list, description="Discovered model IDs")
    model_catalog_ids: list[int] = Field(default_factory=list, description="Model catalog IDs")
    prefix: str = Field(default="", description="Display name prefix")
    suffix: str = Field(default="", description="Display name suffix")
    names: dict[int, str] = Field(default_factory=dict, description="Explicit display names by ID")


class AddDiscoveredToPoolIn(BaseModel):
    discovered_model_ids: list[int] = Field(default_factory=list, description="Discovered model IDs")


class PoolModelBatchIn(BaseModel):
    model_catalog_ids: list[int] = Field(default_factory=list, description="Model catalog IDs")
```

- [ ] **Step 2: Add API routes**

In `backend/app/api/v1/model_catalogs/model_catalogs.py`, import the new schemas.

Add these routes:

```python
@router.post("/provider/fetch", summary="Fetch provider models into staging")
async def fetch_provider_models(provider_in: ModelProviderIdIn):
    try:
        data = await model_provider_service.fetch_provider_models(provider_id=provider_in.provider_id)
    except ModelProviderError as exc:
        return Fail(code=400, msg=str(exc))
    return Success(data=data, msg="Provider models fetched")


@router.get("/provider/discovered", summary="List discovered provider models")
async def list_discovered_provider_models(
    provider_id: int | None = Query(None, description="Provider ID"),
    service_type: str | None = Query(None, description="Service type"),
    test_status: str | None = Query(None, description="Test status"),
    added_to_pool: bool | None = Query(None, description="Added to pool"),
):
    data = await model_provider_service.list_discovered_models(
        provider_id=provider_id,
        service_type=service_type,
        test_status=test_status,
        added_to_pool=added_to_pool,
    )
    return Success(data=data)


@router.post("/provider/discovered/test", summary="Batch test discovered provider models")
async def test_discovered_provider_models(batch_in: DiscoveredModelBatchIn):
    try:
        data = await model_provider_service.test_discovered_models(
            provider_id=batch_in.provider_id,
            discovered_model_ids=batch_in.discovered_model_ids,
        )
    except ModelProviderError as exc:
        return Fail(code=400, msg=str(exc))
    return Success(data=data, msg="Discovered models tested")


@router.post("/provider/discovered/display-name", summary="Batch update discovered model display names")
async def update_discovered_display_names(batch_in: DisplayNameBatchIn):
    try:
        data = await model_provider_service.update_discovered_display_names(
            discovered_model_ids=batch_in.discovered_model_ids,
            prefix=batch_in.prefix,
            suffix=batch_in.suffix,
            names=batch_in.names,
        )
    except ModelProviderError as exc:
        return Fail(code=400, msg=str(exc))
    return Success(data=data, msg="Discovered display names updated")


@router.post("/provider/discovered/add-to-pool", summary="Add discovered models to official pool")
async def add_discovered_models_to_pool(batch_in: AddDiscoveredToPoolIn):
    try:
        data = await model_provider_service.add_discovered_models_to_pool(
            discovered_model_ids=batch_in.discovered_model_ids,
        )
    except ModelProviderError as exc:
        return Fail(code=400, msg=str(exc))
    return Success(data=data, msg="Models added to pool")


@router.get("/pool", summary="List official model pool")
async def list_model_pool(
    service_type: str | None = Query(None, description="Service type"),
    visible_only: bool = Query(False, description="Only visible models"),
):
    data = await model_provider_service.list_pool_models(service_type=service_type, visible_only=visible_only)
    return Success(data=data)


@router.post("/pool/test", summary="Batch test official model pool")
async def test_model_pool(batch_in: PoolModelBatchIn):
    try:
        data = await model_provider_service.test_pool_models(model_catalog_ids=batch_in.model_catalog_ids)
    except ModelProviderError as exc:
        return Fail(code=400, msg=str(exc))
    return Success(data=data, msg="Pool models tested")


@router.post("/pool/remove", summary="Remove models from official model pool")
async def remove_model_pool(batch_in: PoolModelBatchIn):
    try:
        data = await model_provider_service.remove_pool_models(model_catalog_ids=batch_in.model_catalog_ids)
    except ModelProviderError as exc:
        return Fail(code=400, msg=str(exc))
    return Success(data=data, msg="Pool models removed")


@router.post("/pool/display-name", summary="Batch update pool model display names")
async def update_pool_display_names(batch_in: DisplayNameBatchIn):
    try:
        data = await model_provider_service.update_pool_display_names(
            model_catalog_ids=batch_in.model_catalog_ids,
            prefix=batch_in.prefix,
            suffix=batch_in.suffix,
            names=batch_in.names,
        )
    except ModelProviderError as exc:
        return Fail(code=400, msg=str(exc))
    return Success(data=data, msg="Pool display names updated")


@router.post("/pool/apply", summary="Apply official pool model")
async def apply_model_pool(apply_in: ModelProviderApplyIn):
    try:
        data = await model_provider_service.apply_pool_model(model_catalog_id=apply_in.model_catalog_id)
    except ModelProviderError as exc:
        return Fail(code=400, msg=str(exc))
    return Success(data=data, msg="Pool model applied")
```

- [ ] **Step 3: Keep old sync compatibility route staged**

Change `/provider/sync` route implementation to call `fetch_provider_models`, not `sync_provider_models`:

```python
data = await model_provider_service.fetch_provider_models(provider_id=provider_in.provider_id)
```

Expected behavior: old frontend button still fetches staging rows, not official pool rows.

- [ ] **Step 4: Run backend tests**

Run:

```powershell
python -m pytest backend\tests -q
```

Expected: PASS.

---

### Task 6: Rebuild Admin UI Around Staging And Pool

**Files:**
- Modify: `frontend/src/api/index.js`
- Modify: `frontend/src/views/system/model-center/index.vue`

- [ ] **Step 1: Add frontend API methods**

In `frontend/src/api/index.js`, add:

```js
  fetchProviderModels: (data = {}) => request.post('/model_catalog/provider/fetch', data),
  getDiscoveredProviderModels: (params = {}) => request.get('/model_catalog/provider/discovered', { params }),
  testDiscoveredProviderModels: (data = {}) => request.post('/model_catalog/provider/discovered/test', data),
  updateDiscoveredDisplayNames: (data = {}) => request.post('/model_catalog/provider/discovered/display-name', data),
  addDiscoveredModelsToPool: (data = {}) => request.post('/model_catalog/provider/discovered/add-to-pool', data),
  getModelPool: (params = {}) => request.get('/model_catalog/pool', { params }),
  testModelPool: (data = {}) => request.post('/model_catalog/pool/test', data),
  removeModelPool: (data = {}) => request.post('/model_catalog/pool/remove', data),
  updatePoolDisplayNames: (data = {}) => request.post('/model_catalog/pool/display-name', data),
  applyPoolModel: (data = {}) => request.post('/model_catalog/pool/apply', data),
```

- [ ] **Step 2: Replace model center state**

In `frontend/src/views/system/model-center/index.vue`, use these state groups:

```js
const providers = ref([])
const discoveredModels = ref([])
const poolModels = ref([])
const globalConfig = ref(createGlobalConfig())
const activeProviderId = ref(null)
const activeService = ref('llm')
const selectedDiscoveredIds = ref([])
const selectedPoolIds = ref([])
const discoveredPrefix = ref('')
const discoveredSuffix = ref('')
const poolPrefix = ref('')
const poolSuffix = ref('')
```

- [ ] **Step 3: Add discovered workflow methods**

Add:

```js
async function fetchProvider() {
  if (!activeProviderId.value) return
  syncingProvider.value = true
  try {
    await api.fetchProviderModels({ provider_id: activeProviderId.value })
    window.$message?.success('模型已获取到待处理列表')
    await loadDiscoveredModels()
  } finally {
    syncingProvider.value = false
  }
}

async function loadDiscoveredModels() {
  if (!activeProviderId.value) {
    discoveredModels.value = []
    selectedDiscoveredIds.value = []
    return
  }
  const res = await api.getDiscoveredProviderModels({ provider_id: activeProviderId.value })
  discoveredModels.value = Array.isArray(res.data) ? res.data : []
}

async function batchTestDiscovered() {
  if (!activeProviderId.value || !selectedDiscoveredIds.value.length) return
  await api.testDiscoveredProviderModels({
    provider_id: activeProviderId.value,
    discovered_model_ids: selectedDiscoveredIds.value,
  })
  window.$message?.success('待处理模型测试完成')
  await loadDiscoveredModels()
}

async function batchNameDiscovered() {
  if (!selectedDiscoveredIds.value.length) return
  await api.updateDiscoveredDisplayNames({
    discovered_model_ids: selectedDiscoveredIds.value,
    prefix: discoveredPrefix.value,
    suffix: discoveredSuffix.value,
  })
  window.$message?.success('待处理模型名称已更新')
  await loadDiscoveredModels()
}

async function addSelectedToPool() {
  if (!selectedDiscoveredIds.value.length) return
  await api.addDiscoveredModelsToPool({ discovered_model_ids: selectedDiscoveredIds.value })
  window.$message?.success('已添加到模型池')
  await Promise.all([loadDiscoveredModels(), loadPoolModels()])
}
```

- [ ] **Step 4: Add pool workflow methods**

Add:

```js
async function loadPoolModels() {
  const res = await api.getModelPool()
  poolModels.value = Array.isArray(res.data) ? res.data : []
}

async function batchTestPool() {
  if (!selectedPoolIds.value.length) return
  await api.testModelPool({ model_catalog_ids: selectedPoolIds.value })
  window.$message?.success('模型池测试完成')
  await loadPoolModels()
}

async function batchNamePool() {
  if (!selectedPoolIds.value.length) return
  await api.updatePoolDisplayNames({
    model_catalog_ids: selectedPoolIds.value,
    prefix: poolPrefix.value,
    suffix: poolSuffix.value,
  })
  window.$message?.success('模型池名称已更新')
  await loadPoolModels()
}

async function removeSelectedPool() {
  if (!selectedPoolIds.value.length) return
  await api.removeModelPool({ model_catalog_ids: selectedPoolIds.value })
  window.$message?.success('已从模型池移除')
  selectedPoolIds.value = []
  await loadPoolModels()
}

async function applyPoolModel(model) {
  await api.applyPoolModel({ model_catalog_id: model.id })
  window.$message?.success(`已切换为 ${model.display_name || model.model_id}`)
  await Promise.all([loadGlobalConfig(), loadPoolModels()])
}
```

- [ ] **Step 5: Render three sections**

Use this page structure:

```vue
<section class="provider-panel">
  <!-- provider form, save, fetch model list -->
</section>

<section class="models-panel">
  <h3>待处理模型列表</h3>
  <!-- checkbox group/table, batch test, prefix/suffix, add selected to pool -->
</section>

<section class="models-panel">
  <h3>正式模型池</h3>
  <!-- checkbox group/table, batch test, prefix/suffix, remove selected, apply model -->
</section>
```

Keep existing Naive UI components: `NForm`, `NInput`, `NButton`, `NCheckboxGroup`, `NTabs`, `NTag`, `NEmpty`.

- [ ] **Step 6: Run frontend build**

Run:

```powershell
npm run build
```

Working directory: `frontend`

Expected: build succeeds.

---

### Task 7: Verification

**Files:**
- No code files unless test failures reveal required fixes.

- [ ] **Step 1: Run backend tests**

Run:

```powershell
python -m pytest backend\tests -q
```

Expected: all tests pass.

- [ ] **Step 2: Run frontend build**

Run:

```powershell
npm run build
```

Working directory: `frontend`

Expected: build succeeds.

- [ ] **Step 3: Start/confirm local services**

Run or confirm:

```powershell
Get-NetTCPConnection -LocalAddress 127.0.0.1 -State Listen |
  Where-Object { $_.LocalPort -in 10099,3100,3000 } |
  Select-Object LocalAddress,LocalPort,State,OwningProcess
```

Expected: ports 10099, 3100, and 3000 are listening.

- [ ] **Step 4: End-to-end API check**

Use a mock provider or one user-supplied test provider:

1. Save provider.
2. Fetch discovered models.
3. Confirm `AIModelCatalog` count for provider remains zero before add-to-pool.
4. Batch test discovered models.
5. Batch prefix selected models.
6. Add selected passing models to pool.
7. Apply one pool model.
8. Confirm global config stores the pool model's provider base URL, key, and model ID.

- [ ] **Step 5: Browser check**

Open:

```text
http://127.0.0.1:3100/config/model-center
```

Expected visible sections:

- Provider form
- 待处理模型列表
- 正式模型池
- Batch test buttons
- Add to model pool button
- Remove from model pool button

---

## Self-Review

- Spec coverage: provider setup, discovery staging, batch test, admin selection, add-to-pool, batch remove, admin display names, runtime use from pool, and diagnostics are covered.
- Placeholder scan: no TBD/TODO placeholders remain.
- Type consistency: planned backend names use `AIProviderDiscoveredModel`, `fetch_provider_models`, `test_discovered_models`, `add_discovered_models_to_pool`, `list_pool_models`, and `apply_pool_model` consistently.
