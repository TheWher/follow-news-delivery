#!/usr/bin/env python3
"""Send daily digest to WeChat via openclaw message broadcast (no model)."""
import subprocess, sys

msg_file = sys.argv[1] if len(sys.argv) > 1 else '/mnt/c/Users/YOUR_USER/.claude/follow-news/daily-digest.md'

with open(msg_file, encoding='utf-8') as f:
    msg = f.read()

result = subprocess.run(
    ['openclaw', 'message', 'broadcast',
     '--channel', 'openclaw-weixin',
     '--account', 'YOUR_BOT_ACCOUNT_ID',
     '--targets', 'YOUR_WECHAT_OPENID@im.wechat',
     '--message', msg,
     '--json'],
    capture_output=True, text=True, timeout=30,
    env={'PATH': '/home/YOUR_USER/local/nodejs/bin:/home/YOUR_USER/.local/bin:/usr/local/bin:/usr/bin:/bin',
         'HOME': '/home/YOUR_USER'}
)

if result.returncode == 0:
    import json
    data = json.loads(result.stdout)
    r = data['payload']['results'][0]
    print(f"OK: {r['ok']} | msgId={r['result']['result']['messageId']} | via={r['result']['via']}")
else:
    print('FAILED:', result.stderr[:300])
    sys.exit(1)
