# Momenta Mini Login Page Refresh Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将小程序登录页重构为单主流程卡片，并在需要时按需展开邀请码激活区。

**Architecture:** 保留现有微信登录与邀请码激活接口，只重组前端页面结构与交互状态。先用测试锁定“默认单入口、需要时展开、减少打断提示”，再改登录页逻辑与样式，最后跑小程序测试回归。

**Tech Stack:** 微信小程序原生页面、Node 内置测试、现有 `authStore` 与 `api` 模块。

---

### Task 1: 锁定登录页交互行为

**Files:**
- Modify: `momenta-mini/tests/login-page.test.js`
- Modify: `momenta-mini/pages/login/index.js`

- [ ] 补充测试，覆盖默认不展开激活区、手动展开邀请码区、微信登录进入激活分支时不再弹干扰 Toast。
- [ ] 运行登录页相关测试，确认先失败。
- [ ] 实现最小状态逻辑改动让测试通过。
- [ ] 再次运行登录页相关测试确认通过。

### Task 2: 重构登录页结构与视觉

**Files:**
- Modify: `momenta-mini/pages/login/index.wxml`
- Modify: `momenta-mini/pages/login/index.wxss`

- [ ] 将页面改为单主流程卡片布局。
- [ ] 保留微信一键登录主按钮，邀请码信息改成辅助状态展示。
- [ ] 将邀请码激活区改为按需展开表单，只保留必要字段。
- [ ] 对齐赛隆视创现有蓝色科技风样式。

### Task 3: 回归验证

**Files:**
- Verify: `momenta-mini/tests/login-page.test.js`
- Verify: `momenta-mini/tests/ui.test.js`
- Verify: `momenta-mini/tests/wechat-auth.test.js`

- [ ] 运行相关测试，确认登录页重构未破坏现有认证链路。
- [ ] 检查工作区改动，准备继续后续联调。
