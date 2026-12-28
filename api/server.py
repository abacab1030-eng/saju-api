#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""사주 계산 엔진 v0.3 경량 HTTP API 서버 — Python 표준 라이브러리만 사용.

실행:
    python3 -S api/server.py                 # 기본 0.0.0.0:8080 (환경변수 PORT·SAJU_HOST 반영)
    python3 -S api/server.py --host 127.0.0.1 --port 8787
    PORT=8080 python3 -S api/server.py       # Cloud Run 등 컨테이너 환경

엔드포인트:
    GET  /api/health          엔진 버전·상태
    POST /api/calculate       단일 원국 + 10대운 + 세운 + 영수증(JSON)
    POST /api/pair-timing     2인 타이밍 궁합 + 영수증(JSON)
    OPTIONS /api/*            CORS 프리플라이트

공통 규칙:
    - 요청 본문은 Content-Type: application/json 의 JSON 객체만 허용
    - 본문 크기 상한 SAJU_MAX_BODY_BYTES(기본 16384 bytes) → 초과 시 413
    - 엔진의 엄격 입력 검증을 그대로 적용 — 비명리 필드(story·사연·name·mbti 등)는 400 UNKNOWN_FIELD_REJECTED
    - 모든 응답에 CORS 헤더 + 보안 헤더(X-Content-Type-Options: nosniff, Referrer-Policy: no-referrer)
    - CORS: SAJU_ALLOWED_ORIGIN 환경변수. "*"(기본) 이면 모든 Origin 허용, 쉼표 구분 목록이면
      요청 Origin이 목록과 정확히 일치할 때만 그 Origin을 반환(+ Vary: Origin), 불일치 시 ACAO 생략
      예) SAJU_ALLOWED_ORIGIN=https://a.pages.dev,http://localhost:8787
    - 속도 제한: IP별 슬라이딩 윈도우(60초). SAJU_RATE_LIMIT_PER_MIN(기본 60, 0 이하 비활성).
      초과 시 429 TOO_MANY_REQUESTS + Retry-After(정수 초). GET /api/health 는 제외.
      SAJU_TRUST_PROXY=1 이면 X-Forwarded-For 첫 번째 IP를 클라이언트 IP로 사용
"""
import argparse
import json
import math
import os
import sys
import threading
import time
import traceback
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
API_DIR = Path(__file__).resolve().parent
for _p in (str(ROOT), str(API_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from saju_engine import ENGINE_BASE_VERSION, ENGINE_VERSION, InputValidationError  # noqa: E402
from saju_engine.pair_timing import MODULE_VERSION as PAIR_MODULE_VERSION  # noqa: E402
import view_builders  # noqa: E402

DEFAULT_MAX_BODY_BYTES = 16 * 1024  # 16 KiB — 명리 입력 JSON에는 충분, 대용량 오남용 차단


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, str(default)))
    except (TypeError, ValueError):
        return default


MAX_BODY_BYTES = _env_int("SAJU_MAX_BODY_BYTES", DEFAULT_MAX_BODY_BYTES)
DEFAULT_RATE_LIMIT_PER_MIN = 60
RATE_LIMIT_PER_MIN = _env_int("SAJU_RATE_LIMIT_PER_MIN", DEFAULT_RATE_LIMIT_PER_MIN)
RATE_LIMIT_WINDOW_SEC = 60.0
TRUST_PROXY = os.environ.get("SAJU_TRUST_PROXY", "").strip() == "1"


def _parse_allowed_origins(raw):
    """SAJU_ALLOWED_ORIGIN → "*" 또는 Origin 목록(list). 쉼표 구분, 공백 제거, 중복 제거."""
    items = [o.strip() for o in (raw or "").split(",")]
    items = [o for o in items if o]
    if not items or "*" in items:
        return "*"
    out = []
    for o in items:
        if o not in out:
            out.append(o)
    return out


ALLOWED_ORIGINS = _parse_allowed_origins(os.environ.get("SAJU_ALLOWED_ORIGIN", "*"))
API_PATHS = ("/api/health", "/api/calculate", "/api/pair-timing", "/api/child-weather")
SECURITY_HEADERS = (
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "no-referrer"),
)


class SlidingWindowRateLimiter:
    """IP별 슬라이딩 윈도우(60초) 속도 제한 — 스레드 안전(threading.Lock).

    limit_per_min <= 0 이면 비활성. check()는 (allowed, retry_after_seconds)를 반환한다.
    """

    def __init__(self, limit_per_min: int, window_sec: float = RATE_LIMIT_WINDOW_SEC):
        self.limit = int(limit_per_min)
        self.window = float(window_sec)
        self.enabled = self.limit > 0
        self._hits = {}
        self._lock = threading.Lock()

    def check(self, key: str):
        if not self.enabled:
            return True, 0
        now = time.monotonic()
        cutoff = now - self.window
        with self._lock:
            q = self._hits.get(key)
            if q is None:
                q = deque()
                self._hits[key] = q
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= self.limit:
                retry_after = max(1, int(math.ceil(self.window - (now - q[0]))))
                return False, retry_after
            q.append(now)
            # 오래된 IP 항목 정리(메모리 무한 증가 방지)
            if len(self._hits) > 4096:
                stale = [k for k, v in self._hits.items() if not v or v[-1] <= cutoff]
                for k in stale:
                    del self._hits[k]
            return True, 0


RATE_LIMITER = SlidingWindowRateLimiter(RATE_LIMIT_PER_MIN)


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, details=None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.details = details or {}


class SajuHandler(BaseHTTPRequestHandler):
    server_version = "SajuAPI/0.3"
    protocol_version = "HTTP/1.1"

    # ---------------- 공통 ----------------
    def _cors_headers(self):
        """"*" 이면 ACAO "*". 목록이면 요청 Origin과 정확히 일치할 때만 그 Origin + Vary: Origin."""
        headers = {
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Max-Age": "86400",
        }
        if ALLOWED_ORIGINS == "*":
            headers["Access-Control-Allow-Origin"] = "*"
        else:
            req_origin = self.headers.get("Origin")
            if req_origin and req_origin in ALLOWED_ORIGINS:
                headers["Access-Control-Allow-Origin"] = req_origin
            headers["Vary"] = "Origin"
        return headers

    def _send_json(self, status: int, obj: dict, close: bool = False, extra_headers=None):
        body = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in SECURITY_HEADERS:
            self.send_header(k, v)
        for k, v in self._cors_headers().items():
            self.send_header(k, v)
        for k, v in (extra_headers or {}).items():
            self.send_header(k, v)
        if close:
            self.send_header("Connection", "close")
            self.close_connection = True
        self.end_headers()
        if self.command != "HEAD":
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def _send_empty(self, status: int):
        self.send_response(status)
        for k, v in SECURITY_HEADERS:
            self.send_header(k, v)
        for k, v in self._cors_headers().items():
            self.send_header(k, v)
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

    def _error(self, status: int, code: str, message: str, details=None, close: bool = False, extra_headers=None):
        err = {"code": code, "message": message}
        if details:
            err["details"] = details
        self._send_json(status, {"ok": False, "error": err}, close=close, extra_headers=extra_headers)

    # ---------------- 속도 제한 ----------------
    def _client_ip(self) -> str:
        if TRUST_PROXY:
            xff = self.headers.get("X-Forwarded-For", "")
            first = xff.split(",", 1)[0].strip()
            if first:
                return first
        try:
            return self.client_address[0]
        except Exception:  # noqa: BLE001
            return "unknown"

    def _check_rate_limit(self) -> bool:
        """제한 초과 시 429 + Retry-After 를 보내고 False. /api/health 는 제외."""
        path = self._path()
        if path == "/api/health":
            return True
        allowed, retry_after = RATE_LIMITER.check(self._client_ip())
        if allowed:
            return True
        self._error(
            429, "TOO_MANY_REQUESTS",
            "요청이 너무 많습니다. %d초 후 다시 시도하세요." % retry_after,
            {"limit_per_min": RATE_LIMIT_PER_MIN, "retry_after": retry_after},
            close=True,
            extra_headers={"Retry-After": str(retry_after)},
        )
        return False

    def _path(self) -> str:
        p = urlparse(self.path).path or "/"
        if len(p) > 1 and p.endswith("/"):
            p = p.rstrip("/")
        return p

    def log_message(self, fmt, *args):  # noqa: A003 - http.server 시그니처
        sys.stderr.write("[saju-api] %s - %s\n" % (self.address_string(), fmt % args))

    # ---------------- HTTP 메서드 ----------------
    def do_OPTIONS(self):  # noqa: N802
        if not self._check_rate_limit():
            return
        # 모든 경로에 CORS 프리플라이트를 허용한다(프론트·로컬 file:// Origin 대응).
        self._send_empty(204)

    def do_GET(self):  # noqa: N802
        if not self._check_rate_limit():
            return
        path = self._path()
        if path == "/api/health":
            self._send_json(200, {
                "ok": True,
                "service": "saju-api",
                "engine_version": ENGINE_VERSION,
                "engine_base_version": ENGINE_BASE_VERSION,
                "pair_module_version": PAIR_MODULE_VERSION,
                "endpoints": list(API_PATHS),
            })
            return
        if path == "/":
            self._send_json(200, {
                "ok": True,
                "service": "saju-api",
                "engine_version": ENGINE_VERSION,
                "endpoints": list(API_PATHS),
            })
            return
        if path in ("/api/calculate", "/api/pair-timing", "/api/child-weather"):
            self._error(405, "METHOD_NOT_ALLOWED", "이 경로는 POST만 허용합니다.", {"allowed": ["POST", "OPTIONS"]})
            return
        self._error(404, "NOT_FOUND", "알 수 없는 경로입니다: " + path)

    def do_POST(self):  # noqa: N802
        if not self._check_rate_limit():
            return
        path = self._path()
        try:
            if path == "/api/calculate":
                body = self._read_json_body()
                try:
                    payload = view_builders.build_chart_payload(body)
                except InputValidationError as e:
                    self._send_json(400, e.to_dict())
                    return
                if not payload.get("ok"):
                    self._send_json(422, payload)
                    return
                self._send_json(200, payload)
                return

            if path == "/api/pair-timing":
                body = self._read_json_body()
                try:
                    payload = view_builders.build_pair_payload(body)
                except InputValidationError as e:
                    self._send_json(400, e.to_dict())
                    return
                if not payload.get("ok"):
                    self._send_json(422, payload)
                    return
                self._send_json(200, payload)
                return

            if path == "/api/child-weather":
                body = self._read_json_body()
                try:
                    payload = view_builders.build_child_payload(body)
                except InputValidationError as e:
                    self._send_json(400, e.to_dict())
                    return
                if not payload.get("ok"):
                    self._send_json(422, payload)
                    return
                self._send_json(200, payload)
                return

            if path in ("/api/health", "/"):
                self._error(405, "METHOD_NOT_ALLOWED", "이 경로는 GET만 허용합니다.", {"allowed": ["GET", "OPTIONS"]})
                return
            self._error(404, "NOT_FOUND", "알 수 없는 경로입니다: " + path)
        except ApiError as e:
            self._error(e.status, e.code, e.message, e.details, close=(e.status == 413))
        except Exception:  # noqa: BLE001 — 서버가 요청 하나로 죽지 않게 500 JSON으로 응답
            traceback.print_exc(file=sys.stderr)
            self._error(500, "INTERNAL_ERROR", "서버 내부 오류가 발생했습니다.")

    def do_PUT(self):  # noqa: N802
        if not self._check_rate_limit():
            return
        self._error(405, "METHOD_NOT_ALLOWED", "지원하지 않는 메서드입니다.", {"allowed": ["GET", "POST", "OPTIONS"]})

    def do_DELETE(self):  # noqa: N802
        if not self._check_rate_limit():
            return
        self._error(405, "METHOD_NOT_ALLOWED", "지원하지 않는 메서드입니다.", {"allowed": ["GET", "POST", "OPTIONS"]})

    def do_PATCH(self):  # noqa: N802
        if not self._check_rate_limit():
            return
        self._error(405, "METHOD_NOT_ALLOWED", "지원하지 않는 메서드입니다.", {"allowed": ["GET", "POST", "OPTIONS"]})

    # ---------------- 본문 읽기·검증 ----------------
    def _read_json_body(self) -> dict:
        ctype_raw = self.headers.get("Content-Type", "")
        ctype = ctype_raw.split(";", 1)[0].strip().lower()
        if ctype != "application/json":
            raise ApiError(415, "UNSUPPORTED_MEDIA_TYPE",
                           "Content-Type은 application/json 이어야 합니다(받은 값: %r)." % ctype_raw)

        length_raw = self.headers.get("Content-Length")
        if length_raw is None:
            raise ApiError(411, "LENGTH_REQUIRED", "Content-Length 헤더가 필요합니다.")
        try:
            length = int(length_raw)
        except ValueError:
            raise ApiError(400, "INVALID_CONTENT_LENGTH", "Content-Length가 정수가 아닙니다.")
        if length < 0:
            raise ApiError(400, "INVALID_CONTENT_LENGTH", "Content-Length가 음수입니다.")
        if length > MAX_BODY_BYTES:
            raise ApiError(413, "PAYLOAD_TOO_LARGE",
                           "요청 본문이 너무 큽니다(허용 %d bytes, 받은 길이 %d)." % (MAX_BODY_BYTES, length),
                           {"max_body_bytes": MAX_BODY_BYTES})
        if length == 0:
            raise ApiError(400, "INVALID_JSON", "요청 본문이 비어 있습니다. JSON 객체를 보내세요.")

        raw = self.rfile.read(length)
        if len(raw) != length:
            raise ApiError(400, "INCOMPLETE_BODY", "요청 본문을 끝까지 읽지 못했습니다.")
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            raise ApiError(400, "INVALID_JSON", "요청 본문이 UTF-8 이 아닙니다.")
        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            raise ApiError(400, "INVALID_JSON", "JSON 파싱 실패: %s" % e)
        if not isinstance(data, dict):
            raise ApiError(400, "INVALID_INPUT", "요청 본문은 JSON 객체여야 합니다.")
        return data


class SajuHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="사주 계산 엔진 v0.3 경량 HTTP API 서버")
    parser.add_argument("--host", default=os.environ.get("SAJU_HOST", "0.0.0.0"))
    parser.add_argument("--port", type=int, default=_env_int("PORT", 8080))
    args = parser.parse_args(argv)

    httpd = SajuHTTPServer((args.host, args.port), SajuHandler)
    origins_desc = ALLOWED_ORIGINS if ALLOWED_ORIGINS == "*" else ",".join(ALLOWED_ORIGINS)
    sys.stderr.write(
        "[saju-api] listening on http://%s:%d (engine %s, max body %d bytes, CORS %s, "
        "rate %s/min, trust_proxy %s)\n"
        % (args.host, args.port, ENGINE_VERSION, MAX_BODY_BYTES, origins_desc,
           ("%d" % RATE_LIMIT_PER_MIN) if RATE_LIMIT_PER_MIN > 0 else "off", TRUST_PROXY)
    )
    sys.stderr.flush()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        sys.stderr.write("[saju-api] shutting down\n")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
