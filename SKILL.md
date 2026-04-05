---
name: chrome-chatgpt-search
description: Use a logged-in ChatGPT session in Chrome to perform web-search-enabled prompts through Chrome DevTools MCP. Use when the user explicitly wants ChatGPT itself—not direct web tools—to search the web, browse in their signed-in account, or answer from a live Chrome session. Triggers include requests like "用 Chrome 裡已登入的 ChatGPT 搜尋", "叫 ChatGPT 上網查", "用我的 ChatGPT 問一下", or any task that specifically requires enabling ChatGPT Search in the browser before sending the prompt.
---

# Chrome ChatGPT Search

Use the user's **logged-in ChatGPT session in Chrome** as the real execution path.
Do not substitute direct `web_search` or `web_fetch` when the user explicitly wants **ChatGPT itself** to do the search.

This skill is best used as a **browser-mediated second opinion** when the user wants ChatGPT's own web-search experience, source-backed synthesis, or answers produced inside their signed-in account/session.
It is **not** the default choice for ordinary web lookups; if the user does not specifically want ChatGPT/Chrome/browser-mediated search, direct web tools are usually the better fit.

## Quick workflow

1. Confirm the user wants **ChatGPT in Chrome**, not a direct web search.
2. Ensure a CDP-enabled Chrome session is available.
3. Ensure the user is signed in to ChatGPT in that Chrome session.
4. Open or focus the ChatGPT tab.
5. Start a **new conversation** when the user wants a clean run.
6. Open **「新增檔案等更多功能」**.
7. Click **「網頁搜尋」**.
8. Verify Search is on by checking for either `搜尋網頁` in the composer or `搜尋，按一下以移除` in the UI.
9. Send the prompt.
10. Wait for a real answer, not a partial stream.
11. Report what ChatGPT actually returned.

## Required operating rules

- Prefer the bundled script: `scripts/chatgpt_search.py`
- Always use a **fresh snapshot** before interacting with the page.
- Never assume Search mode is already on from a prior turn.
- If the page is still streaming, wait again instead of summarizing incomplete output.
- If the user wants **source-backed** results, ask ChatGPT to cite or list source URLs explicitly.
- If the user wants exact reproducibility, keep the prompt you sent visible in your reply or notes.
- Prefer a clean/new conversation when contamination from prior context could affect the result.
- Treat UI state as the source of truth for completion; do not assume the answer is done just because some text has appeared.

## Primary command

Use this helper to send a prompt with Search mode enabled:

```bash
python3 /Users/ansonhsu.ai/.openclaw/skills/chrome-chatgpt-search/scripts/chatgpt_search.py "請用搜尋模式整理今天台灣各大報頭條"
```

Recommended waiting pattern:

```bash
python3 /Users/ansonhsu.ai/.openclaw/skills/chrome-chatgpt-search/scripts/chatgpt_search.py \
  "請搜尋並整理今天台灣各大報頭條，列出來源網址" \
  --wait-complete \
  --timeout-ms 120000 \
  --print-snapshot
```

Optional content-specific waiting pattern:

```bash
python3 /Users/ansonhsu.ai/.openclaw/skills/chrome-chatgpt-search/scripts/chatgpt_search.py \
  "請搜尋並整理今天台灣各大報頭條，列出來源網址" \
  --wait-text "來源網址" \
  --wait-complete \
  --timeout-ms 120000 \
  --print-snapshot
```

## Local mcporter configuration

For this machine, do **not** rely on `--autoConnect` alone. Point `chrome-devtools-mcp` directly at the dedicated CDP browser endpoint:

```json
{
  "mcpServers": {
    "chrome-devtools": {
      "command": "npx",
      "args": [
        "chrome-devtools-mcp@latest",
        "--browserUrl",
        "http://127.0.0.1:9222"
      ]
    }
  }
}
```

Why: `--autoConnect` may attach to the default Chrome profile and fail with errors like `Could not find DevToolsActivePort ... /Google/Chrome/DevToolsActivePort`, even when the dedicated `Chrome（CDP）.app` is already running and `curl http://127.0.0.1:9222/json/list` works.

Quick verification:

```bash
mcporter call 'chrome-devtools.list_pages()'
```

If it succeeds, you should see ChatGPT pages listed by URL.

## When the script is the right choice

Use the script when you need a deterministic sequence for:
- finding or opening ChatGPT
- selecting the correct ChatGPT tab
- forcing Search mode on
- filling the prompt box
- submitting via Enter

## Manual fallback

If the script fails, fall back to direct `mcporter` calls in this order:

1. `chrome-devtools.list_pages()`
2. `chrome-devtools.select_page(...)`
3. `chrome-devtools.take_snapshot()`
4. `chrome-devtools.click(...)` on the Search button if needed
5. `chrome-devtools.fill(...)`
6. `chrome-devtools.press_key(key: "Enter")`
7. `chrome-devtools.wait_for(...)`
8. `chrome-devtools.take_snapshot()`

## Failure modes

### Search button not found
- Take a fresh snapshot again.
- Confirm the selected page is really `chatgpt.com`.
- Confirm the user is on a ChatGPT page with the standard composer visible.

### ChatGPT opens but is not signed in
- Stop and tell the user the current Chrome session is not signed in.
- Ask them to log in first, then retry.

### Answer starts without search
- Treat it as a miss.
- Re-run after explicitly enabling Search mode.
### `curl 127.0.0.1:9222/json/list` works, but `mcporter` says it cannot connect to Chrome
- This usually means `mcporter` is pointing at the wrong Chrome/profile.
- Update the `chrome-devtools` MCP config to use `--browserUrl http://127.0.0.1:9222` instead of relying on `--autoConnect`.
- Re-run `mcporter call 'chrome-devtools.list_pages()'` before retrying the ChatGPT script.


### Response keeps streaming
- Wait longer.
- Prefer the script's completion polling (`--wait-complete`) over guessing from partial content.
- Do not summarize mid-stream unless the user explicitly wants partial output.

### Snapshot contains too much UI noise
- Focus on what ChatGPT actually produced, not surrounding navigation.
- Ignore the user's echoed prompt, sidebar items, menus, and unrelated controls.
- Prefer preserving answer structure such as headings, bullet points, and source URLs.

## Reference

Read `references/workflow.md` when you need:
- setup prerequisites for Chrome DevTools MCP
- the validated end-to-end sequence
- decision guidance on when to use this skill vs direct web tools
