from collections.abc import Awaitable, Callable
from dataclasses import dataclass
import re
import time

from fastapi import Request, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response

from app.core.config import Settings


PUBLIC_PATH_PREFIXES = (
    "/docs",
    "/redoc",
    "/openapi.json",
    "/health",
    "/schema/relationships",
)

ROLE_METHODS = {
    "admin": {"GET", "POST", "PATCH", "DELETE"},
    "sales": {"GET", "POST", "PATCH"},
    "integration": {"GET", "POST", "PATCH"},
    "readonly": {"GET"},
}

SUSPICIOUS_PATTERNS = {
    "sql_injection_probe": re.compile(
        r"(\bunion\b.+\bselect\b|\bor\b\s+1\s*=\s*1|--|/\*|\*/|;\s*drop\b)",
        re.IGNORECASE,
    ),
    "script_injection_probe": re.compile(r"(<script\b|javascript:|onerror\s*=)", re.IGNORECASE),
    "path_traversal_probe": re.compile(r"(\.\./|\.\.\\|%2e%2e|%252e%252e)", re.IGNORECASE),
    "command_injection_probe": re.compile(r"(\|\||&&|;\s*(cat|curl|wget|powershell|cmd)\b)", re.IGNORECASE),
}


@dataclass(frozen=True)
class Principal:
    token_name: str
    role: str


@dataclass
class SecurityEvent:
    client_id: str
    event_type: str
    path: str
    detail: str
    happened_at: float


def parse_api_keys(raw_keys: str) -> dict[str, Principal]:
    principals: dict[str, Principal] = {}
    for item in raw_keys.split(","):
        token, separator, role = item.strip().partition(":")
        if not token or separator != ":" or role not in ROLE_METHODS:
            continue
        principals[token] = Principal(token_name=token[-6:].rjust(len(token), "*"), role=role)
    return principals


class SecurityShieldMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: object, settings: Settings) -> None:
        super().__init__(app)
        self.rate_limit_requests = settings.rate_limit_requests
        self.rate_limit_window_seconds = settings.rate_limit_window_seconds
        self.auth_failure_limit = settings.auth_failure_limit
        self.auth_failure_window_seconds = settings.auth_failure_window_seconds
        self.max_request_bytes = settings.max_request_bytes
        self._request_hits: dict[str, list[float]] = {}
        self._auth_failures: dict[str, list[float]] = {}
        self.events: list[SecurityEvent] = []

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        client_id = self._client_id(request)
        now = time.monotonic()

        suspicious_reason = self._detect_suspicious_request(request)
        if suspicious_reason:
            self._record_event(client_id, "attack_probe_blocked", request.url.path, suspicious_reason)
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"detail": "Request blocked by attack detection.", "reason": suspicious_reason},
                headers={"X-Security-Action": "blocked", "X-Security-Reason": suspicious_reason},
            )

        if self._has_too_many_auth_failures(client_id, now):
            self._record_event(client_id, "auth_abuse_blocked", request.url.path, "too_many_auth_failures")
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={"detail": "Too many failed authentication attempts."},
                headers={"Retry-After": str(self.auth_failure_window_seconds)},
            )

        allowed, retry_after, remaining = self._check_rate_limit(client_id, request, now)
        if not allowed:
            self._record_event(client_id, "rate_limit_blocked", request.url.path, "request_rate_exceeded")
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={"detail": "Rate limit exceeded."},
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(self.rate_limit_requests),
                    "X-RateLimit-Remaining": "0",
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self.rate_limit_requests)
        response.headers["X-RateLimit-Remaining"] = str(max(remaining, 0))

        if response.status_code == status.HTTP_401_UNAUTHORIZED:
            self._record_auth_failure(client_id, now)
            self._record_event(client_id, "auth_failure", request.url.path, "invalid_or_missing_credentials")

        return response

    def _check_rate_limit(self, client_id: str, request: Request, now: float) -> tuple[bool, int, int]:
        key = f"{client_id}:{self._token_fingerprint(request)}"
        window_start = now - self.rate_limit_window_seconds
        hits = [hit for hit in self._request_hits.get(key, []) if hit >= window_start]
        if len(hits) >= self.rate_limit_requests:
            retry_after = max(1, int(self.rate_limit_window_seconds - (now - hits[0])))
            self._request_hits[key] = hits
            return False, retry_after, 0

        hits.append(now)
        self._request_hits[key] = hits
        return True, 0, self.rate_limit_requests - len(hits)

    def _has_too_many_auth_failures(self, client_id: str, now: float) -> bool:
        window_start = now - self.auth_failure_window_seconds
        failures = [hit for hit in self._auth_failures.get(client_id, []) if hit >= window_start]
        self._auth_failures[client_id] = failures
        return len(failures) >= self.auth_failure_limit

    def _record_auth_failure(self, client_id: str, now: float) -> None:
        failures = self._auth_failures.setdefault(client_id, [])
        failures.append(now)

    def _detect_suspicious_request(self, request: Request) -> str | None:
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > self.max_request_bytes:
            return "request_too_large"

        scan_target = " ".join(
            [
                request.url.path,
                request.url.query,
                request.headers.get("user-agent", ""),
            ]
        )
        for reason, pattern in SUSPICIOUS_PATTERNS.items():
            if pattern.search(scan_target):
                return reason
        return None

    def _record_event(self, client_id: str, event_type: str, path: str, detail: str) -> None:
        self.events.append(
            SecurityEvent(
                client_id=client_id,
                event_type=event_type,
                path=path,
                detail=detail,
                happened_at=time.time(),
            )
        )
        self.events = self.events[-500:]

    @staticmethod
    def _client_id(request: Request) -> str:
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",", maxsplit=1)[0].strip()
        return request.client.host if request.client else "unknown"

    @staticmethod
    def _token_fingerprint(request: Request) -> str:
        token = AuthMiddleware._extract_token(request) or "anonymous"
        return token[-8:]


class AuthMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: object, settings: Settings) -> None:
        super().__init__(app)
        self.principals = parse_api_keys(settings.api_keys)

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if self._is_public_request(request):
            return await call_next(request)

        token = self._extract_token(request)
        principal = self.principals.get(token or "")
        if principal is None:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Missing or invalid API credentials."},
                headers={"WWW-Authenticate": "Bearer"},
            )

        if request.method not in ROLE_METHODS[principal.role]:
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={"detail": f"Role '{principal.role}' cannot perform {request.method} requests."},
            )

        request.state.principal = principal
        response = await call_next(request)
        response.headers["X-Authenticated-Role"] = principal.role
        return response

    @staticmethod
    def _is_public_request(request: Request) -> bool:
        return request.method == "OPTIONS" or any(
            request.url.path == prefix or request.url.path.startswith(f"{prefix}/")
            for prefix in PUBLIC_PATH_PREFIXES
        )

    @staticmethod
    def _extract_token(request: Request) -> str | None:
        authorization = request.headers.get("Authorization", "")
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() == "bearer" and token:
            return token.strip()
        return request.headers.get("X-API-Key")
