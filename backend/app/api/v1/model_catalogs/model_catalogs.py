from fastapi import APIRouter, Query

from app.schemas.base import Fail, Success
from app.schemas.model_catalog import (
    ModelCatalogApplyIn,
    ModelCatalogRecommendIn,
    ModelCatalogSyncIn,
    ModelProviderApplyIn,
    ModelProviderIdIn,
    ModelProviderUpsertIn,
    ModelProviderVisibleIn,
)
from app.services.model_catalog import ModelCatalogError, model_catalog_service
from app.services.model_provider import ModelProviderError, model_provider_service

router = APIRouter()


@router.get("/list", summary="List model catalog")
async def list_model_catalog(
    service_type: str = Query("video", description="Service type"),
    scope: str = Query("global", description="Config scope"),
    user_id: int | None = Query(None, description="User ID for private scope"),
):
    try:
        data = await model_catalog_service.list_models(scope=scope, user_id=user_id, service_type=service_type)
    except ModelCatalogError as exc:
        return Fail(code=400, msg=str(exc))
    return Success(data=data)


@router.post("/sync", summary="Sync model catalog")
async def sync_model_catalog(sync_in: ModelCatalogSyncIn):
    try:
        data = await model_catalog_service.sync_models(
            scope=sync_in.scope,
            user_id=sync_in.user_id,
            service_type=sync_in.service_type,
        )
    except ModelCatalogError as exc:
        return Fail(code=400, msg=str(exc))
    return Success(data=data, msg="Model catalog synced")


@router.post("/recommend", summary="Recommend model")
async def recommend_model(recommend_in: ModelCatalogRecommendIn):
    try:
        data = await model_catalog_service.recommend_models(
            scope=recommend_in.scope,
            user_id=recommend_in.user_id,
            service_type=recommend_in.service_type,
            prioritize=recommend_in.prioritize,
            need_image_input=recommend_in.need_image_input,
        )
    except ModelCatalogError as exc:
        return Fail(code=400, msg=str(exc))
    return Success(data=data)


@router.post("/apply", summary="Apply model")
async def apply_model(apply_in: ModelCatalogApplyIn):
    try:
        data = await model_catalog_service.apply_model(
            scope=apply_in.scope,
            user_id=apply_in.user_id,
            service_type=apply_in.service_type,
            model_id=apply_in.model_id,
        )
    except ModelCatalogError as exc:
        return Fail(code=400, msg=str(exc))
    return Success(data=data, msg="Model applied")


@router.get("/providers", summary="List model providers")
async def list_model_providers():
    data = await model_provider_service.list_providers()
    return Success(data=data)


@router.post("/provider/save", summary="Create or update model provider")
async def save_model_provider(provider_in: ModelProviderUpsertIn):
    try:
        data = await model_provider_service.upsert_provider(
            provider_id=provider_in.id,
            name=provider_in.name,
            protocol=provider_in.protocol,
            base_url=provider_in.base_url,
            api_key=provider_in.api_key,
            is_enabled=provider_in.is_enabled,
            priority=provider_in.priority,
            notes=provider_in.notes,
        )
    except ModelProviderError as exc:
        return Fail(code=400, msg=str(exc))
    return Success(data=data, msg="Provider saved")


@router.post("/provider/delete", summary="Delete model provider")
async def delete_model_provider(provider_in: ModelProviderIdIn):
    try:
        data = await model_provider_service.delete_provider(provider_in.provider_id)
    except ModelProviderError as exc:
        return Fail(code=400, msg=str(exc))
    return Success(data=data, msg="Provider deleted")


@router.post("/provider/sync", summary="Sync provider models")
async def sync_provider_models(provider_in: ModelProviderIdIn):
    try:
        data = await model_provider_service.sync_provider_models(provider_id=provider_in.provider_id)
    except ModelProviderError as exc:
        return Fail(code=400, msg=str(exc))
    return Success(data=data, msg="Provider models synced")


@router.get("/provider/models", summary="List provider models")
async def list_provider_models(
    provider_id: int | None = Query(None, description="Provider ID"),
    service_type: str | None = Query(None, description="Service type"),
    visible_only: bool = Query(False, description="Only visible models"),
):
    data = await model_provider_service.list_provider_models(
        provider_id=provider_id,
        service_type=service_type,
        visible_only=visible_only,
    )
    return Success(data=data)


@router.post("/provider/visible", summary="Save visible provider models")
async def save_visible_provider_models(visible_in: ModelProviderVisibleIn):
    try:
        data = await model_provider_service.save_visible_models(
            provider_id=visible_in.provider_id,
            model_ids=visible_in.model_ids,
        )
    except ModelProviderError as exc:
        return Fail(code=400, msg=str(exc))
    return Success(data=data, msg="Visible models saved")


@router.post("/provider/apply", summary="Apply provider model")
async def apply_provider_model(apply_in: ModelProviderApplyIn):
    try:
        data = await model_provider_service.apply_provider_model(model_catalog_id=apply_in.model_catalog_id)
    except ModelProviderError as exc:
        return Fail(code=400, msg=str(exc))
    return Success(data=data, msg="Provider model applied")


@router.post("/provider/test", summary="Test provider model")
async def test_provider_model(apply_in: ModelProviderApplyIn):
    try:
        data = await model_provider_service.test_provider_model(model_catalog_id=apply_in.model_catalog_id)
    except ModelProviderError as exc:
        return Fail(code=400, msg=str(exc))
    return Success(data=data, msg="Provider model tested")
