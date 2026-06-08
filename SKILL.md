---
name: follow-news-delivery
description: AI 科技日报自动生成+微信投递 — Claude Code cron + OpenClaw MCP 全流程方案
metadata:
  openclaw:
    tools: ["read", "write", "exec"]
    env: []
    files: []
---

# follow-news-delivery

AI 科技日报的**生成 + 投递**一站式方案。配合 [follow-news](https://github.com/tangwz/follow-news) 技能使用。

## 依赖

- [follow-news](https://github.com/tangwz/follow-news) skill v3.18+（SkillHub 安装）
- Python 3（数据采集管道）
- Claude Code（生成 + 投递调度）
- OpenClaw gateway + weixin 插件（微信通道）

## 架构

```
Claude Code cron (7:00 AM, Anthropic 端点)
  ├─ scripts/pipeline.sh     → 163源7层数据采集
  ├─ Claude 撰写日报          → 按 config/digest-rules.md 格式
  ├─ 双存档                  → daily-digest.md + archive/
  └─ messages_send MCP       → 微信投递
```

## 快速开始

### 1. 安装 follow-news skill

```bash
skillhub install follow-news
```

### 2. 复制配置文件

```bash
cp config/sources.json ~/.claude/follow-news/config/follow-news-sources.json
cp config/topics.json ~/.claude/follow-news/config/follow-news-topics.json
cp config/digest-rules.md ~/.claude/follow-news/digest-rules.md
```

### 3. 安装管道脚本

```bash
cp scripts/pipeline.sh ~/.openclaw/scripts/follow-news-pipeline.sh
chmod +x ~/.openclaw/scripts/follow-news-pipeline.sh
```

### 4. 创建 Claude Code cron

在 Claude Code 中执行（或手动写入 `scheduled_tasks.json`）：

```
CronCreate: 0 7 * * *, durable=true
Prompt: 见 cron/cron-prompt.txt
```

### 5. 投递

唯一可用方式：`mcp__openclaw__messages_send`

```
session_key: agent:main:openclaw-weixin:direct:<your_wechat_id>@im.wechat
```

## 重要约束

- **只用 Anthropic 端点**：DeepSeek v4-pro 在 OpenAI 端点的 agent session 中会卡死+截断
- **投递只用 messages_send**：broadcast 无 contextToken，agent --deliver 走模型截断
- 详见 `docs/pitfalls.md`

## 文件说明

| 文件 | 用途 |
|------|------|
| `scripts/pipeline.sh` | 管道采集+提取去重，exit code 驱动 |
| `scripts/send_to_wechat.py` | CLI 投递脚本（备用） |
| `config/sources.json` | 自定义 GitHub 监控源 |
| `config/topics.json` | 话题定义（搜索词/过滤器） |
| `config/digest-rules.md` | 日报格式规则（排序/💡解读格式） |
| `cron/cron-prompt.txt` | Claude Code cron prompt 模板 |
| `docs/architecture.md` | 完整架构文档 |
| `docs/pitfalls.md` | 踩坑记录 |
