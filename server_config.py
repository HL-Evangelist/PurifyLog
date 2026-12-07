"""Settings for running PurifyLog as a shared server (module "server").

Read from purifylog.conf next to the program, or from the file named in PURIFYLOG_CONFIG.
See purifylog.conf.example for every setting with an explanation.
"""
from __future__ import annotations

import configparser
import os
import socket
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent


@dataclass
class ServerConfig:
    mode: str = "server"                 # "server": sign-in required · "local": one computer, no sign-in
    host: str = "127.0.0.1"              # address to listen on; 0.0.0.0 = every network interface
    port: int = 8765
    public_url: str = ""                 # how people reach it, e.g. https://purifylog.lab.example.org
    allowed_hosts: list = field(default_factory=list)
    tls_cert: str = ""
    tls_key: str = ""
    session_hours: float = 12.0
    min_password_length: int = 10
    max_failed_logins: int = 5
    lockout_minutes: int = 10
    orcid_client_id: str = ""
    orcid_client_secret: str = ""
    orcid_base: str = "https://orcid.org"
    oidc_issuer: str = ""
    oidc_client_id: str = ""
    oidc_client_secret: str = ""
    oidc_label: str = "Sign in with your institution"
    oidc_match: str = "email"            # match people by "email" (or "orcid" when the provider gives one)
    oidc_create_people: bool = False
    backup_copy_dir: str = ""            # optional second place for the daily safety copy (e.g. a network share)
    source: str = ""                     # file the settings came from

    @property
    def https(self) -> bool:
        return bool(self.tls_cert and self.tls_key) or self.public_url.startswith("https://")

    @property
    def orcid_enabled(self) -> bool:
        return bool(self.orcid_client_id and self.orcid_client_secret and self.public_url)

    @property
    def oidc_enabled(self) -> bool:
        return bool(self.oidc_issuer and self.oidc_client_id and self.oidc_client_secret and self.public_url)

    def host_allowed(self, host_header: str) -> bool:
        """Protects against DNS rebinding: only names this server is really reached by are accepted."""
        host = (host_header or "").strip().lower()
        if host.startswith("["):
            name = host[1:host.find("]")] if "]" in host else host
        else:
            name = host.rsplit(":", 1)[0] if host.count(":") == 1 else host
        if name in ("localhost", "127.0.0.1", "::1"):
            return True
        allowed = {h.lower() for h in self.allowed_hosts}
        if self.public_url:
            allowed.add((urlparse(self.public_url).hostname or "").lower())
        if self.host not in ("0.0.0.0", "::", "127.0.0.1", "localhost"):
            allowed.add(self.host.lower())
        if self.mode == "server" and self.host in ("0.0.0.0", "::"):
            try:
                allowed |= {socket.gethostname().lower(), socket.getfqdn().lower()}
            except OSError:
                pass
            if _is_ip(name) and not self.public_url and not self.allowed_hosts:
                return True                  # reached by IP address on the lab network
        return name in allowed


def _is_ip(name: str) -> bool:
    try:
        socket.inet_pton(socket.AF_INET6 if ":" in name else socket.AF_INET, name)
        return True
    except OSError:
        return False


def _bool(v) -> bool:
    return str(v).strip().lower() in ("1", "yes", "true", "on")


def load(path: str | os.PathLike | None = None, default_mode: str = "server") -> ServerConfig:
    cfg = ServerConfig(mode=default_mode)
    p = Path(path or os.environ.get("PURIFYLOG_CONFIG") or ROOT / "purifylog.conf")
    if p.exists():
        cp = configparser.ConfigParser()
        cp.read(p, encoding="utf-8")
        s = cp["server"] if cp.has_section("server") else {}
        cfg.mode = s.get("mode", cfg.mode).strip().lower()
        cfg.host = s.get("host", cfg.host).strip()
        cfg.port = int(s.get("port", cfg.port))
        cfg.public_url = s.get("public_url", "").strip().rstrip("/")
        cfg.allowed_hosts = [h.strip() for h in s.get("allowed_hosts", "").split(",") if h.strip()]
        cfg.tls_cert = s.get("tls_cert", "").strip()
        cfg.tls_key = s.get("tls_key", "").strip()
        cfg.session_hours = float(s.get("session_hours", cfg.session_hours))
        cfg.min_password_length = int(s.get("min_password_length", cfg.min_password_length))
        cfg.max_failed_logins = int(s.get("max_failed_logins", cfg.max_failed_logins))
        cfg.lockout_minutes = int(s.get("lockout_minutes", cfg.lockout_minutes))
        cfg.backup_copy_dir = s.get("backup_copy_dir", "").strip()
        o = cp["orcid"] if cp.has_section("orcid") else {}
        cfg.orcid_client_id = o.get("client_id", "").strip()
        cfg.orcid_client_secret = o.get("client_secret", "").strip()
        cfg.orcid_base = o.get("base_url", cfg.orcid_base).strip().rstrip("/")
        i = cp["institution_login"] if cp.has_section("institution_login") else {}
        cfg.oidc_issuer = i.get("issuer", "").strip().rstrip("/")
        cfg.oidc_client_id = i.get("client_id", "").strip()
        cfg.oidc_client_secret = i.get("client_secret", "").strip()
        cfg.oidc_label = i.get("button_label", cfg.oidc_label).strip()
        cfg.oidc_match = i.get("match_people_by", cfg.oidc_match).strip().lower()
        cfg.oidc_create_people = _bool(i.get("create_people", "no"))
        cfg.source = str(p)
    # Secrets may also come from the environment, so they need not sit in a file.
    cfg.orcid_client_secret = os.environ.get("PURIFYLOG_ORCID_CLIENT_SECRET", cfg.orcid_client_secret)
    cfg.oidc_client_secret = os.environ.get("PURIFYLOG_OIDC_CLIENT_SECRET", cfg.oidc_client_secret)
    if cfg.mode not in ("server", "local"):
        raise ValueError(f"{p}: mode must be 'server' or 'local', not {cfg.mode!r}")
    if bool(cfg.tls_cert) != bool(cfg.tls_key):
        raise ValueError(f"{p}: give both tls_cert and tls_key, or neither")
    if cfg.mode == "local" and cfg.host not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError(f"{p}: mode = local only listens on this computer (host 127.0.0.1). Use mode = server to share it.")
    return cfg
