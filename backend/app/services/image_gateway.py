from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

import httpx

from app.services.config_store import EffectiveAppConfig


class ImageGatewayError(Exception):
    pass


class OpenAICompatibleImageService:
    @staticmethod
    def is_configured(config: EffectiveAppConfig) -> bool:
        return bool(
            (config.image_base_url or "").strip()
            and (config.image_api_key or "").strip()
            and (config.image_model or "").strip()
        )

    async def generate_image(
        self,
        *,
        config: EffectiveAppConfig,
        prompt: str,
        images: list[str],
    ) -> dict[str, Any]:
        base_url = (config.image_base_url or "").strip().rstrip("/")
        timeout = httpx.Timeout(connect=20.0, read=180.0, write=180.0, pool=20.0)

        payload: dict[str, Any] = {
            "model": config.image_model,
            "prompt": prompt,
            "n": 1,
        }
        if images:
            payload["images"] = images

        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            try:
                response = await client.post(
                    self._build_url(base_url, "/v1/images/generations"),
                    headers={
                        "Authorization": f"Bearer {config.image_api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                raise ImageGatewayError(self._read_error_detail(exc.response)) from exc
            except httpx.HTTPError as exc:
                raise ImageGatewayError("Failed to reach configured image service") from exc

        try:
            data = response.json()
        except ValueError as exc:
            raise ImageGatewayError("Configured image service returned invalid JSON") from exc

        image_url = self._extract_image_url(data)
        if not image_url:
            raise ImageGatewayError("Configured image service returned empty image content")
        return {"image_url": image_url, "images": [image_url], "provider_payload": data}

    @staticmethod
    def _extract_image_url(payload: dict[str, Any]) -> str:
        for key in ("image_url", "url"):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()

        data = payload.get("data")
        if isinstance(data, list) and data:
            first = data[0]
            if isinstance(first, dict):
                for key in ("url", "image_url"):
                    value = first.get(key)
                    if isinstance(value, str) and value.strip():
                        return value.strip()
                b64_json = first.get("b64_json")
                if isinstance(b64_json, str) and b64_json.strip():
                    return f"data:image/png;base64,{b64_json.strip()}"
        return ""

    @staticmethod
    def _build_url(base_url: str, versioned_path: str) -> str:
        normalized_base_url = base_url.rstrip("/")
        parsed = urlparse(normalized_base_url)
        if parsed.path.rstrip("/").endswith("/v1") and versioned_path.startswith("/v1/"):
            return f"{normalized_base_url}{versioned_path.removeprefix('/v1')}"
        return f"{normalized_base_url}{versioned_path}"

    @staticmethod
    def _read_error_detail(response: httpx.Response) -> str:
        try:
            payload = response.json()
        except ValueError:
            payload = response.text

        if isinstance(payload, dict):
            error = payload.get("error")
            if isinstance(error, dict):
                for key in ("message", "detail", "code"):
                    if error.get(key):
                        return str(error[key])
            for key in ("message", "detail", "error"):
                if payload.get(key):
                    return str(payload[key])
        if isinstance(payload, str) and payload.strip():
            return payload.strip()
        return f"Configured image service request failed with status {response.status_code}"


image_gateway_service = OpenAICompatibleImageService()
