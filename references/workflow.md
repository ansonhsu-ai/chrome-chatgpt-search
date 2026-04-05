# Workflow

## Purpose

Use a logged-in ChatGPT session in Chrome and force **Search mode** on before asking the question.

This is useful when the user explicitly wants:
- ChatGPT itself to do the web search
- a result produced inside the user's own ChatGPT account/session
- a browser-mediated workflow instead of direct web tools
- a second-opinion synthesis from ChatGPT's own search experience

This skill is not the default for routine lookups. If the user does not specifically want ChatGPT-in-Chrome, direct web tools are often faster and cleaner.

## Preconditions

Two supported routes exist:

### Route A — MCP / mcporter
1. `chrome-devtools-mcp` is installed
2. `mcporter` has a `chrome-devtools` server configured with `--autoConnect`
3. Chrome remote debugging is available to the MCP server
4. The user is already signed in to ChatGPT in Chrome

### Route B — OpenClaw browser + CDP (validated local workflow)
1. A CDP-enabled Chrome session is running
2. Recommended launcher: `/Applications/Chrome（CDP）.app`
3. CDP endpoint: `http://127.0.0.1:9222`
4. The dedicated browser profile is `~/.openclaw/browser/user-chrome-debug`
5. The user is already signed in to ChatGPT in that browser

## Setup commands

```bash
npm install -g chrome-devtools-mcp@latest
mcporter config add chrome-devtools --command npx --arg chrome-devtools-mcp@latest --arg --autoConnect
```

## Recommended execution pattern

1. Ensure ChatGPT is reachable in the current Chrome session.
2. Select the ChatGPT tab if it already exists; otherwise open it.
3. Prefer opening a **new conversation** for a clean run.
4. Take a fresh snapshot.
5. Open **「新增檔案等更多功能」**.
6. Click **「網頁搜尋」**.
7. Verify Search mode is on by checking for `搜尋網頁` in the composer or `搜尋，按一下以移除` in the UI.
8. Fill the textbox with the user's prompt.
9. Press Enter.
10. Wait for either:
   - a target string supplied by the operator, or
   - a completion state detected from the UI, or
   - a final snapshot that clearly shows the answer body
11. Report only what the page actually produced.

## Completion detection

Prefer UI-state polling over guessing from partial text.

Useful completion indicators:
- `Sources`
- `Copy response`
- `Good response`
- `Bad response`

Useful in-progress indicators:
- `Stop streaming`
- obvious "still generating" status text

Recommended polling pattern:
1. Send the prompt.
2. Wait 15-20 seconds.
3. Take a fresh snapshot.
4. If completion indicators are visible, proceed.
5. If in-progress indicators are visible, wait another 15-20 seconds and check again.
6. Repeat until timeout, then treat the result as partial if needed.

## Extraction guidance

When reading the final page state:
- Prefer the ChatGPT answer body over the surrounding UI.
- Ignore the user's echoed prompt when summarizing the result.
- Ignore sidebar/navigation/menu noise.
- Preserve headings, bullets, numbered steps, and source URLs when they are part of the answer.

## Reliability notes

- Always use a **fresh snapshot** before clicking or filling.
- Do not assume Search mode is still on from a previous turn.
- In the current ChatGPT UI, Search may live under **「新增檔案等更多功能」** instead of a dedicated top-level button.
- Prefer asking ChatGPT for **source-backed** output when the user wants factual web results.
- If ChatGPT starts answering without Search mode, treat it as a workflow miss and retry with Search explicitly enabled.
- If the page is still streaming, wait again instead of summarizing partial output.
- A clean/new conversation is preferred when prior thread context could distort the answer.

## When not to use this skill

Do not use this skill when:
- direct `web_search` / `web_fetch` would be more accurate and the user did not specifically ask for ChatGPT
- the user does not want browser mediation
- the Chrome session is not available or not logged in
