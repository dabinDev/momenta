from datetime import datetime, timedelta, timezone

import httpx
import jwt
from fastapi.exceptions import HTTPException

from app.controllers.user import user_controller
from app.models.admin import User, WechatIdentity
from app.schemas.login import JWTPayload
from app.schemas.users import UserCreate
from app.settings.config import settings
from app.utils.jwt_utils import create_access_token
from app.utils.password import verify_password


class WechatAuthController:
    session_expire_minutes = 30

    async def login_with_code(
        self,
        *,
        code: str,
        profile: dict | None,
        invite_code: str | None = None,
    ) -> dict:
        normalized_code = str(code or "").strip()
        if not normalized_code:
            raise HTTPException(status_code=400, detail="微信登录 code 不能为空")

        wechat_session = await self._exchange_code_for_session(normalized_code)
        openid = wechat_session["openid"]
        session_key = wechat_session["session_key"]
        unionid = wechat_session.get("unionid")
        normalized_profile = profile or {}

        identity = await self._get_identity_by_wechat(openid=openid, unionid=unionid)

        if identity and identity.user_id:
            user = await User.filter(id=identity.user_id).first()
            if not user:
                raise HTTPException(status_code=404, detail="绑定用户不存在")

            identity.session_key = session_key
            identity.unionid = unionid or identity.unionid
            identity.profile = normalized_profile
            identity.last_login_at = datetime.now()
            await identity.save()

            token = self._create_user_token(user)
            return {
                "status": "authenticated",
                "access_token": token,
                "user": await self._serialize_user(user),
            }

        normalized_invite_code = str(invite_code or "").strip().upper()
        if normalized_invite_code:
            created_user = await self._activate_new_user_by_invite(
                openid=openid,
                unionid=unionid,
                session_key=session_key,
                invite_code=normalized_invite_code,
                profile=normalized_profile,
                alias=None,
                phone=None,
            )
            token = self._create_user_token(created_user)
            return {
                "status": "authenticated",
                "access_token": token,
                "user": await self._serialize_user(created_user),
            }

        session_token = self._create_session_token(
            openid=openid,
            unionid=unionid,
            session_key=session_key,
            profile=normalized_profile,
        )
        return {
            "status": "needs_invite_activation",
            "session_token": session_token,
            "profile": normalized_profile,
        }

    async def bind_existing_account(self, *, session_token: str, username: str, password: str) -> dict:
        session = self._decode_session_token(session_token)
        user = await user_controller.get_by_username(username)
        if not user:
            raise HTTPException(status_code=400, detail="用户不存在")
        if not verify_password(password, user.password):
            raise HTTPException(status_code=400, detail="密码错误")
        if not user.is_active:
            raise HTTPException(status_code=400, detail="账号已被禁用")

        await self._bind_identity_to_user(
            openid=session["openid"],
            unionid=session.get("unionid"),
            session_key=session.get("session_key") or "",
            user_id=user.id,
            profile=session.get("profile") or {},
        )
        token = self._create_user_token(user)
        return {
            "status": "authenticated",
            "access_token": token,
            "user": await self._serialize_user(user),
        }

    async def activate_by_invite(
        self,
        *,
        session_token: str,
        invite_code: str | None,
        alias: str | None,
        phone: str | None,
    ) -> dict:
        session = self._decode_session_token(session_token)
        existing_identity = await self._get_identity_by_wechat(
            openid=session["openid"],
            unionid=session.get("unionid"),
        )
        if existing_identity and existing_identity.user_id:
            user = await User.filter(id=existing_identity.user_id).first()
            if user:
                existing_identity.session_key = session.get("session_key") or existing_identity.session_key
                existing_identity.profile = session.get("profile") or existing_identity.profile
                existing_identity.last_login_at = datetime.now()
                await existing_identity.save()

                token = self._create_user_token(user)
                return {
                    "status": "authenticated",
                    "access_token": token,
                    "user": await self._serialize_user(user),
                }

        created_user = await self._activate_new_user_by_invite(
            openid=session["openid"],
            unionid=session.get("unionid"),
            session_key=session.get("session_key") or "",
            invite_code=invite_code,
            profile=session.get("profile") or {},
            alias=alias,
            phone=phone,
        )
        token = self._create_user_token(created_user)
        return {
            "status": "authenticated",
            "access_token": token,
            "user": await self._serialize_user(created_user),
        }

    async def update_session_phone(
        self,
        *,
        session_token: str,
        code: str | None = None,
        phone_number: str | None = None,
    ) -> dict:
        session = self._decode_session_token(session_token)
        normalized_phone = await self._resolve_phone_number(
            code=code,
            phone_number=phone_number,
        )
        if not normalized_phone:
            raise HTTPException(status_code=400, detail="手机号不能为空")

        identity = await self._get_identity_by_wechat(
            openid=session["openid"],
            unionid=session.get("unionid"),
        )
        if identity and identity.user_id:
            user = await User.filter(id=identity.user_id).first()
            if user:
                user.phone = normalized_phone
                await user.save()
                identity.last_login_at = datetime.now()
                await identity.save()
                return {
                    "status": "phone_bound",
                    "phone_number": normalized_phone,
                    "user": await self._serialize_user(user),
                }

        return {
            "status": "phone_bound",
            "phone_number": normalized_phone,
            "user": None,
        }

    async def _resolve_phone_number(self, *, code: str | None, phone_number: str | None) -> str:
        normalized_code = str(code or "").strip()
        if normalized_code:
            return await self._fetch_phone_number_from_wechat(normalized_code)
        return str(phone_number or "").strip()

    async def _exchange_code_for_session(self, code: str) -> dict:
        appid = str(settings.WECHAT_MINI_APPID or "").strip()
        secret = str(settings.WECHAT_MINI_SECRET or "").strip()
        if not appid or not secret:
          raise HTTPException(status_code=503, detail="微信小程序登录服务未配置")

        endpoint = f"{str(settings.WECHAT_MINI_API_BASE_URL).rstrip('/')}/sns/jscode2session"
        params = {
            "appid": appid,
            "secret": secret,
            "js_code": code,
            "grant_type": "authorization_code",
        }

        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(connect=10.0, read=15.0, write=15.0, pool=10.0)
            ) as client:
                response = await client.get(endpoint, params=params)
                response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            detail = self._read_wechat_error_detail(exc.response)
            raise HTTPException(status_code=502, detail=f"微信登录换取会话失败: {detail}")
        except httpx.HTTPError:
            raise HTTPException(status_code=502, detail="微信登录服务连接失败")

        payload = response.json() if response.content else {}
        if int(payload.get("errcode") or 0) != 0:
            detail = self._read_wechat_error_detail(payload)
            raise HTTPException(status_code=400, detail=f"微信登录换取会话失败: {detail}")

        openid = str(payload.get("openid") or "").strip()
        session_key = str(payload.get("session_key") or "").strip()
        unionid = str(payload.get("unionid") or "").strip() or None

        if not openid or not session_key:
            raise HTTPException(status_code=400, detail="微信登录换取会话失败: 缺少 openid 或 session_key")

        return {
            "openid": openid,
            "session_key": session_key,
            "unionid": unionid,
        }

    async def _fetch_phone_number_from_wechat(self, code: str) -> str:
        appid = str(settings.WECHAT_MINI_APPID or "").strip()
        secret = str(settings.WECHAT_MINI_SECRET or "").strip()
        if not appid or not secret:
            raise HTTPException(status_code=503, detail="微信小程序手机号服务未配置")

        access_token = await self._fetch_wechat_access_token(appid=appid, secret=secret)
        endpoint = f"{str(settings.WECHAT_MINI_API_BASE_URL).rstrip('/')}/wxa/business/getuserphonenumber"

        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(connect=10.0, read=15.0, write=15.0, pool=10.0)
            ) as client:
                response = await client.post(
                    endpoint,
                    params={"access_token": access_token},
                    json={"code": code},
                )
                response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            detail = self._read_wechat_error_detail(exc.response)
            raise HTTPException(status_code=502, detail=f"微信手机号授权失败: {detail}")
        except httpx.HTTPError:
            raise HTTPException(status_code=502, detail="微信手机号授权服务连接失败")

        payload = response.json() if response.content else {}
        if int(payload.get("errcode") or 0) != 0:
            detail = self._read_wechat_error_detail(payload)
            raise HTTPException(status_code=400, detail=f"微信手机号授权失败: {detail}")

        phone_info = payload.get("phone_info") or {}
        normalized_phone = str(
            phone_info.get("purePhoneNumber") or phone_info.get("phoneNumber") or ""
        ).strip()
        if not normalized_phone:
            raise HTTPException(status_code=400, detail="微信未返回手机号")
        return normalized_phone

    async def _fetch_wechat_access_token(self, *, appid: str, secret: str) -> str:
        endpoint = f"{str(settings.WECHAT_MINI_API_BASE_URL).rstrip('/')}/cgi-bin/token"
        params = {
            "grant_type": "client_credential",
            "appid": appid,
            "secret": secret,
        }

        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(connect=10.0, read=15.0, write=15.0, pool=10.0)
            ) as client:
                response = await client.get(endpoint, params=params)
                response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            detail = self._read_wechat_error_detail(exc.response)
            raise HTTPException(status_code=502, detail=f"微信 access_token 获取失败: {detail}")
        except httpx.HTTPError:
            raise HTTPException(status_code=502, detail="微信 access_token 服务连接失败")

        payload = response.json() if response.content else {}
        if int(payload.get("errcode") or 0) != 0:
            detail = self._read_wechat_error_detail(payload)
            raise HTTPException(status_code=400, detail=f"微信 access_token 获取失败: {detail}")

        access_token = str(payload.get("access_token") or "").strip()
        if not access_token:
            raise HTTPException(status_code=400, detail="微信 access_token 获取失败: empty access_token")
        return access_token

    async def _activate_new_user_by_invite(
        self,
        *,
        openid: str,
        unionid: str | None = None,
        session_key: str = "",
        invite_code: str | None,
        profile: dict,
        alias: str | None,
        phone: str | None,
    ) -> User:
        normalized_invite_code = str(invite_code or "").strip().upper()
        alias_value = str(alias or "").strip() or str((profile or {}).get("nickname") or "").strip()
        openid_suffix = openid[-6:].upper()
        username = await self._generate_wechat_username(openid_suffix)
        email = f"wechat_{openid_suffix.lower()}@cylonai.cn"

        user_input = UserCreate(
            email=email,
            username=username,
            alias=alias_value or f"微信用户{openid_suffix}",
            phone=str(phone or "").strip() or None,
            password=openid,
            is_active=True,
            is_superuser=False,
            role_ids=[],
            dept_id=0,
        )

        if normalized_invite_code:
            try:
                created_user, _reward_summary = await user_controller.register_user_with_invite(
                    user_input=user_input,
                    invite_code=normalized_invite_code,
                    registration_source="wechat_invite",
                )
            except HTTPException as exc:
                if exc.status_code != 400:
                    raise
                created_user, _reward_summary = await user_controller.register_user_without_invite(
                    user_input=user_input,
                    registration_source="wechat_quick",
                )
        else:
            created_user, _reward_summary = await user_controller.register_user_without_invite(
                user_input=user_input,
                registration_source="wechat_quick",
            )

        await self._bind_identity_to_user(
            openid=openid,
            unionid=unionid,
            session_key=session_key,
            user_id=created_user.id,
            profile=profile or {},
        )
        return created_user

    async def _bind_identity_to_user(
        self,
        *,
        openid: str,
        unionid: str | None,
        session_key: str,
        user_id: int,
        profile: dict,
    ) -> None:
        identity = await self._get_identity_by_wechat(openid=openid, unionid=unionid)
        if identity:
            identity.user_id = user_id
            identity.unionid = unionid or identity.unionid
            identity.profile = profile
            identity.session_key = session_key
            identity.last_login_at = datetime.now()
            await identity.save()
            return

        await WechatIdentity.create(
            openid=openid,
            unionid=unionid,
            user_id=user_id,
            session_key=session_key,
            profile=profile,
            last_login_at=datetime.now(),
        )

    async def _get_identity_by_wechat(self, *, openid: str, unionid: str | None = None):
        identity = await WechatIdentity.filter(openid=openid).first()
        if identity:
            return identity
        if unionid:
            return await WechatIdentity.filter(unionid=unionid).first()
        return None

    async def _generate_wechat_username(self, suffix: str) -> str:
        candidate = f"wx_{suffix}"
        index = 1
        while await user_controller.get_by_username(candidate):
            index += 1
            candidate = f"wx_{suffix}_{index}"
        return candidate

    def _create_session_token(self, *, openid: str, unionid: str | None, session_key: str, profile: dict) -> str:
        exp = datetime.now(timezone.utc) + timedelta(minutes=self.session_expire_minutes)
        payload = {
            "scope": "wechat_activation",
            "openid": openid,
            "unionid": unionid,
            "session_key": session_key,
            "profile": profile,
            "exp": exp,
        }
        return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

    def _decode_session_token(self, token: str) -> dict:
        normalized = str(token or "").strip()
        if not normalized:
            raise HTTPException(status_code=400, detail="微信会话无效")
        try:
            payload = jwt.decode(normalized, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="微信激活会话已过期")
        except jwt.DecodeError:
            raise HTTPException(status_code=401, detail="微信激活会话无效")

        if payload.get("scope") != "wechat_activation":
            raise HTTPException(status_code=401, detail="微信激活会话无效")
        return payload

    def _create_user_token(self, user: User) -> str:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
        return create_access_token(
            data=JWTPayload(
                user_id=user.id,
                username=user.username,
                is_superuser=user.is_superuser,
                exp=expire,
            )
        )

    async def _serialize_user(self, user: User) -> dict:
        data = await user.to_dict(exclude_fields=["password"])
        data["roles"] = data.get("roles") or []
        return data

    @staticmethod
    def _read_wechat_error_detail(payload) -> str:
        if hasattr(payload, "json"):
            try:
                data = payload.json()
            except ValueError:
                data = {}
        else:
            data = payload if isinstance(payload, dict) else {}

        errcode = data.get("errcode")
        errmsg = str(data.get("errmsg") or "").strip()
        if errcode not in (None, "") and errmsg:
            return f"{errcode}: {errmsg}"
        if errmsg:
            return errmsg
        if errcode not in (None, ""):
            return str(errcode)
        return "unknown wechat error"


wechat_auth_controller = WechatAuthController()
