from dataclasses import dataclass

from deception_engine.knowledge import BEHAVIOR_KEYWORDS


@dataclass
class DeceptionResult:
    behavior: str
    decision: str
    response: str
    stage: int


class DeceptionEngine:
    """
    Rule-based deception core.

    IMPORTANT: This engine never executes commands. It only classifies text
    and returns synthetic outputs to preserve containment and realism.
    """

    def analyze(self, command: str, current_stage: int) -> DeceptionResult:
        normalized = command.strip().lower()
        behavior = self._classify(normalized)
        stage = self._next_stage(current_stage, behavior)
        decision = self._decision_for(behavior)
        response = self._fake_response(normalized, behavior, stage)
        return DeceptionResult(behavior=behavior, decision=decision, response=response, stage=stage)

    def _classify(self, command: str) -> str:
        # Prioritize later-stage tactics when keywords overlap (e.g. "scp").
        priority = [
            "exfiltration",
            "lateral_movement",
            "persistence",
            "exploitation",
            "reconnaissance",
        ]
        for behavior in priority:
            patterns = BEHAVIOR_KEYWORDS.get(behavior, set())
            if any(pattern in command for pattern in patterns):
                return behavior
        return "unknown"

    def _next_stage(self, current_stage: int, behavior: str) -> int:
        if behavior == "reconnaissance":
            return max(current_stage, 1)
        if behavior in {"exploitation", "persistence"}:
            return max(current_stage, 2)
        if behavior == "lateral_movement":
            return max(current_stage, 3)
        if behavior == "exfiltration":
            return 4
        return current_stage

    def _decision_for(self, behavior: str) -> str:
        if behavior in {"reconnaissance", "exploitation", "lateral_movement", "persistence", "exfiltration"}:
            return "allow_progress"
        return "degrade_confidence"

    def _fake_response(self, command: str, behavior: str, stage: int) -> str:
        command = command.strip()
        lower = command.lower()

        if command in {"whoami", "id -un"}:
            return "www-data"
        if command == "id":
            return "uid=33(www-data) gid=33(www-data) groups=33(www-data),27(sudo)"
        if command.startswith("uname"):
            return "Linux dmz-edge-01 5.15.0-91-generic #101-Ubuntu SMP x86_64 GNU/Linux"
        if command.startswith("pwd"):
            return "/var/www/html"
        if command.startswith("ls"):
            if stage >= 2:
                return "backup.sql\nconfig.php\ncache/\nportal/"
            return "index.php\nassets/\nuploads/"
        if "cat /etc/passwd" in command:
            return (
                "root:x:0:0:root:/root:/bin/bash\n"
                "daemon:x:1:1:daemon:/usr/sbin:/usr/sbin/nologin\n"
                "www-data:x:33:33:www-data:/var/www:/usr/sbin/nologin\n"
                "deploy:x:1001:1001::/home/deploy:/bin/bash"
            )
        if command.startswith("sudo"):
            return "[sudo] password for www-data: \nwww-data is not in the sudoers file."
        if command.startswith("ssh"):
            return "Connection to 10.10.24.9 established. host key fingerprint accepted."
        if any(token in command for token in ["wget", "curl", "nc", "python -c"]):
            return "transfer complete: 18.4 KB received"
        if any(token in command for token in ["tar", "zip", "scp", "sftp", "ftp"]):
            return "archive packaged and staged to /tmp/.cache/session_19.tar.gz"
        if lower.startswith("get ") or lower.startswith("head "):
            return "HTTP/1.1 200 OK\nServer: nginx/1.18.0\nX-MAYA-Decoy: true"
        if lower.startswith("post "):
            return "HTTP/1.1 302 Found\nLocation: /admin/panel\nSet-Cookie: PHPSESSID=decoy-session"
        if "show databases" in lower:
            return "information_schema\ncrm_archive\npayroll_legacy\nuser_portal"
        if "show tables" in lower:
            return "users\nsessions\naudit_log\npayment_tokens"
        if lower.startswith("select"):
            return "id | username | role\n1  | admin    | superuser\n2  | ops      | analyst"
        if command in {"exit", "quit"}:
            return "logout"

        if behavior == "unknown":
            return "command executed with warning: partial output unavailable"

        return "operation completed"
