---
name: deepseek-openclaw-pitfalls
description: DeepSeek v4-pro 在 OpenClaw 网关中的致命限制及 AI 简讯投递踩坑全记录
metadata: 
  node_type: memory
  type: feedback
  tags: 
    - deepseek
    - openclaw
    - weixin
    - delivery
    - cron
    - model-limits
  originSessionId: debceffb-fe23-4b76-8566-5f1cd1a58f7d
---

## 核心发现

**DeepSeek v4-pro 只能通过 Anthropic 兼容端点（`api.deepseek.com/anthropic`）正常工作。OpenAI 兼容端点（`api.deepseek.com/v1`）在 OpenClaw agent session 中有两个致命缺陷。**

## 踩坑清单

### 坑 1：Cron Prompt 编辑陷阱

**现象**：编辑了 `cron-prompt.txt`，cron 行为完全不变。

**根因**：Claude Code cron 的 prompt 是**内联存储**在 `scheduled_tasks.json` 中的，与外部文件无关。`CronCreate` 创建时复制了一份 prompt，之后外部文件修改不影响已创建的 cron。

**教训**：
- 修改 cron 行为 → 直接编辑 `scheduled_tasks.json` 或用 `CronDelete` + `CronCreate` 重建
- 不要依赖外部 prompt 文件来"驱动" cron
- 验证 cron 是否生效：检查 `lastFiredAt` 和输出文件时间戳

### 坑 2：Model Call 无限挂起

**现象**：OpenClaw cron/agent session 中 `model_call` 永远不返回，gateway 在 377 秒后 abort。

**日志特征**：
```
[cron] Thinking level "medium" is not supported for deepseek/deepseek-v4-pro; downgrading to "off".
[diagnostic] stalled session: reason=active_work_without_progress activeWorkKind=model_call
[diagnostic] stuck session recovery: action=abort_embedded_run
```

**根因**：DeepSeek v4-pro 通过 OpenAI 兼容端点（`api.deepseek.com/v1`）时，agent session 的模型调用无限挂起。Claude Code 使用 Anthropic 端点（`api.deepseek.com/anthropic`）正常。

**教训**：
- OpenClaw cron/agent **不能**用 DeepSeek v4-pro 做复杂模型推理
- 生成类任务走 Claude Code（Anthropic 端点）
- OpenClaw 仅用于不需要模型推理的操作

### 坑 3：模型输出严重截断

**现象**：模型响应始终只有 89 字符，无论请求多长（完整日报 3771 字符）。

**测试结果**：
| 测试 | 输出长度 |
|------|---------|
| 输出日报文件内容 | 89 chars |
| 用 Read 工具读文件再输出 | 89 chars |
| 用 exec cat 再输出 | 89 chars |
| 数 1 到 100 | 291 chars ✅ |
| 切换到 Anthropic provider 再试 | 89 chars（仍然截断！） |

**根因**：模型拒绝输出文件原文内容（"lazy evaluation"）。但对自主生成的内容（如数数），可以输出 291+ 字符。

**教训**：
- **不要让模型输出预写好的长内容** — 模型会截断
- 模型可以自主生成中等长度内容（~300 chars），但不够日报用
- 这个问题与 API 端点类型无关，Anthropic provider 也不行

### 坑 4：broadcast 投递无声失败

**现象**：`openclaw message broadcast --channel openclaw-weixin` 返回 `"ok": true`，但微信收不到。

**WeChat 日志**：
```
sendWeixinOutbound: contextToken missing for to=o9cq80w..., sending without context
```

**根因**：WeChat 公众号 API 要求 `contextToken`（从用户最近消息获取）。`broadcast` 由 core 处理，weixin 插件没有参与，拿不到 contextToken。微信 API 静默丢弃无 contextToken 的消息。

**教训**：
- `broadcast` 不支持 `openclaw-weixin` 通道
- WeChat 投递必须走有 contextToken 的路径

### 坑 5：agent --deliver 双重失败

**现象**：`openclaw agent --channel weixin --deliver --message "输出：..." ` 既受模型挂起影响，又受输出截断影响。

**根因**：`--deliver` 将消息发给 agent → agent 调模型 → 模型挂起或截断。两个坑叠加。

**教训**：
- `agent --deliver` = 走模型 = 受所有模型限制
- 不适合投递长内容

### 坑 6：Anthropic Provider 切换不能解决截断

**现象**：将 OpenClaw 的 DeepSeek provider 从 `openai-completions` 切换到 `anthropic-messages`（指向 `api.deepseek.com/anthropic`），截断问题依旧。

**配置**：
```json
"anthropic": {
  "baseUrl": "https://api.deepseek.com/anthropic",
  "api": "anthropic-messages",
  "models": [{"id": "deepseek-v4-pro", ...}]
}
```

**根因**：截断是模型行为，不是 API 格式问题。DeepSeek v4-pro 在任何端点的 agent session 中都拒绝输出长文件内容。

## ✅ 唯一可行方案

**投递**：`mcp__openclaw__messages_send`
- session_key: `agent:main:openclaw-weixin:direct:YOUR_WECHAT_OPENID@im.wechat`
- 绕过模型，direct send，469ms 送达
- 使用已有会话的 contextToken

**生成**：Claude Code（Anthropic 端点）
- CronCreate 定时触发
- 管道脚本 → 模型撰写 → 双存档 → MCP 投递

## 架构演进

| 版本 | 生成 | 投递 | 结果 |
|------|------|------|------|
| v1 原始 | Windows cron 硬编码 Python | WSL2 cron 7:05 | 无💡解读 |
| v2 | cron-prompt.txt（未接入）| 手动 | 高质量但需手动 |
| v3 | Windows cron 模型撰写 | WSL2 cron 8:30 | 双重消息 |
| v4 | WSL2 统一 cron 模型撰写 | 同 session | 模型卡死 |
| v5 | Claude Code cron | systemd timer | broadcast 无声 |
| v6 ✅ | Claude Code cron | messages_send MCP | 正常工作 |

**Why:** 排查 AI 简讯投递失败过程中发现的一系列 DeepSeek + OpenClaw 交互问题。每个问题都是通过观察日志 + 隔离测试定位的。

**How to apply:** 
- AI 简讯相关 = 用 `messages_send` 投递，用 Claude Code cron 生成
- 任何 OpenClaw agent 任务 = 不要用 DeepSeek v4-pro，或接受输出限制
- WeChat 投递 = 只用 `messages_send`，不要用 broadcast 或 agent --deliver
- 修改 cron = 直接编辑 JSON，不要依赖外部文件
