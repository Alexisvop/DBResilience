"""Public command metadata redaction; original argument values stay private."""

import re
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit

_SENSITIVE = re.compile(
    r"password|passwd|token|secret|credential|authorization|cookie|passphrase|api_key|"
    r"private_key|access_key|dsn|conninfo|database_url|passfile|sslkey|sslcert",
    re.I,
)
_DSN = re.compile(r"postgres(?:ql)?://|(?:^|\s)(?:host|hostaddr|dbname|user|password)\s*=", re.I)
_PRIVATE_FLAG = {"env_file", "config", "config_file", "identity_file"}


def sanitize_text(value, secrets, *, root, home):
    text = str(value)
    for secret in sorted(set(secrets), key=len, reverse=True):
        if secret:
            pattern = (
                re.escape(secret[:16]) + r"[a-f0-9]*" if len(secret) >= 64 else re.escape(secret)
            )
            text = re.sub(pattern, "[REDACTED]", text)
    text = re.sub(r"(?i)Bearer\s+[^\s\"']+", "Bearer [REDACTED]", text)
    text = re.sub(r"gh[pousr]_[A-Za-z0-9]{20,}", "[REDACTED]", text)
    text = text.replace(str(root), "<PROJECT_ROOT>").replace(str(home), "<HOME>")
    text = re.sub(r"(?:/home/|/Users/)[^\s\"']+", "<PRIVATE_PATH>", text)
    text = re.sub(
        r"[A-Za-z]:[\\/](?:Users|Documents and Settings)[\\/][^\s\"']+", "<PRIVATE_PATH>", text
    )
    return text


def sanitize_command(argv, secrets, *, root, home):
    """Return safe metadata plus private redaction values for sanitizing captured output."""
    safe = []
    redactions = []
    private_values = list(secrets)
    pending = None
    for index, arg in enumerate(argv):
        key = None
        value = None
        replacement = None
        reason = None
        if pending is not None:
            reason = pending
            pending = None
            private_values.append(arg)
            replacement = "[REDACTED]" if reason == "sensitive_option" else "<PRIVATE_CONFIG>"
        elif arg.startswith("-"):
            option, equals, value = arg.partition("=")
            key = option.lstrip("-").replace("-", "_").lower()
            if _SENSITIVE.search(key) or key in {"key", "pass"}:
                reason = "sensitive_option"
            elif key in {"header", "http_header"}:
                reason = "sensitive_option"
            elif key in _PRIVATE_FLAG:
                reason = "private_configuration_path"
            if reason:
                if equals:
                    private_values.append(value)
                    replacement = option + (
                        "=[REDACTED]" if reason == "sensitive_option" else "=<PRIVATE_CONFIG>"
                    )
                else:
                    pending = reason
                    replacement = option
        elif "=" in arg and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", arg.split("=", 1)[0]):
            key, value = arg.split("=", 1)
            normalized = key.lower()
            if _SENSITIVE.search(normalized):
                reason = "sensitive_environment_assignment"
                private_values.append(value)
                replacement = key + "=[REDACTED]"
            elif normalized in {"dbr_env_file", "pgservicefile"}:
                reason = "private_configuration_path"
                private_values.append(value)
                replacement = key + "=<PRIVATE_CONFIG>"
        url_match = re.search(r"[a-zA-Z][a-zA-Z0-9+.-]*://[^\s]+", arg)
        sensitive_url = False
        if url_match:
            try:
                url = urlsplit(url_match.group())
                sensitive_url = url.username is not None or any(
                    _SENSITIVE.search(key) for key, _ in parse_qsl(url.query)
                )
                if sensitive_url:
                    private_values.extend(
                        unquote(value) for value in (url.username, url.password) if value
                    )
                    private_values.extend(
                        value for key, value in parse_qsl(url.query) if _SENSITIVE.search(key)
                    )
            except ValueError:
                sensitive_url = True
        if replacement is None and (_DSN.search(arg) or sensitive_url):
            reason = "connection_string"
            replacement = "<REDACTED_DSN>"
            private_values.append(arg)
            if "://" in arg:
                try:
                    password = urlsplit(arg).password
                    if password:
                        private_values.extend((password, unquote(password)))
                except ValueError:
                    pass
            for match in re.finditer(
                r"(?:password|token|secret)\s*=\s*('[^']*'|\"[^\"]*\"|\S+)", arg, re.I
            ):
                private_values.append(match.group(1).strip("'\""))
        if replacement is None:
            replacement = sanitize_text(arg, private_values, root=root, home=home)
            if Path(arg).is_absolute() and not arg.startswith(str(root) + "/"):
                replacement = "<PRIVATE_PATH>"
            if ".local/" in replacement or (
                Path(arg).name.startswith(".env") and Path(arg).name != ".env.example"
            ):
                replacement = "<PRIVATE_PATH>"
            if replacement != arg:
                reason = "private_value_or_path"
        safe.append(replacement)
        if reason:
            redactions.append({"index": index, "reason": reason})
    # A later argument can identify a secret also present in an earlier argument.
    safe = [sanitize_text(arg, private_values, root=root, home=home) for arg in safe]
    return {"argv": safe, "argument_redactions": redactions}, private_values
