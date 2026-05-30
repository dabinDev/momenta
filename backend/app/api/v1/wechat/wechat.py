from fastapi import APIRouter

from app.controllers.wechat_auth import wechat_auth_controller
from app.schemas.base import Success
from app.schemas.wechat_auth import (
    WechatActivateInviteRequest,
    WechatBindAccountRequest,
    WechatLoginRequest,
    WechatPhoneBindRequest,
)

router = APIRouter()


@router.post("/auth/login", summary="Mini program WeChat login")
async def wechat_login(req_in: WechatLoginRequest):
    data = await wechat_auth_controller.login_with_code(
        code=req_in.code,
        profile=req_in.profile,
        invite_code=req_in.invite_code,
    )
    return Success(data=data)


@router.post("/auth/bind-account", summary="Bind WeChat with existing account")
async def bind_wechat_account(req_in: WechatBindAccountRequest):
    data = await wechat_auth_controller.bind_existing_account(
        session_token=req_in.session_token,
        username=req_in.username,
        password=req_in.password,
    )
    return Success(data=data)


@router.post("/auth/activate-invite", summary="Activate WeChat account with invite code")
async def activate_wechat_invite(req_in: WechatActivateInviteRequest):
    data = await wechat_auth_controller.activate_by_invite(
        session_token=req_in.session_token,
        invite_code=req_in.invite_code,
        alias=req_in.alias,
        phone=req_in.phone,
    )
    return Success(data=data)


@router.post("/auth/bind-phone", summary="Bind phone number for current WeChat session")
async def bind_wechat_phone(req_in: WechatPhoneBindRequest):
    data = await wechat_auth_controller.update_session_phone(
        session_token=req_in.session_token,
        code=req_in.code,
        phone_number=req_in.phone_number,
    )
    return Success(data=data)
