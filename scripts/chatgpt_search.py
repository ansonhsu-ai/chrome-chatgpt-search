#!/usr/bin/env python3
import argparse
import re
import subprocess
import sys
import time
from typing import Optional


def run_cmd(args: list[str]) -> str:
    proc = subprocess.run(args, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError((proc.stderr or proc.stdout).strip() or f"Command failed: {' '.join(args)}")
    return proc.stdout


def mcporter_call(expr: str) -> str:
    return run_cmd(["mcporter", "call", expr])


def list_pages() -> str:
    return mcporter_call("chrome-devtools.list_pages()")


def get_chatgpt_page_ids(pages_text: str) -> list[int]:
    ids = []
    for line in pages_text.splitlines():
        m = re.match(r"(\d+):\s+(\S+)", line.strip())
        if not m:
            continue
        page_id = int(m.group(1))
        url = m.group(2)
        if "chatgpt.com" in url or "chat.openai.com" in url:
            ids.append(page_id)
    return ids


def page_has_main_composer(page_id: int) -> bool:
    select_page(page_id)
    snap = snapshot()
    return ("textbox \"搜尋聊天...\"" not in snap) and ("textbox" in snap or "想問就問" in snap)


def ensure_chatgpt_page() -> int:
    pages = list_pages()
    page_ids = get_chatgpt_page_ids(pages)
    for page_id in page_ids:
        try:
            if page_has_main_composer(page_id):
                return page_id
        except Exception:
            continue
    if page_ids:
        return page_ids[0]
    out = mcporter_call('chrome-devtools.new_page(url: "https://chatgpt.com/", background: false, timeout: 30000)')
    m = re.search(r"# Page loaded\s*\n(\d+):", out)
    if m:
        return int(m.group(1))
    pages = list_pages()
    page_id = get_chatgpt_page_id(pages)
    if page_id is None:
        raise RuntimeError("Failed to open or find a ChatGPT page")
    return page_id


def select_page(page_id: int) -> None:
    mcporter_call(f"chrome-devtools.select_page(pageId: {page_id}, bringToFront: true)")


def snapshot() -> str:
    return mcporter_call("chrome-devtools.take_snapshot()")


def click_uid(uid: str) -> None:
    mcporter_call(f'chrome-devtools.click(uid: "{uid}")')


def find_uid(text: str, pattern: str) -> Optional[str]:
    for line in text.splitlines():
        m = re.search(pattern, line)
        if m:
            return m.group(1)
    return None


def close_search_chat_dialog_if_present(snap: str) -> bool:
    saw_search_chat = False
    close_uid = None
    for line in snap.splitlines():
        if "搜尋聊天" in line:
            saw_search_chat = True
        if saw_search_chat and 'button "關閉"' in line:
            m = re.search(r'uid=(\S+)\s+button', line)
            if m:
                close_uid = m.group(1)
                break
    if close_uid:
        click_uid(close_uid)
        return True
    return False


def find_button_uid(snap: str, keywords: list[str], exclude: list[str] | None = None) -> Optional[str]:
    exclude = exclude or []
    for line in snap.splitlines():
        if "button" not in line:
            continue
        if not any(token in line for token in keywords):
            continue
        if any(token in line for token in exclude):
            continue
        m = re.search(r'uid=(\S+)\s+button', line)
        if m:
            return m.group(1)
    return None


def find_composer_more_button_uid(snap: str) -> Optional[str]:
    lines = snap.splitlines()
    textbox_idx = None
    for i, line in enumerate(lines):
        if "textbox" in line and "搜尋聊天" not in line:
            textbox_idx = i
            break
    if textbox_idx is None:
        return None
    start = max(0, textbox_idx - 8)
    for line in lines[start:textbox_idx]:
        if "button" not in line:
            continue
        m = re.search(r'uid=(\S+)\s+button', line)
        if m:
            return m.group(1)
    return None


def ensure_search_enabled(snap: str) -> bool:
    if close_search_chat_dialog_if_present(snap):
        snap = snapshot()
    if "搜尋，按一下以移除" in snap or "搜尋網頁" in snap:
        return False

    search_uid = find_button_uid(snap, ["搜尋", "Search", "網頁搜尋"], exclude=["搜尋聊天"])
    if search_uid:
        click_uid(search_uid)
        return True

    more_uid = find_composer_more_button_uid(snap)
    if more_uid:
        try:
            click_uid(more_uid)
            snap = snapshot()
            search_uid = find_button_uid(snap, ["搜尋", "Search", "網頁搜尋"], exclude=["搜尋聊天"])
            if search_uid:
                click_uid(search_uid)
                return True
        except Exception:
            pass

    raise RuntimeError("Could not find the ChatGPT 搜尋 button in the current snapshot")


def get_textbox_uid(snap: str) -> str:
    for line in snap.splitlines():
        if " textbox " not in f" {line} ":
            continue
        if "搜尋聊天" in line:
            continue
        m = re.search(r'uid=(\S+)\s+textbox', line)
        if m:
            return m.group(1)
    raise RuntimeError("Could not find the ChatGPT input textbox in the current snapshot")


def send_prompt(prompt: str, textbox_uid: str) -> None:
    escaped = prompt.replace("\\", "\\\\").replace('"', '\\"')
    mcporter_call(f'chrome-devtools.fill(uid: "{textbox_uid}", value: "{escaped}", includeSnapshot: false)')
    mcporter_call('chrome-devtools.press_key(key: "Enter")')


def wait_for(wait_text: str, timeout_ms: int) -> str:
    escaped = wait_text.replace("\\", "\\\\").replace('"', '\\"')
    return mcporter_call(f'chrome-devtools.wait_for(text: ["{escaped}"], timeout: {timeout_ms})')


def has_any(text: str, needles: list[str]) -> bool:
    return any(needle in text for needle in needles)


def detect_completion_state(snap: str) -> str:
    done_markers = [
        "Copy response",
        "Sources",
        "Good response",
        "Bad response",
    ]
    streaming_markers = [
        "Stop streaming",
        "停止串流",
        "still generating",
        "正在產生",
        "生成中",
    ]
    if has_any(snap, done_markers):
        return "done"
    if has_any(snap, streaming_markers):
        return "streaming"
    return "unknown"


def wait_until_complete(timeout_ms: int, interval_ms: int = 15000, initial_wait_ms: int = 15000) -> tuple[str, str]:
    deadline = time.time() + (timeout_ms / 1000)
    if initial_wait_ms > 0:
        time.sleep(initial_wait_ms / 1000)
    last_snap = snapshot()
    state = detect_completion_state(last_snap)
    while time.time() < deadline:
        if state == "done":
            return state, last_snap
        if state in {"streaming", "unknown"}:
            remaining = deadline - time.time()
            if remaining <= 0:
                break
            sleep_s = min(interval_ms / 1000, remaining)
            time.sleep(sleep_s)
            last_snap = snapshot()
            state = detect_completion_state(last_snap)
            continue
    return state, last_snap


def main() -> int:
    parser = argparse.ArgumentParser(description="Send a web-search-enabled prompt to a logged-in ChatGPT page via Chrome DevTools MCP.")
    parser.add_argument("prompt", help="Prompt to send to ChatGPT")
    parser.add_argument("--wait-text", help="Wait until this text appears in the response")
    parser.add_argument("--wait-complete", action="store_true", help="Poll ChatGPT UI state until the response appears complete")
    parser.add_argument("--timeout-ms", type=int, default=120000, help="Wait timeout in milliseconds")
    parser.add_argument("--print-snapshot", action="store_true", help="Print a final page snapshot")
    args = parser.parse_args()

    page_id = ensure_chatgpt_page()
    select_page(page_id)
    snap = snapshot()
    toggled = ensure_search_enabled(snap)
    if toggled:
        snap = snapshot()
    textbox_uid = get_textbox_uid(snap)
    send_prompt(args.prompt, textbox_uid)

    print(f"Selected ChatGPT page: {page_id}")
    print("Search mode: enabled")
    print("Prompt sent.")

    final_snap = None

    if args.wait_text:
        out = wait_for(args.wait_text, args.timeout_ms)
        print(out.strip())

    if args.wait_complete:
        state, final_snap = wait_until_complete(args.timeout_ms)
        print(f"Completion state: {state}")
        if state != "done":
            print("Note: response may be partial.")

    if args.print_snapshot:
        if final_snap is None:
            final_snap = snapshot()
        print("\n--- SNAPSHOT ---\n")
        print(final_snap)

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        raise SystemExit(1)
