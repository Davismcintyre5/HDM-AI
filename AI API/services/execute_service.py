# ====================================================================================================
# HDM AI Engine — Execute Service (/v1/execute)
# Local code execution — HARDENED
# ====================================================================================================
#
# ⚠️  This is NOT a real sandbox. It removes obvious RCE vectors but a determined attacker
#     can still escape. For untrusted code, run this service inside:
#       - a container with --network=none, --memory=256m, --pids-limit=64, --read-only
#       - a non-root user, no docker socket, no host mounts
#       - or delegate to Judge0 / Piston
#
# Hardening applied here:
#   - Drop `bash` (highest-risk runtime)
#   - Clear environment (no .env / API keys visible to child)
#   - CPU time + memory + file-size rlimits (POSIX)
#   - Process group kill on timeout
#   - Isolated tempdir per request
#   - No network (relies on container/egress rules — see note)
# ====================================================================================================

import os
import sys
import uuid
import signal
import tempfile
import subprocess
from typing import Dict, Any
from loguru import logger

try:
    import resource  # POSIX only — Windows dev will fall through
except ImportError:
    resource = None


class ExecuteService:
    SUPPORTED = {
        "python": {"ext": "py", "cmd": [sys.executable, "-I"]},   # -I = isolated mode (no user site, no env)
        "javascript": {"ext": "js", "cmd": ["node", "--no-warnings"]},
        # "bash" removed intentionally.
    }

    TIMEOUT_SECONDS = 10
    MAX_OUTPUT_BYTES = 64 * 1024
    MEMORY_BYTES = 256 * 1024 * 1024
    CPU_SECONDS = 5

    async def execute(self, user_id: str, language: str, code: str, stdin: str = "") -> Dict[str, Any]:
        lang = language.lower()
        cfg = self.SUPPORTED.get(lang)
        if not cfg:
            return {"success": False, "error": f"Unsupported language: {language}"}
        if not self._has_runtime(cfg["cmd"][0]):
            return {"success": False, "error": f"{language} runtime not installed."}

        execution_id = str(uuid.uuid4())[:8]

        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                path = os.path.join(tmpdir, f"script.{cfg['ext']}")
                with open(path, "w", encoding="utf-8") as f:
                    f.write(code)

                proc = subprocess.Popen(
                    cfg["cmd"] + [path],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    cwd=tmpdir,
                    env=self._clean_env(),
                    preexec_fn=self._limit_resources if resource else None,
                    start_new_session=True,   # own process group — easy to kill
                )

                try:
                    out, err = proc.communicate(
                        input=(stdin or "").encode(),
                        timeout=self.TIMEOUT_SECONDS,
                    )
                except subprocess.TimeoutExpired:
                    self._kill_group(proc)
                    return {
                        "success": False,
                        "execution_id": execution_id,
                        "error": f"Execution timed out ({self.TIMEOUT_SECONDS}s limit)",
                        "status": "timeout",
                    }

                stdout = self._truncate(out.decode(errors="replace"))
                stderr = self._truncate(err.decode(errors="replace"))

                logger.info(
                    f"Executed {lang} — exit {proc.returncode} — "
                    f"stdout {len(stdout)}B stderr {len(stderr)}B"
                )

                return {
                    "success": True,
                    "execution_id": execution_id,
                    "stdout": stdout,
                    "stderr": stderr,
                    "exit_code": proc.returncode,
                    "status": "completed" if proc.returncode == 0 else "error",
                }

        except Exception as e:
            logger.error(f"Execution failed: {e}")
            return {"success": False, "error": str(e)[:200]}

    # ------------------------------------------------------------------------------------------------

    @staticmethod
    def _clean_env() -> dict:
        """Minimal environment — no .env, no API keys, no proxy vars."""
        return {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "LANG": "C.UTF-8",
            "HOME": "/tmp",
            "PYTHONDONTWRITEBYTECODE": "1",
            "NODE_NO_WARNINGS": "1",
        }

    def _limit_resources(self):
        """Called in the child process before exec — POSIX only."""
        if resource is None:
            return
        try:
            resource.setrlimit(resource.RLIMIT_CPU, (self.CPU_SECONDS, self.CPU_SECONDS))
            resource.setrlimit(resource.RLIMIT_AS, (self.MEMORY_BYTES, self.MEMORY_BYTES))
            resource.setrlimit(resource.RLIMIT_FSIZE, (self.MAX_OUTPUT_BYTES * 4, self.MAX_OUTPUT_BYTES * 4))
            resource.setrlimit(resource.RLIMIT_NPROC, (32, 32))
            resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
            os.setsid()
        except Exception:
            pass  # best-effort

    @staticmethod
    def _kill_group(proc: subprocess.Popen):
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass

    @staticmethod
    def _truncate(text: str) -> str:
        if len(text.encode()) <= ExecuteService.MAX_OUTPUT_BYTES:
            return text
        return text.encode()[: ExecuteService.MAX_OUTPUT_BYTES].decode(errors="replace") + "\n... [truncated]"

    def _has_runtime(self, cmd: str) -> bool:
        try:
            subprocess.run(
                [cmd, "--version"] if cmd != sys.executable else [cmd, "-c", "print(0)"],
                capture_output=True,
                timeout=3,
                env=self._clean_env(),
            )
            return True
        except Exception:
            return False

    async def get_languages(self) -> Dict[str, Any]:
        langs = []
        for name, cfg in self.SUPPORTED.items():
            available = self._has_runtime(cfg["cmd"][0])
            langs.append({
                "name": name,
                "available": available,
                "status": "ready" if available else "not installed",
            })
        return {"languages": langs}


execute_service = ExecuteService()