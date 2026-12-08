"""System service for local system operations."""
import os
import subprocess
import platform
import shutil
import psutil
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from pathlib import Path
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings


class SystemService:
    """Service for system-level operations."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.upload_dir = Path(settings.UPLOAD_DIR)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    # --- System Info ---

    async def get_system_info(self) -> Dict[str, Any]:
        """Get comprehensive system information."""
        # CPU
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_count = psutil.cpu_count(logical=True)
        cpu_freq = psutil.cpu_freq()

        # Memory
        memory = psutil.virtual_memory()
        swap = psutil.swap_memory()

        # Disk
        disk = psutil.disk_usage("/")
        partitions = []
        for part in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(part.mountpoint)
                partitions.append({
                    "device": part.device,
                    "mountpoint": part.mountpoint,
                    "fstype": part.fstype,
                    "total": usage.total,
                    "used": usage.used,
                    "free": usage.free,
                    "percent": usage.percent,
                })
            except PermissionError:
                pass

        # Network
        net_io = psutil.net_io_counters()
        net_ifaces = psutil.net_if_addrs()

        # Boot time
        boot_time = datetime.fromtimestamp(psutil.boot_time(), tz=timezone.utc)

        # OS
        os_info = {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "python_version": platform.python_version(),
        }

        return {
            "cpu": {
                "percent": cpu_percent,
                "count_logical": cpu_count,
                "count_physical": psutil.cpu_count(logical=False),
                "frequency_mhz": cpu_freq.current if cpu_freq else None,
            },
            "memory": {
                "total": memory.total,
                "available": memory.available,
                "used": memory.used,
                "percent": memory.percent,
            },
            "swap": {
                "total": swap.total,
                "used": swap.used,
                "free": swap.free,
                "percent": swap.percent,
            },
            "disk": {
                "total": disk.total,
                "used": disk.used,
                "free": disk.free,
                "percent": disk.percent,
                "partitions": partitions,
            },
            "network": {
                "bytes_sent": net_io.bytes_sent,
                "bytes_recv": net_io.bytes_recv,
                "packets_sent": net_io.packets_sent,
                "packets_recv": net_io.packets_recv,
                "interfaces": {
                    name: [{"family": str(addr.family), "address": addr.address} for addr in addrs]
                    for name, addrs in net_ifaces.items()
                },
            },
            "os": os_info,
            "boot_time": boot_time.isoformat(),
            "uptime_seconds": (datetime.now(timezone.utc) - boot_time).total_seconds(),
        }

    # --- Command Execution ---

    async def run_command(
        self,
        command: str,
        cwd: Optional[str] = None,
        timeout: int = 30,
    ) -> Dict[str, Any]:
        """Run a shell command."""
        try:
            result = subprocess.run(
                command,
                shell=True,
                cwd=cwd or os.getcwd(),
                capture_output=True,
                text=True,
                timeout=timeout,
            )

            return {
                "command": command,
                "exit_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "success": result.returncode == 0,
            }
        except subprocess.TimeoutExpired:
            return {
                "command": command,
                "exit_code": -1,
                "stdout": "",
                "stderr": f"Command timed out after {timeout} seconds",
                "success": False,
            }
        except Exception as e:
            return {
                "command": command,
                "exit_code": -1,
                "stdout": "",
                "stderr": str(e),
                "success": False,
            }

    # --- Application Control ---

    async def open_app(self, app_name: str, args: Optional[List[str]] = None) -> Dict[str, Any]:
        """Open an application."""
        try:
            system = platform.system()

            if system == "Darwin":  # macOS
                cmd = ["open", "-a", app_name]
                if args:
                    cmd.extend(["--args"] + args)
            elif system == "Windows":
                # Try to find the app
                if app_name.endswith(".exe"):
                    cmd = [app_name]
                else:
                    cmd = ["start", "", app_name]
                if args:
                    cmd.extend(args)
            else:  # Linux
                cmd = [app_name]
                if args:
                    cmd.extend(args)

            if system == "Windows":
                process = subprocess.Popen(cmd, shell=True)
            else:
                process = subprocess.Popen(cmd)

            return {
                "app": app_name,
                "pid": process.pid,
                "status": "started",
            }

        except FileNotFoundError:
            return {
                "app": app_name,
                "status": "error",
                "error": f"Application '{app_name}' not found",
            }
        except Exception as e:
            return {
                "app": app_name,
                "status": "error",
                "error": str(e),
            }

    async def get_running_processes(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get list of running processes."""
        processes = []

        for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent", "status", "create_time"]):
            try:
                info = proc.info
                processes.append({
                    "pid": info["pid"],
                    "name": info["name"],
                    "cpu_percent": info["cpu_percent"],
                    "memory_percent": info["memory_percent"],
                    "status": info["status"],
                    "started": datetime.fromtimestamp(info["create_time"], tz=timezone.utc).isoformat(),
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

        # Sort by CPU usage
        processes.sort(key=lambda x: x["cpu_percent"] or 0, reverse=True)
        return processes[:limit]

    # --- Screenshot ---

    async def take_screenshot(
        self,
        monitor: int = 0,
        save_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Take a screenshot."""
        try:
            if save_path is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                save_path = str(self.upload_dir / f"screenshot_{timestamp}.png")

            import pyautogui
            screenshot = pyautogui.screenshot()
            screenshot.save(save_path)

            return {
                "path": save_path,
                "size": os.path.getsize(save_path),
                "width": screenshot.width,
                "height": screenshot.height,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

        except Exception as e:
            return {
                "error": str(e),
                "status": "failed",
            }

    # --- File Operations ---

    async def file_operation(
        self,
        operation: str,
        path: str,
        content: Optional[str] = None,
        destination: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Perform file operations."""
        path = Path(path).resolve()

        try:
            if operation == "read":
                if not path.exists():
                    return {"error": "File not found", "status": "error"}

                if path.is_dir():
                    return {"error": "Path is a directory", "status": "error"}

                with open(path, "r", encoding="utf-8") as f:
                    data = f.read()

                return {
                    "operation": "read",
                    "path": str(path),
                    "content": data,
                    "size": len(data),
                    "status": "success",
                }

            elif operation == "write":
                path.parent.mkdir(parents=True, exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content or "")

                return {
                    "operation": "write",
                    "path": str(path),
                    "size": len(content or ""),
                    "status": "success",
                }

            elif operation == "list":
                if not path.exists():
                    return {"error": "Path not found", "status": "error"}

                if path.is_file():
                    return {
                        "operation": "list",
                        "path": str(path),
                        "items": [{
                            "name": path.name,
                            "type": "file",
                            "size": path.stat().st_size,
                            "modified": datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).isoformat(),
                        }],
                        "status": "success",
                    }

                items = []
                for item in path.iterdir():
                    stat = item.stat()
                    items.append({
                        "name": item.name,
                        "type": "directory" if item.is_dir() else "file",
                        "size": stat.st_size,
                        "modified": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
                    })

                return {
                    "operation": "list",
                    "path": str(path),
                    "items": items,
                    "count": len(items),
                    "status": "success",
                }

            elif operation == "delete":
                if not path.exists():
                    return {"error": "Path not found", "status": "error"}

                if path.is_dir():
                    shutil.rmtree(path)
                else:
                    path.unlink()

                return {
                    "operation": "delete",
                    "path": str(path),
                    "status": "success",
                }

            elif operation == "copy":
                if not path.exists():
                    return {"error": "Source not found", "status": "error"}

                dest = Path(destination).resolve()
                dest.parent.mkdir(parents=True, exist_ok=True)

                if path.is_dir():
                    shutil.copytree(path, dest)
                else:
                    shutil.copy2(path, dest)

                return {
                    "operation": "copy",
                    "source": str(path),
                    "destination": str(dest),
                    "status": "success",
                }

            elif operation == "move":
                if not path.exists():
                    return {"error": "Source not found", "status": "error"}

                dest = Path(destination).resolve()
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(path), str(dest))

                return {
                    "operation": "move",
                    "source": str(path),
                    "destination": str(dest),
                    "status": "success",
                }

            elif operation == "mkdir":
                path.mkdir(parents=True, exist_ok=True)

                return {
                    "operation": "mkdir",
                    "path": str(path),
                    "status": "success",
                }

            else:
                return {
                    "error": f"Unknown operation: {operation}",
                    "status": "error",
                }

        except Exception as e:
            return {
                "operation": operation,
                "path": str(path),
                "error": str(e),
                "status": "error",
            }

    # --- Window Management (Windows/macOS) ---

    async def get_windows(self) -> List[Dict[str, Any]]:
        """Get list of open windows (platform-specific)."""
        system = platform.system()

        if system == "Windows":
            try:
                import win32gui
                import win32process

                windows = []

                def enum_windows(hwnd, _):
                    if win32gui.IsWindowVisible(hwnd):
                        title = win32gui.GetWindowText(hwnd)
                        if title:
                            _, pid = win32process.GetWindowThreadProcessId(hwnd)
                            rect = win32gui.GetWindowRect(hwnd)
                            windows.append({
                                "hwnd": hwnd,
                                "title": title,
                                "pid": pid,
                                "x": rect[0],
                                "y": rect[1],
                                "width": rect[2] - rect[0],
                                "height": rect[3] - rect[1],
                            })

                win32gui.EnumWindows(enum_windows, None)
                return windows
            except ImportError:
                return [{"error": "win32gui not installed"}]

        elif system == "Darwin":
            try:
                # Use AppleScript to get windows
                script = '''
                tell application "System Events"
                    set windowList to {}
                    repeat with proc in (processes where background only is false)
                        try
                            set procName to name of proc
                            set procPid to unix id of proc
                            repeat with w in windows of proc
                                set end of windowList to {name:procName, pid:procPid, title:name of w}
                            end repeat
                        end try
                    end repeat
                    return windowList
                end tell
                '''
                result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
                # Parse result - simplified
                return [{"raw": result.stdout}]
            except Exception:
                return [{"error": "Failed to get windows on macOS"}]

        else:
            # Linux - would need wmctrl or similar
            return [{"error": "Window listing not implemented for Linux"}]

    # --- Keyboard/Mouse Automation ---

    async def type_text(self, text: str, interval: float = 0.05) -> Dict[str, Any]:
        """Type text at current cursor position."""
        try:
            import pyautogui
            pyautogui.write(text, interval=interval)
            return {"status": "success", "text": text}
        except Exception as e:
            return {"status": "error", "error": str(e)}

    async def press_key(self, key: str) -> Dict[str, Any]:
        """Press a key."""
        try:
            import pyautogui
            pyautogui.press(key)
            return {"status": "success", "key": key}
        except Exception as e:
            return {"status": "error", "error": str(e)}

    async def hotkey(self, *keys: str) -> Dict[str, Any]:
        """Press a hotkey combination."""
        try:
            import pyautogui
            pyautogui.hotkey(*keys)
            return {"status": "success", "keys": keys}
        except Exception as e:
            return {"status": "error", "error": str(e)}

    async def click(self, x: int, y: int, button: str = "left") -> Dict[str, Any]:
        """Click at coordinates."""
        try:
            import pyautogui
            pyautogui.click(x, y, button=button)
            return {"status": "success", "x": x, "y": y}
        except Exception as e:
            return {"status": "error", "error": str(e)}
