"""System schemas."""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class SystemInfoResponse(BaseModel):
    """System info response."""
    cpu: Dict[str, Any]
    memory: Dict[str, Any]
    swap: Dict[str, Any]
    disk: Dict[str, Any]
    network: Dict[str, Any]
    os: Dict[str, Any]
    boot_time: str
    uptime_seconds: float


class CommandRequest(BaseModel):
    """Run command request."""
    command: str
    cwd: Optional[str] = None
    timeout: int = 30


class CommandResponse(BaseModel):
    """Command response."""
    command: str
    exit_code: int
    stdout: str
    stderr: str
    success: bool


class AppRequest(BaseModel):
    """Open app request."""
    app_name: str
    args: Optional[List[str]] = None


class FileOperationRequest(BaseModel):
    """File operation request."""
    operation: str = Field(..., pattern="^(read|write|list|delete|copy|move|mkdir)$")
    path: str
    content: Optional[str] = None
    destination: Optional[str] = None


class FileOperationResponse(BaseModel):
    """File operation response."""
    operation: str
    path: Optional[str] = None
    content: Optional[str] = None
    size: Optional[int] = None
    items: Optional[List[Dict[str, Any]]] = None
    source: Optional[str] = None
    destination: Optional[str] = None
    status: str
    error: Optional[str] = None


class ScreenshotRequest(BaseModel):
    """Screenshot request."""
    monitor: int = 0
    save_path: Optional[str] = None


class ProcessInfo(BaseModel):
    """Process info."""
    pid: int
    name: str
    cpu_percent: Optional[float]
    memory_percent: Optional[float]
    status: str
    started: str


class ProcessListResponse(BaseModel):
    """Process list response."""
    processes: List[ProcessInfo]
    count: int