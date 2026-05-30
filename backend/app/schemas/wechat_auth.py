from pydantic import BaseModel, Field


class WechatLoginRequest(BaseModel):
    code: str = Field(description="Mini program login code", min_length=1)
    profile: dict | None = Field(default=None, description="Optional WeChat profile snapshot")
    invite_code: str | None = Field(default=None, description="Optional invite code from share link")


class WechatBindAccountRequest(BaseModel):
    session_token: str = Field(description="Temporary WeChat activation token", min_length=1)
    username: str = Field(description="Existing platform username", min_length=1, max_length=20)
    password: str = Field(description="Existing platform password", min_length=6)


class WechatActivateInviteRequest(BaseModel):
    session_token: str = Field(description="Temporary WeChat activation token", min_length=1)
    invite_code: str | None = Field(default=None, description="Invite code")
    alias: str | None = Field(default=None, description="Display alias", max_length=30)
    phone: str | None = Field(default=None, description="Phone", max_length=20)


class WechatPhoneBindRequest(BaseModel):
    session_token: str = Field(description="Temporary WeChat activation token", min_length=1)
    code: str | None = Field(default=None, description="WeChat phone authorization code")
    phone_number: str | None = Field(default=None, description="Fallback phone number", max_length=20)
