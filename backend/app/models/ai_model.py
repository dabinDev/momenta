from tortoise import fields

from .base import BaseModel, TimestampMixin


class AIProvider(BaseModel, TimestampMixin):
    name = fields.CharField(max_length=80, description="Provider name", index=True)
    protocol = fields.CharField(max_length=40, default="openai_compatible", description="Provider protocol", index=True)
    base_url = fields.CharField(max_length=255, description="Provider base URL", index=True)
    api_key = fields.CharField(max_length=255, default="", description="Provider API key")
    is_enabled = fields.BooleanField(default=True, description="Provider enabled", index=True)
    priority = fields.IntField(default=10, description="Provider priority")
    notes = fields.CharField(max_length=255, null=True, description="Provider notes")
    last_sync_at = fields.DatetimeField(null=True, description="Last model sync time")
    last_test_status = fields.CharField(max_length=20, default="", description="Last provider test status")
    last_error = fields.TextField(null=True, description="Last provider error")

    class Meta:
        table = "ai_provider"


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


class AIModelCatalog(BaseModel, TimestampMixin):
    provider_id = fields.BigIntField(null=True, description="AI provider ID", index=True)
    service_type = fields.CharField(max_length=20, description="Service type", index=True)
    model_id = fields.CharField(max_length=120, description="Model ID", index=True)
    display_name = fields.CharField(max_length=120, null=True, description="Display name")
    source_base_url = fields.CharField(max_length=255, default="", description="Source base URL", index=True)
    source_kind = fields.CharField(max_length=20, default="remote", description="Catalog source", index=True)
    owned_by = fields.CharField(max_length=50, null=True, description="Owned by")
    endpoint_types = fields.JSONField(null=True, description="Supported endpoint types")
    supports_video = fields.BooleanField(default=False, description="Supports video generation", index=True)
    supports_image_input = fields.BooleanField(default=False, description="Supports image input")
    price_level = fields.IntField(default=3, description="Price score from 1 to 5")
    speed_level = fields.IntField(default=3, description="Speed score from 1 to 5")
    quality_level = fields.IntField(default=3, description="Quality score from 1 to 5")
    capability_score = fields.FloatField(default=0, description="Calculated capability score")
    is_active = fields.BooleanField(default=True, description="Catalog entry active", index=True)
    is_visible = fields.BooleanField(default=True, description="Visible to admin selection", index=True)
    is_recommended = fields.BooleanField(default=False, description="Recommended entry", index=True)
    test_status = fields.CharField(max_length=20, default="", description="Last test status", index=True)
    test_message = fields.CharField(max_length=255, null=True, description="Last test message")
    tested_at = fields.DatetimeField(null=True, description="Last model test time")
    tags = fields.JSONField(null=True, description="Tags")
    notes = fields.CharField(max_length=255, null=True, description="Notes")
    raw_payload = fields.JSONField(null=True, description="Raw model payload")

    class Meta:
        table = "ai_model_catalog"
