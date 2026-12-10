#!/usr/bin/env python3
"""Signal transport for the BC-250 bot.

Talks to a local `signal-cli daemon --http 127.0.0.1:7583` over its JSON-RPC
endpoint (`/api/v1/rpc`) and its SSE event stream (`/api/v1/events`). No Python
Signal library is involved: signal-cli owns the protocol and the linked device.

The classes below deliberately imitate the small slice of the Discord API that
queue-runner uses (channel.send, message.reply, message.attachments[].save,
channel.typing, create_thread), so the existing chat pipeline, mode keywords,
approval text commands and report delivery work unchanged.
"""
from __future__ import annotations

import base64
import json
import os
import queue
import threading
import time
import urllib.error
import urllib.request


class SignalError(RuntimeError):
    pass


class SignalAttachment:
    """Bytes of one received attachment, plus the fields queue-runner reads."""

    def __init__(self, att_id: str, filename: str, content_type: str, data: bytes):
        # queue-runner builds the temp path as f"discord_{att.id}_{att.filename}",
        # so both parts must be filesystem-safe (Signal ids are base64).
        import re
        self.id = re.sub(r"[^A-Za-z0-9_-]", "_", str(att_id))[:40] or "att"
        self.filename = os.path.basename(filename or "attachment").replace("/", "_")
        self.content_type = content_type or ""
        self.size = len(data)
        self._data = data

    async def save(self, path: str) -> None:
        with open(path, "wb") as fh:
            fh.write(self._data)

    def read(self) -> bytes:
        return self._data


class SignalAuthor:
    def __init__(self, number: str, display_name: str, owner_id: int = 0):
        self.id = owner_id
        self.number = number
        self.display_name = display_name or number

    def __eq__(self, other):
        return isinstance(other, SignalAuthor) and self.number == other.number


class SignalChannel:
    """A DM or group. `chat_id` is the phone number or `group:<base64 id>`."""

    type = "signal"          # not a Discord thread type
    mention = ""             # Signal has no mentions in the bot's output
    guild = None

    def __init__(self, backend: "SignalBackend", chat_id: str, name: str = "Signal"):
        self._backend = backend
        self.chat_id = chat_id
        self.id = chat_id
        self.name = name

    async def send(self, text: str, file: str | None = None):
        return self._backend.send(self.chat_id, text, [file] if file else None)

    async def typing(self):
        return _NoopAsyncContext()

    def __repr__(self):
        return f"<SignalChannel {self.chat_id}>"


class SignalMessage:
    def __init__(self, backend: "SignalBackend", chat_id: str, text: str,
                 attachments: list[SignalAttachment], timestamp: int, source: str,
                 display_name: str, owner_id: int):
        self._backend = backend
        self.channel = SignalChannel(backend, chat_id)
        self.author = SignalAuthor(source, display_name, owner_id)
        self.content = text
        self.attachments = attachments
        self.id = timestamp
        self.created_at = None

    async def reply(self, text: str, file: str | None = None):
        return await self.channel.send(text, file)

    async def create_thread(self, **kwargs):
        # Signal has no threads; reply in the same conversation.
        return self.channel

    async def edit(self, **kwargs):
        raise SignalError("Signal messages cannot be edited")


class _NoopAsyncContext:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


class SignalBackend:
    def __init__(self, account: str, owner: str, rpc_url: str = "http://127.0.0.1:7583",
                 owner_id: int = 0, max_chars: int = 2000):
        self.account = account.strip()
        self.owner = owner.strip()
        self.rpc_url = rpc_url.rstrip("/")
        if self.rpc_url.endswith("/api/v1/rpc"):
            self.base_url = self.rpc_url[:-len("/api/v1/rpc")]
        else:
            self.base_url = self.rpc_url
            self.rpc_url = self.base_url + "/api/v1/rpc"
        self.events_url = self.base_url + "/api/v1/events"
        self.owner_id = owner_id
        self.max_chars = max_chars
        self._stop = threading.Event()
        self._thread = None
        self._seq = 0
        self._last_error = ""
        self._queue: queue.Queue = queue.Queue()

    # ── JSON-RPC ────────────────────────────────────────────────────────────
    def _rpc(self, method: str, params: dict | None = None, timeout: float = 30):
        self._seq += 1
        body = {"jsonrpc": "2.0", "id": f"bc250-{self._seq}", "method": method}
        if params:
            body["params"] = params
        req = urllib.request.Request(
            self.rpc_url, data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read())
        except Exception as ex:
            raise SignalError(f"{method}: {ex}") from ex
        if isinstance(data, dict) and data.get("error"):
            raise SignalError(f"{method}: {data['error']}")
        return data.get("result") if isinstance(data, dict) else data

    def healthy(self) -> bool:
        try:
            req = urllib.request.Request(self.base_url + "/api/v1/check")
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status == 200
        except Exception:
            return False

    # ── sending ─────────────────────────────────────────────────────────────
    def send(self, chat_id: str, text: str, attachments: list[str] | None = None) -> bool:
        text = (text or "").strip()
        files = [str(p) for p in (attachments or []) if p and os.path.isfile(str(p))]
        if not text and not files:
            return True
        ok = True
        chunks = list(_chunks(text, self.max_chars)) or [""]
        for chunk in chunks:
            params = {"message": chunk}
            if chat_id.startswith("group:"):
                params["groupId"] = chat_id[len("group:"):]
            else:
                params["recipient"] = [chat_id]
            if files:
                params["attachments"] = files
                files = []          # attach only to the first chunk
            try:
                self._rpc("send", params, timeout=120)
            except SignalError as ex:
                self._last_error = str(ex)
                ok = False
                break
        return ok

    def send_to_owner(self, text: str) -> bool:
        if not self.owner:
            return False
        return self.send(self.owner, text)

    # ── receiving ───────────────────────────────────────────────────────────
    def start(self, on_message):
        """Start the SSE listener. `on_message(SignalMessage)` runs on that thread."""
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(
            target=self._listen, args=(on_message,), name="signal-sse", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    def _listen(self, on_message):
        backoff = 5
        while not self._stop.is_set():
            try:
                self._read_events(on_message)
                backoff = 5
            except Exception as ex:
                self._last_error = str(ex)
                print(f"[signal] event stream failed: {ex}", flush=True)
                time.sleep(backoff)
                backoff = min(backoff * 2, 60)

    def _read_events(self, on_message):
        req = urllib.request.Request(self.events_url, headers={"Accept": "text/event-stream"})
        with urllib.request.urlopen(req, timeout=None) as resp:
            data_lines = []
            for raw in resp:
                if self._stop.is_set():
                    return
                line = raw.decode("utf-8", "replace").rstrip("\r\n")
                if line.startswith("data:"):
                    data_lines.append(line[5:].strip())
                elif line == "" and data_lines:
                    payload = "\n".join(data_lines)
                    data_lines = []
                    try:
                        event = json.loads(payload)
                    except json.JSONDecodeError:
                        continue
                    self._handle_event(event, on_message)

    def _handle_event(self, event: dict, on_message):
        if event.get("method") != "receive":
            return
        params = event.get("params") or {}
        # Manual subscription wraps the envelope in params.result.
        params = params.get("result") if isinstance(params.get("result"), dict) else params
        envelope = params.get("envelope") or {}
        data = envelope.get("dataMessage") or {}
        if not data:
            return                       # receipts, sync messages, typing...
        text = data.get("message") or ""
        source = envelope.get("sourceNumber") or envelope.get("source") or ""
        if self.owner and source != self.owner:
            print(f"[signal] ignoring message from {source}", flush=True)
            return
        group = data.get("groupInfo") or {}
        group_id = group.get("groupId")
        chat_id = f"group:{group_id}" if group_id else source
        attachments = self._download_attachments(data.get("attachments") or [], source, group_id)
        msg = SignalMessage(
            self, chat_id, text, attachments,
            int(data.get("timestamp") or time.time() * 1000),
            source, envelope.get("sourceName") or source, self.owner_id,
        )
        try:
            on_message(msg)
        except Exception as ex:
            print(f"[signal] handler failed: {ex}", flush=True)

    def _download_attachments(self, infos, source, group_id):
        out = []
        for att in infos:
            att_id = att.get("id")
            if not att_id:
                continue
            params = {"id": att_id}
            if group_id:
                params["groupId"] = group_id
            else:
                params["recipient"] = source
            try:
                res = self._rpc("getAttachment", params, timeout=120)
                data = base64.b64decode((res or {}).get("data") or "")
            except Exception as ex:
                print(f"[signal] attachment {att_id[:16]}... failed: {ex}", flush=True)
                continue
            out.append(SignalAttachment(att_id, att.get("filename"),
                                        att.get("contentType"), data))
        return out


def _chunks(text: str, limit: int):
    while text:
        if len(text) <= limit:
            yield text
            return
        cut = text.rfind("\n", 0, limit)
        if cut < limit // 2:
            cut = limit
        yield text[:cut]
        text = text[cut:].lstrip("\n")
