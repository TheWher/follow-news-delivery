# follow-news-delivery

AI 科技日报自动生成+微信投递方案。配合 [follow-news](https://github.com/tangwz/follow-news) skill 使用。

## 功能

- 163源7层管道自动采集
- Claude 智能撰写日报（含 💡 解读）
- 微信自动投递（每日 7:00 AM）
- 延迟开机自动补推
- 精简 💡 解读格式（做了什么 + 影响 + 用法）

## 架构

```
Claude Code cron (7:00 AM, Anthropic endpoint)
  ├─ pipeline.sh → 163 sources → /tmp/td-merged.json
  ├─ Claude composes digest (per digest-rules.md)
  ├─ Archive to daily-digest.md + archive/
  └─ messages_send MCP → WeChat delivery
```

## 依赖

- [follow-news](https://github.com/tangwz/follow-news) v3.18+ (via SkillHub)
- Python 3
- Claude Code
- OpenClaw gateway + weixin plugin

## 快速开始

### 1. 安装 follow-news

```bash
skillhub install follow-news
```

### 2. 复制配置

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

### 4. 配置 Claude Code cron

在 Claude Code 中执行，或手动添加到 `scheduled_tasks.json`：

```
CronCreate: 0 7 * * *, durable=true
Prompt: 见 cron/cron-prompt.txt
```

修改 prompt 中的路径和 session_key 为你的实际值。

### 5. 投递

唯一可用方式：`mcp__openclaw__messages_send`

```
session_key: agent:main:openclaw-weixin:direct:YOUR_WECHAT_OPENID@im.wechat
```

## ⚠️ 重要约束

- **只用 Anthropic 端点**：DeepSeek v4-pro 在 OpenAI 端点的 agent session 中会卡死+截断
- **投递只用 messages_send MCP**：broadcast 无 contextToken，agent --deliver 走模型截断
- 详见 [docs/pitfalls.md](docs/pitfalls.md)

## 自定义

### GitHub 监控源

编辑 `config/sources.json`，添加/移除 GitHub 仓库监控。

### 话题定义

编辑 `config/topics.json`，修改搜索查询、展示限制等。

### 日报格式

编辑 `config/digest-rules.md`，修改排序规则、💡 解读格式等。

## License

MIT
