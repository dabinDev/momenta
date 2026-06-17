from pydantic import BaseModel, Field


class ModelCatalogScopeBase(BaseModel):
    scope: str = Field(default="global", description="Config scope: global or user")
    user_id: int | None = Field(default=None, description="User ID for private scope")
    service_type: str = Field(default="video", description="Service type")


class ModelCatalogSyncIn(ModelCatalogScopeBase):
    pass


class ModelCatalogRecommendIn(ModelCatalogScopeBase):
    prioritize: str = Field(default="balanced", description="Preference strategy")
    need_image_input: bool = Field(default=True, description="Whether image input support is required")


class ModelCatalogApplyIn(ModelCatalogScopeBase):
    model_id: str = Field(description="Model ID")


class ModelProviderUpsertIn(BaseModel):
    id: int | None = Field(default=None, description="Provider ID")
    name: str = Field(description="Provider name")
    protocol: str = Field(default="openai_compatible", description="Provider protocol")
    base_url: str = Field(description="Provider base URL")
    api_key: str = Field(default="", description="Provider API key")
    is_enabled: bool = Field(default=True, description="Provider enabled")
    priority: int = Field(default=10, description="Provider priority")
    notes: str | None = Field(default=None, description="Notes")


class ModelProviderIdIn(BaseModel):
    provider_id: int = Field(description="Provider ID")


class ModelProviderVisibleIn(ModelProviderIdIn):
    model_ids: list[int] = Field(default_factory=list, description="Visible model catalog IDs")


class ModelProviderApplyIn(BaseModel):
    model_catalog_id: int = Field(description="Model catalog ID")


class ModelProviderDiscoveredIdsIn(ModelProviderIdIn):
    discovered_model_ids: list[int] = Field(default_factory=list, description="Discovered model IDs")


class ModelProviderDiscoveredNameIn(ModelProviderDiscoveredIdsIn):
    prefix: str = Field(default="", description="Display name prefix")
    suffix: str = Field(default="", description="Display name suffix")
    display_names: dict[int, str] = Field(default_factory=dict, description="Per-row display names")


class ModelProviderPoolIdsIn(BaseModel):
    model_catalog_ids: list[int] = Field(default_factory=list, description="Model catalog IDs")
