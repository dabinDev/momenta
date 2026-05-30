# Wechat Activation Optional Invite Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让小程序微信快捷注册支持“邀请码非必填”，并将昵称/手机号切换为微信官方能力优先。

**Architecture:** 后端保留微信登录与激活主链路，但将邀请码改成可选输入。填写正确邀请码时才绑定邀请关系与积分奖励；未填写或填写无效邀请码时仍可注册成功，只是不参与邀请奖励。前端激活页改成“邀请码可跳过 + 微信昵称自动带入 + 微信手机号授权优先”。

**Tech Stack:** FastAPI、现有微信认证控制器、Node 内置测试、微信小程序原生页面与事件。

---

### Task 1: 锁定后端可选邀请码行为

**Files:**
- Modify: `backend/tests/test_wechat_auth_controller.py`
- Modify: `backend/app/controllers/wechat_auth.py`
- Modify: `backend/app/controllers/user.py`

- [ ] 新增失败测试，覆盖“无邀请码也能完成微信注册”与“有邀请码才走邀请奖励”的行为。
- [ ] 运行后端单测，确认先失败。
- [ ] 最小改动实现可选邀请码注册逻辑。
- [ ] 重新运行后端单测确认通过。

### Task 2: 锁定小程序激活页行为

**Files:**
- Modify: `momenta-mini/tests/login-page.test.js`
- Modify: `momenta-mini/utils/wechat-auth.js`
- Modify: `momenta-mini/pages/login/index.js`

- [ ] 新增失败测试，覆盖“邀请码可为空提交”“手机号优先来自微信授权态”。
- [ ] 运行小程序登录页相关测试，确认先失败。
- [ ] 最小改动实现新的提交 payload 和页面状态。
- [ ] 重新运行小程序相关测试确认通过。

### Task 3: 重构激活页 UI

**Files:**
- Modify: `momenta-mini/pages/login/index.wxml`
- Modify: `momenta-mini/pages/login/index.wxss`

- [ ] 去掉昵称手输主路径，改成微信昵称展示态。
- [ ] 手机号改成微信授权获取按钮与已获取状态。
- [ ] 邀请码改成可跳过字段，并补充“不填则无积分活动”的说明。

### Task 4: 回归验证

**Files:**
- Verify: `backend/tests/test_wechat_auth_controller.py`
- Verify: `momenta-mini/tests/login-page.test.js`
- Verify: `momenta-mini/tests/wechat-auth.test.js`
- Verify: `momenta-mini/tests/ui.test.js`

- [ ] 跑后端与小程序相关测试，确认改动无回归。
- [ ] 整理差异，为下一步真机联调做准备。
