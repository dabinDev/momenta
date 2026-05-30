# Mini Program Full Flow Coverage Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为小程序端与对应后端补齐核心业务链路覆盖，包括邀请注册、快捷登录、手机号绑定、AI 视频生成、历史记录、用户信息修改等流程。

**Architecture:** 先基于现有页面模块、工具函数和后端控制器盘点测试覆盖缺口，再用 Node 内置测试与 Python unittest 按流程补回归用例。缺口较大的流程先补最小实现，再跑组合验证，最后明确哪些仍需真机或线上联调。

**Tech Stack:** 微信小程序原生页面、Node 内置测试、FastAPI、Python unittest、现有 `authStore` / `api` / controller 结构。

---

### Task 1: 认证与邀请链路

**Files:**
- Modify: `momenta-mini/tests/login-page.test.js`
- Modify: `momenta-mini/tests/wechat-auth.test.js`
- Modify: `backend/tests/test_wechat_auth_controller.py`
- Modify: `momenta-mini/pages/login/index.js`
- Modify: `backend/app/controllers/wechat_auth.py`
- Modify: `backend/app/api/v1/wechat/wechat.py`
- Modify: `backend/app/schemas/wechat_auth.py`
- Modify: `backend/app/settings/config.py`

- [ ] 覆盖分享邀请码进入、邀请码可选、无邀请码注册、手机号授权态、登录后回跳。
- [ ] 增加微信手机号正式后端接口设计与测试兜底。
- [ ] 跑失败测试确认缺口真实存在。
- [ ] 实现缺失逻辑并重新跑通过。

### Task 2: AI 视频生成链路

**Files:**
- Modify: `momenta-mini/tests/create-task.test.js`
- Modify: `momenta-mini/pages/create/index.js`
- Modify: `backend/tests/` 下新建或扩展任务相关测试
- Modify: `backend/app/api/tasks.py` 或相关 controller（如有缺口）

- [ ] 覆盖游客拦截、AI 校准、提示词生成、创建任务 payload、积分校验、提交后任务状态更新。
- [ ] 若后端工作台或任务接口存在缺口，补最小实现。

### Task 3: 历史记录链路

**Files:**
- Create or Modify: `momenta-mini/tests/history-page.test.js`
- Modify: `momenta-mini/pages/history/index.js`
- Modify: `backend/tests/` 下任务列表/摘要相关测试

- [ ] 覆盖登录拦截、筛选、分页、重试、删除、清空、预览下载入口。
- [ ] 确认后端任务摘要与分页数据结构满足前端使用。

### Task 4: 用户信息链路

**Files:**
- Create or Modify: `momenta-mini/tests/profile-page.test.js`
- Modify: `momenta-mini/pages/profile/index.js`
- Modify: `backend/tests/` 下用户资料接口测试
- Modify: `backend/app/controllers/user.py` 或 `backend/app/api/v1/base/base.py`（如有缺口）

- [ ] 覆盖资料加载、资料校验、保存成功回退、手机号字段兼容。
- [ ] 如需支持微信资料同步后的字段策略，补对应逻辑。

### Task 5: 综合回归

**Files:**
- Verify: `momenta-mini/tests/*.test.js`
- Verify: `backend/tests/*.py`

- [ ] 跑小程序相关测试全集。
- [ ] 跑后端相关测试全集。
- [ ] 汇总自动化已覆盖项、仍需真机验证项、仍需线上验证项。

### Task 6: 界面设计与视觉验收

**Files:**
- Review: `momenta-mini/pages/launch/index.wxml`
- Review: `momenta-mini/pages/login/index.wxml`
- Review: `momenta-mini/pages/create/index.wxml`
- Review: `momenta-mini/pages/history/index.wxml`
- Review: `momenta-mini/pages/settings/index.wxml`
- Review: `momenta-mini/pages/profile/index.wxml`
- Review: `momenta-mini/pages/invite/index.wxml`

- [ ] 检查所有核心页面的视觉层次是否清晰：标题、主按钮、辅助信息、表单区不能抢重心。
- [ ] 检查蓝色科技风是否统一：渐变、卡片、阴影、按钮、图标不能出现风格断层。
- [ ] 检查游客态与登录态页面是否都自然：不能出现功能可点但视觉上像禁用、也不能出现解释文案过多压住主流程。
- [ ] 检查表单页是否足够轻：输入框数量、按钮数量、说明文字长度要控制，避免重新变成“传统注册页”。
- [ ] 检查创建页、历史页、个人页在小程序窄屏下的留白、换行、按钮高度和卡片间距是否合理。
- [ ] 输出一份视觉验收结论：通过项、需要继续精修的页面、建议优先级。
