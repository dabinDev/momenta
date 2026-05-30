# 管理端小程序用户可见性 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让管理后台用户管理页正确显示微信小程序用户来源与微信绑定状态。

**Architecture:** 后端在用户列表和详情接口上补齐派生展示字段，前端只消费这些字段并增强列表与详情抽屉展示，不改现有用户管理主流程。

**Tech Stack:** FastAPI, Tortoise ORM, Vue 3, Naive UI, unittest

---

### Task 1: 后端接口补齐小程序用户派生字段

**Files:**
- Modify: `E:\FlutterProject\momenta\backend\app\api\v1\users\users.py`
- Test: `E:\FlutterProject\momenta\backend\tests\test_user_admin_api.py`

- [ ] 写失败测试，断言 `/user/list` 和 `/user/get` 返回 `registration_source_label`、`is_wechat_user`、`wechat_bound`、`wechat_identity`
- [ ] 运行测试确认当前实现失败
- [ ] 在用户接口中补齐微信身份摘要和来源标签
- [ ] 重新运行后端测试确认通过

### Task 2: 管理端用户页展示增强

**Files:**
- Modify: `E:\FlutterProject\momenta\frontend\src\views\system\user\index.vue`

- [ ] 调整来源标签映射，区分普通注册、邀请码注册、微信快捷注册、微信邀请注册、后台创建
- [ ] 在表格中增加来源/微信绑定展示位
- [ ] 在详情抽屉中增加微信绑定状态和身份摘要
- [ ] 清理编辑/更新时不应提交的只读字段

### Task 3: 验证

**Files:**
- Verify only

- [ ] 运行后端单测
- [ ] 运行管理端构建校验
- [ ] 汇总结论与剩余风险
