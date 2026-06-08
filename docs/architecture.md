---
name: follow-news-setup
description: 每日科技日报推送到微信 Bot 的完整配置和工作流
metadata: 
  node_type: memory
  type: project
  originSessionId: b22c73b1-83a0-4ee4-81ba-c1526bdc2a0d
---

用户每天自动收到 AI 科技日报微信推送。**2026-06-08 重构为 WSL2 统一架构**，不再依赖 Windows 侧 Claude Code cron。

## 路径

| 用途 | Windows 路径 | WSL2 路径 |
|------|-------------|----------|
| 技能源码 | `C:\Users\A2260\skills\follow-news` | `/mnt/c/Users/YOUR_USER/skills/follow-news/` |
| 工作区 | `C:\Users\A2260\.claude\follow-news` | `/mnt/c/Users/YOUR_USER/.claude/follow-news/` |
| 用户配置 | `config/follow-news-sources.json` `config/follow-news-topics.json` | 同上 |
| 存档 | `archive/follow-news/daily-YYYY-MM-DD.md` | 同上 |
| 锁文件 | `.generating` `.delivered-YYYY-MM-DD` `.missed` | 同上 |

## 架构：WSL2 统一 Cron（v4，2026-06-08）

**单一 Cron Job** `follow-news-daily`，每 10 分钟触发（7:00-12:50 北京），在**同一个 Agent Session 内**完成生成+投递：

```
*/10 7-12 * * *  →  Agent 唤醒
  ├─ 步骤 0：防重复检查
  │   ├─ .delivered-YYYY-MM-DD 存在 → 今日已投递，结束
  │   └─ .generating 存在且 < 90min → 另一进程生成中，结束
  ├─ 步骤 1：检查现有日报
  │   └─ daily-digest.md 日期 = 今天 → 跳到步骤 5（直接投递）
  ├─ 步骤 2：数据采集（stdout → /tmp/td-pipeline.log 防 OOM）
  │   └─ run-pipeline.py --hours 48 --freshness pd → /tmp/td-merged.json
  ├─ 步骤 3：Python 提取去重 → /tmp/td-articles.json
  ├─ 步骤 4：Claude 撰写日报（精简 💡解读）→ daily-digest.md + archive
  └─ 步骤 5：投递微信 + 创建 .delivered 标记
```

**关键设计决策**：
- **为什么移到 WSL2**：Windows Claude Code cron 只在 Claude Code 运行时触发，PC 延迟开机则永远错过。WSL2 systemd 随 Windows 启动，即使未登录也能触发 cron。
- **为什么每 10 分钟**：PC 任意时间开机（7:00-12:50），最多 10 分钟内开始生成。生成完成后立即投递，不等固定时间。
- **为什么同一 Session**：避免生成和投递之间的协调问题（轮询、状态传递）。生成完直接投递，一气呵成。
- **防 OOM**：管道 stdout 重定向到文件，不在网关内存中缓冲。

## 遗漏检查（check-missed.sh）

```bash
#!/bin/bash
# 检查今日日报是否存在，不存在则标记错过
TODAY=$(date +%Y-%m-%d)
DIGEST="/mnt/c/Users/YOUR_USER/.claude/follow-news/daily-digest.md"
FLAG="/mnt/c/Users/YOUR_USER/.claude/follow-news/.missed"

if [ -f "$DIGEST" ] && grep -q "$TODAY" "$DIGEST" 2>/dev/null; then
    rm -f "$FLAG"
else
    echo "$TODAY" > "$FLAG"
fi
```

此脚本可被外部监控调用，检测当天日报是否已生成。

## 微信投递参数

- Channel: `openclaw-weixin`
- Bot account: `YOUR_BOT_ACCOUNT_ID`
- Recipient: `YOUR_WECHAT_OPENID@im.wechat`
- Session ID: `td_deliver_1`

## WSL2 Cron 作业（follow-news-daily）

- **调度**: `*/10 7-12 * * *` Asia/Shanghai（每 10 分钟，7:00 AM - 12:50 PM）
- **操作**: 检查 → 未生成则生成 → 投递到微信 → 标记 .delivered
- **超时**: 5400 秒（90 分钟，覆盖管道 ~60min + 撰写 ~10min）
- **工具**: Read + Write + Exec
- **防重复**: `.generating`（生成中锁）+ `.delivered-YYYY-MM-DD`（已投递标记）

## 备选投递脚本（send_to_wechat.py）

当日报延迟生成后，手动运行 `send_to_wechat.py` 通过 `openclaw agent` CLI 补投到微信。
脚本从 `tmp-msg-1.txt` 读取消息，添加"原样输出"指令前缀，30s 超时。

## 自定义配置

### follow-news-sources.json
精简了 GitHub 监控源：
- **移除**: linux-github, rust-github, picoclaw-github, moltworker-github, nanobot-github, hermes-agent-github
- **保留并优先**: Browser Use (browser-use/browser-use), OpenHands (All-Hands-AI/OpenHands), Cline (cline/cline), LangGraph (langchain-ai/langgraph)

### follow-news-topics.json（v2.5.0）
5 个话题板块：LLM/大模型、AI Agent/智能体、KOL/观点、Hacker News/热榜、Tech Industry/产业动态
每个话题定义了搜索查询、Twitter 查询、必含/排除关键词、展示限制。

## 关键约束

- 只报告过去 1-2 天的新闻
- 中文输出，专业术语保留英文
- 每条必须有可点击源链接
- 去重: 相同事件只保留最权威来源
- 适合微信阅读，但不过度限制长度（宁缺毋滥）
- 不要暴露内部评分/路径等技术细节
- 每条必须有 💡 1 句解读：做了什么 + 什么影响 + 可以怎么用（精炼，不写长段落）

## 依赖

- follow-news skill v3.18.0（SkillHub 安装）
- Python 3（数据采集管道）
- OpenClaw gateway（微信通道投递）
- WSL2 systemd cron（生成调度 + 投递，不再依赖 Windows Claude Code）

**Why:** 用户每天收到 AI 科技日报微信推送。2026-06-08 从双端（Windows 生成 + WSL2 投递）重构为 WSL2 统一架构，解决延迟开机丢日报和投递太慢的问题。

**How to apply:** 诊断微信 Bot 日报问题时：① 检查 `.generating` 是否卡死（>90min）→ 删除之；② 检查 `.delivered-YYYY-MM-DD` 确认投递状态；③ 管道日志在 `/tmp/td-pipeline.log`。修改规则时直接编辑 `jobs.json` 中 `follow-news-daily` 的 message 字段。新增监控源编辑 `config/*.json`。
