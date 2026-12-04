"""Explicit public URL and lifetime policy; never inferred from request headers."""
import ipaddress
import re
from dataclasses import dataclass
from urllib.parse import urlsplit, urlunsplit


def canonical_url(value: str, *, loopback_http: bool = False) -> str:
    if not isinstance(value, str) or not value or len(value) > 512 or any(ord(c) < 33 or ord(c) > 126 for c in value):
        raise ValueError("Invalid OAuth public URL")
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("OAuth URLs require a host and no credentials, query or fragment")
    if parsed.scheme != "https" and not (loopback_http and parsed.hostname in {"localhost", "127.0.0.1", "::1"}):
        raise ValueError("OAuth requires HTTPS outside explicit loopback development")
    if "\\" in value or "%" in value or "//" in parsed.path or any(p in {".", ".."} for p in parsed.path.split("/")):
        raise ValueError("OAuth URL contains ambiguous path characters")
    host_value = parsed.hostname
    try:
        ipaddress.ip_address(host_value)
    except ValueError:
        if not re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9.-]*[a-zA-Z0-9])?", host_value) or any(not label or len(label) > 63 or label.startswith("-") or label.endswith("-") for label in host_value.split(".")):
            raise ValueError("Invalid OAuth public host")
    port = parsed.port  # Reject invalid/out-of-range ports.
    host = parsed.hostname.lower()
    host = f"[{host}]" if ":" in host else host
    if port is not None and port != (443 if parsed.scheme == "https" else 80):
        host += f":{port}"
    canonical = urlunsplit((parsed.scheme, host, parsed.path, "", ""))
    if canonical != value:
        raise ValueError("OAuth public URL must be canonical")
    return value


@dataclass(frozen=True)
class OAuthSettings:
    issuer: str
    resource: str
    allow_loopback_http: bool = False
    code_ttl: int = 300
    access_ttl: int = 900
    refresh_ttl: int = 30 * 86400
    grant_ttl: int = 90 * 86400

    def __post_init__(self):
        if type(self.allow_loopback_http) is not bool:
            raise ValueError("OAuth loopback permission must be an explicit boolean")
        canonical_url(self.issuer, loopback_http=self.allow_loopback_http)
        canonical_url(self.resource, loopback_http=self.allow_loopback_http)
        if self.issuer.endswith("/") or not urlsplit(self.resource).path or self.resource.endswith("/"):
            raise ValueError("Use an issuer without trailing slash and an explicit MCP resource path")
        for name, maximum in (("code_ttl", 600), ("access_ttl", 3600), ("refresh_ttl", 90 * 86400), ("grant_ttl", 365 * 86400)):
            value = getattr(self, name)
            if type(value) is not int or not 1 <= value <= maximum:
                raise ValueError(f"Invalid OAuth {name}")
