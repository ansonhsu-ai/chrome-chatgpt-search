# Chrome ChatGPT Search

An OpenClaw skill that uses your **logged-in ChatGPT session in Chrome** to run real web-search-enabled prompts through Chrome DevTools MCP.

Instead of substituting direct search APIs, this skill is for cases where you explicitly want **ChatGPT itself** to search the web in your signed-in browser session.

## Why this skill exists

This skill is useful when you want:

- ChatGPT's own web-search experience rather than direct `web_search`
- results produced inside your signed-in ChatGPT account/session
- a browser-mediated **second opinion** with source-backed synthesis
- a repeatable local workflow using your dedicated CDP Chrome setup

It is **not** the default tool for routine lookups. If you just want the fastest direct answer from the web, normal web tools are usually better.

## How it works

1. Connect to your CDP-enabled Chrome session
2. Open or focus ChatGPT
3. Take a fresh snapshot
4. Explicitly enable **Search mode** in the UI
5. Fill the prompt box and submit
6. Wait for completion using UI-state polling
7. Return what ChatGPT actually produced

## Local environment assumptions

Validated local setup on this machine:

- Chrome DevTools MCP available through `mcporter`
- dedicated CDP browser endpoint: `http://127.0.0.1:9222`
- dedicated browser app/profile already prepared for ChatGPT work
- user is already signed in to ChatGPT in that browser

## Files

```text
chrome-chatgpt-search/
├── README.md
├── SKILL.md
├── references/
│   └── workflow.md
└── scripts/
    └── chatgpt_search.py
```

## Recommended usage

### Simple run

```bash
python3 /Users/ansonhsu.ai/.openclaw/skills/chrome-chatgpt-search/scripts/chatgpt_search.py \
  "請用搜尋模式整理今天台灣各大報頭條"
```

### Recommended run with completion polling

```bash
python3 /Users/ansonhsu.ai/.openclaw/skills/chrome-chatgpt-search/scripts/chatgpt_search.py \
  "請搜尋並整理今天台灣各大報頭條，列出來源網址" \
  --wait-complete \
  --timeout-ms 120000 \
  --print-snapshot
```

### Wait for a specific phrase too

```bash
python3 /Users/ansonhsu.ai/.openclaw/skills/chrome-chatgpt-search/scripts/chatgpt_search.py \
  "請搜尋並整理今天台灣各大報頭條，列出來源網址" \
  --wait-text "來源網址" \
  --wait-complete \
  --timeout-ms 120000 \
  --print-snapshot
```

## Completion detection

The script can now poll UI state instead of guessing from partial text.

### Done markers

- `Copy response`
- `Sources`
- `Good response`
- `Bad response`

### In-progress markers

- `Stop streaming`
- obvious "still generating" state text

If timeout is reached before a done marker appears, the script reports that the response may still be partial.

## Strengths vs simpler ChatGPT-search skills

Compared with minimal browser-automation-only variants, this skill keeps:

- explicit Search-mode enablement in the UI
- a local CDP/MCP workflow tailored to this machine
- a reusable helper script
- completion polling based on UI state
- workflow notes for more reproducible operation

## Failure modes

### Not signed in
If ChatGPT is not signed in, stop and log in in the dedicated browser first.

### Search mode not actually enabled
Treat it as a workflow miss and retry after explicitly enabling Search again.

### Response keeps streaming
Use `--wait-complete` and wait longer. Do not summarize mid-stream unless partial output is acceptable.

### Too much UI noise in the snapshot
Focus on ChatGPT's answer body. Ignore echoed prompt, menus, sidebar items, and unrelated controls.

## References

- `SKILL.md` — routing rules and operating guidance
- `references/workflow.md` — validated workflow and extraction/completion notes
- `scripts/chatgpt_search.py` — executable helper script
