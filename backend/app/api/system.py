"""System API routes."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.user import User
from app.schemas.system import (
    SystemInfoResponse,
    CommandRequest,
    CommandResponse,
    AppRequest,
    FileOperationRequest,
    FileOperationResponse,
    ScreenshotRequest,
    ProcessListResponse,
)
from app.services.system import SystemService


router = APIRouter(prefix="/system", tags=["System"])


@router.get("/info", response_model=SystemInfoResponse)
async def get_system_info(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get system information."""
    system_service = SystemService(db)
    info = await system_service.get_system_info()
    return info


@router.post("/command", response_model=CommandResponse)
async def run_command(
    request: CommandRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Run a shell command."""
    system_service = SystemService(db)
    result = await system_service.run_command(
        command=request.command,
        cwd=request.cwd,
        timeout=request.timeout,
    )
    return result


@router.post("/open-app")
async def open_app(
    request: AppRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Open an application."""
    system_service = SystemService(db)
    result = await system_service.open_app(
        app_name=request.app_name,
        args=request.args,
    )
    return result


@router.post("/screenshot", response_model=FileOperationResponse)
async def take_screenshot(
    request: ScreenshotRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Take a screenshot."""
    system_service = SystemService(db)
    result = await system_service.take_screenshot(
        monitor=request.monitor,
        save_path=request.save_path,
    )
    return result


@router.get("/processes", response_model=ProcessListResponse)
async def get_processes(
    limit: int = Query(20, le=100),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get running processes."""
    system_service = SystemService(db)
    processes = await system_service.get_running_processes(limit=limit)
    return {"processes": processes, "count": len(processes)}


@router.post("/file", response_model=FileOperationResponse)
async def file_operation(
    request: FileOperationRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Perform file operations."""
    system_service = SystemService(db)
    result = await system_service.file_operation(
        operation=request.operation,
        path=request.path,
        content=request.content,
        destination=request.destination,
    )
    return result


@router.get("/windows")
async def get_windows(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get open windows."""
    system_service = SystemService(db)
    windows = await system_service.get_windows()
    return {"windows": windows}