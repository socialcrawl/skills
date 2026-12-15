"""Shared helpers for the SocialCrawl skill scripts. Python 3 standard library only.

Key resolution follows SKILL.md: SOCIALCRAWL_API_KEY when it looks like a real key,
else the first line of ~/.config/socialcrawl/api_key. The key is only ever placed in
the x-api-key header; it is never printed, logged or put in an error message.
"""
from __future__ import annotations

import json
import math
import os
import random
import re
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

DEFAULT_BASE = "https://www.socialcrawl.dev"
KEY_FILE = "~/.config/socialcrawl/api_key"
TIMEOUT_S = 60
MAX_RETRY_WAIT_S = 30

EXIT_ERROR = 1
EXIT_PAYMENT = 2
EXIT_NO_KEY = 3


LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")


def base_url() -> str:
    """The API origin. SOCIALCRAWL_BASE_URL (tests, local dev) may only point at localhost unless
    SC_ALLOW_REMOTE_BASE=1, and plain http:// is refused for any non-local host: the key travels in
    a header, so a stray override must not send it somewhere else or in the clear."""
    override = os.environ.get("SOCIALCRAWL_BASE_URL")
    if not override:
        return DEFAULT_BASE
    parts = urllib.parse.urlsplit(override)
    local = (parts.hostname or "") in LOCAL_HOSTS
    if not local and os.environ.get("SC_ALLOW_REMOTE_BASE") != "1":
        print(
            "SOCIALCRAWL_BASE_URL points at a non-local host; refusing to send the API key there. "
            "Set SC_ALLOW_REMOTE_BASE=1 only if you mean it.",
            file=sys.stderr,
        )
        sys.exit(EXIT_ERROR)
    if not local and parts.scheme != "https":
        print("SOCIALCRAWL_BASE_URL must use https:// for a non-local host.", file=sys.stderr)
        sys.exit(EXIT_ERROR)
    if parts.scheme not in ("http", "https"):
        print("SOCIALCRAWL_BASE_URL must be an http(s) URL.", file=sys.stderr)
        sys.exit(EXIT_ERROR)
    return override.rstrip("/")


def _usable(key: str | None) -> bool:
    if not key:
        return False
    k = key.strip()
    low = k.lower()
    if not k.startswith("sc_"):
        return False
    return not any(p in low for p in ("xxx", "your", "example", "placeholder", "<", "..."))


def resolve_key() -> str | None:
    env = os.environ.get("SOCIALCRAWL_API_KEY")
    if _usable(env):
        return env.strip()
    path = Path(os.path.expanduser(KEY_FILE))
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    try:
        if os.name == "posix" and path.stat().st_mode & 0o077:
            print(f"warning: {KEY_FILE} is readable by other users; run chmod 600 on it", file=sys.stderr)
    except OSError:
        pass
    line = (text.splitlines() or [""])[0].strip()
    return line if _usable(line) else None


def require_key() -> str:
    key = resolve_key()
    if key:
        return key
    print(
        "No SocialCrawl API key found. Create one at https://socialcrawl.dev/dashboard and set "
        f"SOCIALCRAWL_API_KEY or save it in {KEY_FILE} (do not paste it into chat).",
        file=sys.stderr,
    )
    sys.exit(EXIT_NO_KEY)


# --------------------------------------------------------------------------- catalogue


def catalogue_path() -> Path:
    override = os.environ.get("SOCIALCRAWL_ENDPOINTS")
    if override:
        return Path(override)
    return Path(__file__).resolve().parent.parent / "assets" / "endpoints.json"


def load_catalogue() -> dict | None:
    try:
        cat = json.loads(catalogue_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    # SK-05 (30/11/2026): pricing prose several endpoints share ships once in
    # `cost_rules`, named by `cost.rule_ref`; put it back on `cost.rule`.
    rules = cat.get("cost_rules") if isinstance(cat, dict) else None
    if isinstance(rules, dict):
        for e in cat.get("endpoints") or []:
            cost = e.get("cost") if isinstance(e, dict) else None
            if isinstance(cost, dict) and "rule_ref" in cost and "rule" not in cost:
                cost["rule"] = rules.get(cost["rule_ref"])
    return cat


# Git Bash (MSYS) turns an argument that starts with `/` into a Windows path, so `/v1/tiktok/profile`
# arrives as `C:/Program Files/Git/v1/tiktok/profile`.
MSYS_REWRITE_HINT = (
    "Git Bash rewrote the leading slash into a Windows path; drop the leading slash "
    "(tiktok/profile) or set MSYS_NO_PATHCONV=1"
)
_DRIVE_PATH = re.compile(r"^[A-Za-z]:[\\/]")
# The first separator sits in its own group so the pattern never holds a close bracket
# followed by an open parenthesis, which the skill's markdown link check reads as a link.
_MSYS_V1_PREFIX = re.compile(r"^[A-Za-z]:(?:[\\/])(?:[^\\/]*[\\/])*?v1[\\/]")


def strip_msys_prefix(raw: str) -> str:
    """`C:/Program Files/Git/v1/tiktok/profile` -> `tiktok/profile`; anything else is returned as is."""
    return _MSYS_V1_PREFIX.sub("", raw.strip(), count=1)


def is_msys_rewrite(raw: str) -> bool:
    """A drive-letter path: no endpoint id starts like one."""
    return bool(_DRIVE_PATH.match(raw.strip()))


def normalize_id(raw: str) -> str:
    s = strip_msys_prefix(raw).strip("/")
    while s == "v1" or s.startswith("v1/"):
        s = s[3:].lstrip("/")
    return s


def find_endpoint(cat: dict | None, endpoint_id: str, method: str | None = None) -> dict | None:
    if not cat:
        return None
    for e in cat.get("endpoints", []):
        if e["id"] == endpoint_id and (method is None or e["method"] == method):
            return e
    return None


# Row joins (`hydration[]`: opt-in include= tokens), mirroring src/hydrate/pricing.ts.


def csv_has(value, token: str) -> bool:
    """CSV membership, trimmed and case-insensitive: "foo, Engagement" has "engagement"."""
    if value is None:
        return False
    want = token.lower()
    return want in [x.strip().lower() for x in str(value).split(",") if x.strip()]


def hydration_rows(lane: dict, params: dict) -> int:
    """How many rows the join can fill: the caller's row cap (`row_cap_param`) when sent,
    else the lane's `default_rows`, else `max_rows`; never more than `max_rows`."""
    max_rows = lane["max_rows"]
    default = lane.get("default_rows")
    fallback = min(max_rows, default if default is not None else max_rows)
    param = lane.get("row_cap_param")
    raw = params.get(param) if param else None
    if raw is None or str(raw).strip() == "":
        return fallback
    try:
        n = float(str(raw).strip())
    except ValueError:
        return fallback
    if not math.isfinite(n) or n < 1:
        return fallback
    return min(max_rows, math.floor(n))


def hydration_credits(lane: dict, params: dict):
    """The most this request's join can hold: rows x credits_per_row, and on a batch lane never
    more than credit_cap per `size`-row lookup."""
    rows = hydration_rows(lane, params)
    per_row = rows * lane["credits_per_row"]
    batch = lane.get("batch")
    if not batch:
        return per_row
    return min(per_row, math.ceil(rows / batch["size"]) * batch["credit_cap"])


def joins_on(ep: dict | None, params: dict) -> list:
    """The hydration lanes whose include= token this request turns on."""
    return [lane for lane in (ep or {}).get("hydration") or []
            if csv_has(params.get(lane.get("param") or "include"), lane["token"])]


def google_review_hold(ep: dict, params: dict):
    """Use only the known GET rule. Unknown versions retain the catalogue ceiling."""
    cost = ep["cost"]
    match = re.match(r"Set `depth` to 1 through (\d+) for (\d+) credits\. Otherwise, (\d+) credits per started (\d+) reviews returned\. The default depth of (\d+) holds (\d+) credits\.", cost.get("rule") or "")
    if not match or "holds 4 extra credits" not in cost["rule"]:
        return cost["max"]
    limit, small, unit, block, default, base = map(int, match.groups())
    if (not block or not unit or small != cost["min"] or not 0 < limit < default
            or base != math.ceil(default / block) * unit
            or math.ceil(1000 / block) * unit + 4 != cost["max"]):
        return cost["max"]
    raw = str(params.get("depth", default)).strip()
    if len(raw) > 4 or not raw.isascii() or not raw.isdecimal() or not 1 <= int(raw) <= 1000:
        return cost["max"]
    depth = int(raw)
    price = small if depth <= limit else math.ceil(depth / block) * unit
    label = str(params.get("label", "")).split(",")
    paid = any(token.strip() not in ("", "sentiment", "issue") for token in label)
    return min(cost["max"], price + (4 if paid else 0))


def call_ceiling(ep: dict | None, params: dict | None = None):
    """The most one call can hold, from the catalogue: cost.max without the joins this request
    does not turn on, plus the ceiling of each join it does. None when the catalogue has no
    ceiling (no entry, or a per_unit cost whose max is null)."""
    cost = (ep or {}).get("cost") or {}
    hi = cost.get("max")
    if hi is None:
        return None
    if ep.get("id") == "google/business/reviews" and ep.get("method") == "GET":
        return google_review_hold(ep, params or {})
    lanes = (ep or {}).get("hydration") or []
    if not lanes:
        return hi
    params = params or {}
    base = max(cost.get("min") or 0, hi - sum(lane.get("max_extra_credits") or 0 for lane in lanes))
    return min(hi, base + sum(hydration_credits(lane, params) for lane in joins_on(ep, params)))


# --------------------------------------------------------------------------- params


def parse_kv(pairs: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for p in pairs:
        if "=" not in p:
            raise SystemExit(f"expected key=value, got {p!r}")
        k, v = p.split("=", 1)
        k = k.strip()
        if not k:
            raise SystemExit(f"empty parameter name in {p!r}")
        if v != "":
            out[k] = v
    return out


def jsonish(value: str):
    s = value.strip()
    if s[:1] in "[{":
        try:
            return json.loads(s)
        except ValueError:
            return value
    return value


def encode_query(params: dict) -> str:
    items = []
    for k, v in params.items():
        if v is None:
            continue
        if isinstance(v, (list, tuple)):
            items.extend((k, str(x)) for x in v)
        elif isinstance(v, bool):
            items.append((k, "true" if v else "false"))
        else:
            items.append((k, str(v)))
    return urllib.parse.urlencode(items, quote_via=urllib.parse.quote)


# --------------------------------------------------------------------------- HTTP


class Response:
    def __init__(self, status: int, headers: dict, body, raw: str):
        self.status = status
        self.headers = {k.lower(): v for k, v in headers.items()}
        self.body = body
        self.raw = raw

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300

    @property
    def error(self) -> dict:
        e = self.body.get("error") if isinstance(self.body, dict) else None
        return e if isinstance(e, dict) else {}

    @property
    def code(self) -> str | None:
        # The error envelope names the code in `error.type`.
        return self.error.get("type") or self.error.get("code")

    @property
    def retryable(self) -> bool:
        return bool(self.error.get("retryable"))

    @property
    def credits_used(self) -> int | float:
        if isinstance(self.body, dict) and isinstance(self.body.get("credits_used"), (int, float)):
            return self.body["credits_used"]
        try:
            return float(self.headers.get("x-credits-used", 0)) or 0
        except ValueError:
            return 0


def new_idempotency_key() -> str:
    return str(uuid.uuid4())


def _sleep(seconds: float) -> None:
    if os.environ.get("SC_NO_SLEEP"):
        return
    time.sleep(seconds)


class _KeepKeyOnSameHost(urllib.request.HTTPRedirectHandler):
    """Follow redirects, but never carry the API key (or idempotency key) to another host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and urllib.parse.urlsplit(newurl).netloc != urllib.parse.urlsplit(req.full_url).netloc:
            for h in ("x-api-key", "idempotency-key"):
                new.headers.pop(h.capitalize(), None)
                new.headers.pop(h, None)
                new.unredirected_hdrs.pop(h.capitalize(), None)
                new.unredirected_hdrs.pop(h, None)
        return new


# --------------------------------------------------------------------------- TLS
#
# Some Pythons ship without CA certificates (python.org builds on macOS until
# "Install Certificates.command" runs), so the default context fails to verify
# while curl works. Verification is never turned off: each fallback is another
# CA source, tried in this order, and the first that verifies is kept:
#   1. the default context   2. certifi, if importable
#   3. the first existing system CA bundle   4. curl (its own trust store)

CA_BUNDLES = (
    "/etc/ssl/cert.pem",
    "/etc/ssl/certs/ca-certificates.crt",
    "/etc/pki/tls/certs/ca-bundle.crt",
    "/usr/local/etc/openssl/cert.pem",
    "/opt/homebrew/etc/openssl@3/cert.pem",
)
TLS_HELP = (
    "TLS certificates are missing for this Python. Run 'Install Certificates.command' "
    "from your Python folder, or set SSL_CERT_FILE=/etc/ssl/cert.pem"
)
CURL = "curl"
# curl exit codes that mean TLS (not the network) failed: 35 connect, 51/60 peer cert, 77 CA file.
CURL_TLS_EXITS = (35, 51, 53, 54, 58, 59, 60, 77, 80, 83, 90, 91)

_TLS_CHOICE: list = []  # [context] once one verified, or ["curl"]


def _reset_tls() -> None:
    _TLS_CHOICE.clear()


def _certifi_cafile() -> str | None:
    try:
        import certifi  # optional; never required
    except ImportError:
        return None
    try:
        return certifi.where()
    except Exception:
        return None


def _system_cafile() -> str | None:
    env = os.environ.get("SSL_CERT_FILE")
    for path in ((env,) if env else ()) + tuple(CA_BUNDLES):
        if os.path.isfile(path):
            return path
    return None


def _tls_candidates():
    """Verifying contexts in fallback order, built lazily (a CA file is only read when needed)."""
    yield lambda: ssl.create_default_context()
    for find in (_certifi_cafile, _system_cafile):
        cafile = find()
        if cafile:
            yield lambda cafile=cafile: ssl.create_default_context(cafile=cafile)


_PLAIN_OPENER = urllib.request.build_opener(_KeepKeyOnSameHost)


def _https_open(req, ctx, timeout):
    opener = urllib.request.build_opener(_KeepKeyOnSameHost, urllib.request.HTTPSHandler(context=ctx))
    return opener.open(req, timeout=timeout)


def _is_cert_failure(e: BaseException) -> bool:
    reason = getattr(e, "reason", e)
    return isinstance(reason, ssl.SSLCertVerificationError) or "CERTIFICATE_VERIFY_FAILED" in str(reason)


def _error(code: str, message: str, retryable: bool) -> Response:
    body = {"success": False, "error": {"type": code, "message": message, "status": 0, "retryable": retryable}}
    return Response(0, {}, body, json.dumps(body))


def _curl_quote(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r") + '"'


def _parse_curl(out: bytes):
    status, hdrs, rest = 0, {}, out
    while rest.startswith(b"HTTP/"):
        head, sep, tail = rest.partition(b"\r\n\r\n")
        if not sep:
            head, sep, tail = rest.partition(b"\n\n")
        lines = head.decode("iso-8859-1").splitlines()
        try:
            status = int(lines[0].split()[1])
        except (IndexError, ValueError):
            status = 0
        hdrs = {}
        for line in lines[1:]:
            k, _, v = line.partition(":")
            if k.strip():
                hdrs[k.strip()] = v.strip()
        rest = tail
    return status, hdrs, rest.decode("utf-8", "replace")


def _curl_once(method: str, url: str, headers: dict, data: bytes | None):
    """The last resort: curl with the same method, headers and body. Everything, the key
    included, goes in a config read from stdin (`--config -`), never in argv where other
    users could see it. No --location: a redirect must not carry the key to another host."""
    cfg = [f"url = {_curl_quote(url)}", f"request = {_curl_quote(method)}", "silent", "show-error",
           'dump-header = "-"', f"max-time = {TIMEOUT_S}"]
    cfg += [f"header = {_curl_quote(f'{k}: {v}')}" for k, v in headers.items()]
    if data is not None:
        cfg.append(f"data-binary = {_curl_quote(data.decode('utf-8'))}")
    try:
        proc = subprocess.run([CURL, "--config", "-"], input="\n".join(cfg).encode("utf-8"),
                              capture_output=True, timeout=TIMEOUT_S + 5)
    except subprocess.TimeoutExpired:
        return 28
    except (OSError, subprocess.SubprocessError):
        return None  # no curl: nothing left to try
    if proc.returncode in CURL_TLS_EXITS:
        return None
    if proc.returncode != 0 or not proc.stdout.startswith(b"HTTP/"):
        return proc.returncode or 1
    return _parse_curl(proc.stdout)


def _send(req, method: str, url: str, headers: dict, data: bytes | None):
    """(status, headers, raw) over the first verifying TLS source; a Response on failure."""
    if urllib.parse.urlsplit(url).scheme != "https":
        with _PLAIN_OPENER.open(req, timeout=TIMEOUT_S) as r:
            return r.status, dict(r.headers), r.read().decode("utf-8", "replace")
    if not _TLS_CHOICE:
        candidates = _tls_candidates()
    elif _TLS_CHOICE[0] == CURL:
        candidates = ()
    else:
        candidates = (lambda c=_TLS_CHOICE[0]: c,)
    for make in candidates:
        ctx = make()
        try:
            with _https_open(req, ctx, TIMEOUT_S) as r:
                result = r.status, dict(r.headers), r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError:
            _TLS_CHOICE[:] = [ctx]
            raise
        except urllib.error.URLError as e:
            if not _is_cert_failure(e):
                raise
            continue
        _TLS_CHOICE[:] = [ctx]
        return result
    got = _curl_once(method, url, headers, data)
    if isinstance(got, tuple):
        _TLS_CHOICE[:] = [CURL]
        return got
    if isinstance(got, int):
        return _error("NETWORK_ERROR", f"request failed: curl exit {got}", True)
    return _error("TLS_CERTIFICATES_MISSING", TLS_HELP, False)


def _once(method: str, url: str, headers: dict, data: bytes | None) -> Response:
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        sent = _send(req, method, url, headers, data)
    except urllib.error.HTTPError as e:
        sent = e.code, dict(e.headers), e.read().decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError, ValueError) as e:
        # Never include the request (headers carry the key) in the message.
        reason = getattr(e, "reason", e)
        return _error("NETWORK_ERROR", f"request failed: {reason}", True)
    if isinstance(sent, Response):
        return sent
    status, hdrs, raw = sent
    try:
        body = json.loads(raw) if raw else None
    except ValueError:
        body = None
    return Response(status, hdrs, body, raw)


def _retry_after(resp: Response) -> float | None:
    """The Retry-After header in seconds, or None when absent or not a number."""
    try:
        return float(resp.headers.get("retry-after", ""))
    except ValueError:
        return None


def _retry_wait(resp: Response) -> float:
    wait = _retry_after(resp)
    if wait is None:
        wait = 1.0 + random.random()
    return max(0.0, min(wait, MAX_RETRY_WAIT_S))


def _retry_with(resp: Response):
    details = resp.error.get("details")
    return details.get("retry_with") if isinstance(details, dict) else None


def should_retry(resp: Response) -> bool:
    """Whether one automatic retry can help. Never on success or 402. Always on
    409 IDEMPOTENCY_IN_PROGRESS (the first request with this key is still running: wait
    Retry-After, resend the same key). Otherwise only when `error.retryable` is true and none of
    these says the same request would fail again: `error.details.retry_with` (a parameter has to
    change), an open `error.incident`, or a Retry-After longer than MAX_RETRY_WAIT_S."""
    if resp.ok or resp.status == 402:
        return False
    if resp.code == "IDEMPOTENCY_IN_PROGRESS":
        return True
    if not resp.retryable or _retry_with(resp) is not None or resp.error.get("incident"):
        return False
    wait = _retry_after(resp)
    return wait is None or wait <= MAX_RETRY_WAIT_S


def request(
    method: str,
    path: str,
    params: dict | None = None,
    body=None,
    key: str | None = None,
    idempotency_key: str | None = None,
    retry: bool = True,
) -> Response:
    """One API call. `path` is relative to /v1. Retries once, only when `should_retry` says
    so (never on 402). The same Idempotency-Key is sent on the retry."""
    url = f"{base_url()}/v1/{path.lstrip('/')}"
    q = encode_query(params or {})
    if q:
        url += "?" + q
    headers = {"accept": "application/json", "user-agent": "socialcrawl-skill-scripts/1"}
    if key:
        headers["x-api-key"] = key
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["content-type"] = "application/json"
    if idempotency_key:
        headers["Idempotency-Key"] = idempotency_key
    resp = _once(method, url, headers, data)
    if retry and should_retry(resp):
        _sleep(_retry_wait(resp))
        resp = _once(method, url, headers, data)
    return resp


def report_credits(used, remaining=None) -> None:
    n = int(used) if float(used).is_integer() else used
    line = f"credits_used: {n}"
    if remaining is not None:
        line += f" (credits_remaining: {remaining})"
    print(line, file=sys.stderr)


def report_error(resp: Response) -> None:
    e = resp.error
    reason = (e.get("details") or {}).get("reason") if isinstance(e.get("details"), dict) else None
    msg = f"HTTP {resp.status} {resp.code or 'ERROR'}: {e.get('message', 'request failed')}"
    if reason:
        msg += f" ({reason})"
    if resp.status == 402:
        msg += "; not retryable - top up credits or raise the key's spend cap"
    print(msg, file=sys.stderr)
    hint = _retry_with(resp)
    if isinstance(hint, dict) and hint:
        pairs = ", ".join(f"{k}={v if isinstance(v, str) else json.dumps(v)}" for k, v in hint.items())
        print(f"retry_with: {pairs} (the same request fails the same way; resend with these params)", file=sys.stderr)
    incident = e.get("incident")
    if isinstance(incident, dict) and incident.get("title"):
        line = f"incident: {incident['title']}"
        if incident.get("url"):
            line += f" ({incident['url']})"
        print(line + "; not retried while it is open", file=sys.stderr)
    if e.get("status_url"):
        print(f"status: {e['status_url']}", file=sys.stderr)
    wait = _retry_after(resp)
    if resp.retryable and wait is not None and wait > MAX_RETRY_WAIT_S:
        print(f"Retry-After {wait:g} s is longer than {MAX_RETRY_WAIT_S} s; not retried - try again later", file=sys.stderr)


def exit_code_for(resp: Response) -> int:
    return EXIT_PAYMENT if resp.status == 402 else EXIT_ERROR


def rows_of(body) -> list:
    data = body.get("data") if isinstance(body, dict) else None
    if not isinstance(data, dict):
        return []
    # Lists use data.items; the batch endpoints put one row per input under data.results.
    for k in ("items", "results"):
        if isinstance(data.get(k), list):
            return data[k]
    return []


def pagination_of(body) -> dict:
    p = body.get("pagination") if isinstance(body, dict) else None
    return p if isinstance(p, dict) else {}
