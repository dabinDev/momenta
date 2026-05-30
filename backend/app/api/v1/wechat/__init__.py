from fastapi import APIRouter

from .wechat import router

wechat_router = APIRouter()
wechat_router.include_router(router, tags=["微信小程序认证"])

__all__ = ["wechat_router"]
