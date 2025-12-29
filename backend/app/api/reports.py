"""Report API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from pydantic import BaseModel, Field
import uuid
import logging

from app.core.database import get_db
from app.services.reports.report_service import ReportService
from app.services.reports.template_system import TemplateSystem
from app.services.reports.scheduler import ReportScheduler, ScheduleFrequency

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])

# Initialize services
report_service = ReportService()
template_system = TemplateSystem()
report_scheduler = ReportScheduler(report_service)


# Request/Response Models
class GenerateReportRequest(BaseModel):
    """Request model for generating a report"""
    report_type: str = Field(..., description="Report type: excel, powerpoint, pdf")
    title: str = Field(..., description="Report title")
    parameters: dict = Field(default_factory=dict, description="Report parameters")


class GenerateReportFromTemplateRequest(BaseModel):
    """Request model for generating report from template"""
    template_id: str = Field(..., description="Template ID")
    parameters: dict = Field(..., description="Template parameters")


class CreateScheduleRequest(BaseModel):
    """Request model for creating a schedule"""
    report_type: str = Field(..., description="Report type: excel, powerpoint, pdf")
    title: str = Field(..., description="Report title")
    parameters: dict = Field(default_factory=dict, description="Report parameters")
    frequency: str = Field(..., description="Schedule frequency: daily, weekly, monthly")
    email_recipients: List[str] = Field(default_factory=list, description="Email recipients for report delivery")


class UpdateScheduleRequest(BaseModel):
    """Request model for updating a schedule"""
    title: Optional[str] = None
    parameters: Optional[dict] = None
    frequency: Optional[str] = None
    email_recipients: Optional[List[str]] = None
    is_active: Optional[bool] = None


class ReportResponse(BaseModel):
    """Response model for report"""
    id: str
    user_id: str
    report_type: str
    title: str
    status: str
    file_path: Optional[str]
    file_size_bytes: Optional[int]
    created_at: str
    completed_at: Optional[str]


class ScheduleResponse(BaseModel):
    """Response model for schedule"""
    id: str
    user_id: str
    report_type: str
    title: str
    frequency: str
    email_recipients: List[str]
    next_run: str
    last_run: Optional[str]
    is_active: bool


class TemplateResponse(BaseModel):
    """Response model for template"""
    id: str
    name: str
    description: str
    report_type: str
    parameters: dict


# Helper function to get user ID (simplified - would use auth in production)
async def get_current_user_id() -> str:
    """Get current user ID from authentication (simplified)"""
    # TODO: Implement proper authentication
    return "default-user-id"


# API Endpoints
@router.post("/generate", response_model=ReportResponse)
async def generate_report(
    request: GenerateReportRequest,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Generate a new report
    
    - **report_type**: Type of report (excel, powerpoint, pdf)
    - **title**: Report title
    - **parameters**: Report parameters (date_range, filters, etc.)
    """
    try:
        # Validate report type
        if request.report_type not in ["excel", "powerpoint", "pdf"]:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid report type: {request.report_type}"
            )
        
        # Generate report
        report = await report_service.generate_report(
            user_id=user_id,
            report_type=request.report_type,
            title=request.title,
            parameters=request.parameters,
            db=db
        )
        
        return ReportResponse(
            id=str(report.id),
            user_id=str(report.user_id),
            report_type=report.report_type,
            title=report.title,
            status=report.status,
            file_path=report.file_path,
            file_size_bytes=report.file_size_bytes,
            created_at=report.created_at.isoformat() if report.created_at else None,
            completed_at=report.completed_at.isoformat() if report.completed_at else None
        )
        
    except Exception as e:
        logger.error(f"Error generating report: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate-from-template", response_model=ReportResponse)
async def generate_report_from_template(
    request: GenerateReportFromTemplateRequest,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Generate a report from a template
    
    - **template_id**: Template ID to use
    - **parameters**: Template parameters
    """
    try:
        # Get template
        template = await template_system.get_template(request.template_id)
        
        if not template:
            raise HTTPException(
                status_code=404,
                detail=f"Template not found: {request.template_id}"
            )
        
        # Validate parameters
        is_valid, errors = await template_system.validate_template_parameters(
            request.template_id,
            request.parameters
        )
        
        if not is_valid:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid parameters: {', '.join(errors)}"
            )
        
        # Generate report
        report = await report_service.generate_report(
            user_id=user_id,
            report_type=template["report_type"],
            title=request.parameters.get("title", template["name"]),
            parameters=request.parameters,
            db=db
        )
        
        return ReportResponse(
            id=str(report.id),
            user_id=str(report.user_id),
            report_type=report.report_type,
            title=report.title,
            status=report.status,
            file_path=report.file_path,
            file_size_bytes=report.file_size_bytes,
            created_at=report.created_at.isoformat() if report.created_at else None,
            completed_at=report.completed_at.isoformat() if report.completed_at else None
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating report from template: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("", response_model=List[ReportResponse])
async def list_reports(
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    List all reports for the current user
    
    - **limit**: Maximum number of reports to return (default: 50)
    - **offset**: Offset for pagination (default: 0)
    """
    try:
        reports = await report_service.list_reports(
            user_id=user_id,
            db=db,
            limit=limit,
            offset=offset
        )
        
        return [
            ReportResponse(
                id=str(report.id),
                user_id=str(report.user_id),
                report_type=report.report_type,
                title=report.title,
                status=report.status,
                file_path=report.file_path,
                file_size_bytes=report.file_size_bytes,
                created_at=report.created_at.isoformat() if report.created_at else None,
                completed_at=report.completed_at.isoformat() if report.completed_at else None
            )
            for report in reports
        ]
        
    except Exception as e:
        logger.error(f"Error listing reports: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{report_id}", response_model=ReportResponse)
async def get_report(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Get a specific report by ID
    
    - **report_id**: Report ID
    """
    try:
        report = await report_service.get_report(report_id, user_id, db)
        
        if not report:
            raise HTTPException(
                status_code=404,
                detail=f"Report not found: {report_id}"
            )
        
        return ReportResponse(
            id=str(report.id),
            user_id=str(report.user_id),
            report_type=report.report_type,
            title=report.title,
            status=report.status,
            file_path=report.file_path,
            file_size_bytes=report.file_size_bytes,
            created_at=report.created_at.isoformat() if report.created_at else None,
            completed_at=report.completed_at.isoformat() if report.completed_at else None
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting report: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{report_id}/download")
async def download_report(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Download a report file
    
    - **report_id**: Report ID
    """
    try:
        report = await report_service.get_report(report_id, user_id, db)
        
        if not report:
            raise HTTPException(
                status_code=404,
                detail=f"Report not found: {report_id}"
            )
        
        if report.status != "completed":
            raise HTTPException(
                status_code=400,
                detail=f"Report is not ready for download. Status: {report.status}"
            )
        
        if not report.file_path:
            raise HTTPException(
                status_code=404,
                detail="Report file not found"
            )
        
        # Determine media type
        media_types = {
            "excel": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "powerpoint": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            "pdf": "application/pdf"
        }
        
        media_type = media_types.get(report.report_type, "application/octet-stream")
        
        # Generate filename
        filename = f"{report.title.replace(' ', '_')}.{report.report_type}"
        
        return FileResponse(
            path=report.file_path,
            media_type=media_type,
            filename=filename
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading report: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{report_id}")
async def delete_report(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Delete a report
    
    - **report_id**: Report ID
    """
    try:
        success = await report_service.delete_report(report_id, user_id, db)
        
        if not success:
            raise HTTPException(
                status_code=404,
                detail=f"Report not found: {report_id}"
            )
        
        return {"message": "Report deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting report: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{report_id}/export/csv")
async def export_report_csv(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Export report data to CSV format
    
    - **report_id**: Report ID
    """
    try:
        csv_path = await report_service.export_to_csv(report_id, user_id, db)
        
        if not csv_path:
            raise HTTPException(
                status_code=404,
                detail=f"Report not found or has no data: {report_id}"
            )
        
        filename = f"report_{report_id}_export.csv"
        
        return FileResponse(
            path=csv_path,
            media_type="text/csv",
            filename=filename
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting report to CSV: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{report_id}/export/json")
async def export_report_json(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Export report data to JSON format
    
    - **report_id**: Report ID
    """
    try:
        json_path = await report_service.export_to_json(report_id, user_id, db)
        
        if not json_path:
            raise HTTPException(
                status_code=404,
                detail=f"Report not found or has no data: {report_id}"
            )
        
        filename = f"report_{report_id}_export.json"
        
        return FileResponse(
            path=json_path,
            media_type="application/json",
            filename=filename
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting report to JSON: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# Template Endpoints
@router.get("/templates", response_model=List[TemplateResponse])
async def list_templates():
    """
    List all available report templates
    """
    try:
        templates = await template_system.list_templates()
        
        return [
            TemplateResponse(
                id=template["id"],
                name=template["name"],
                description=template["description"],
                report_type=template["report_type"],
                parameters=template["parameters"]
            )
            for template in templates
        ]
        
    except Exception as e:
        logger.error(f"Error listing templates: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/templates/{template_id}", response_model=TemplateResponse)
async def get_template(template_id: str):
    """
    Get a specific template by ID
    
    - **template_id**: Template ID
    """
    try:
        template = await template_system.get_template(template_id)
        
        if not template:
            raise HTTPException(
                status_code=404,
                detail=f"Template not found: {template_id}"
            )
        
        return TemplateResponse(
            id=template["id"],
            name=template["name"],
            description=template["description"],
            report_type=template["report_type"],
            parameters=template.get("parameters", {})
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting template: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# Schedule Endpoints
@router.post("/schedules", response_model=ScheduleResponse)
async def create_schedule(
    request: CreateScheduleRequest,
    db: AsyncSession = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """
    Create a new scheduled report
    
    - **report_type**: Type of report (excel, powerpoint, pdf)
    - **title**: Report title
    - **parameters**: Report parameters
    - **frequency**: Schedule frequency (daily, weekly, monthly)
    - **email_recipients**: List of email addresses for delivery
    """
    try:
        # Validate frequency
        if request.frequency not in ["daily", "weekly", "monthly"]:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid frequency: {request.frequency}"
            )
        
        # Create schedule
        schedule = await report_scheduler.create_schedule(
            user_id=user_id,
            report_type=request.report_type,
            title=request.title,
            parameters=request.parameters,
            frequency=ScheduleFrequency(request.frequency),
            email_recipients=request.email_recipients,
            db=db
        )
        
        return ScheduleResponse(
            id=schedule["id"],
            user_id=schedule["user_id"],
            report_type=schedule["report_type"],
            title=schedule["title"],
            frequency=schedule["frequency"],
            email_recipients=schedule["email_recipients"],
            next_run=schedule["next_run"],
            last_run=schedule["last_run"],
            is_active=schedule["is_active"]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating schedule: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/schedules", response_model=List[ScheduleResponse])
async def list_schedules(
    user_id: str = Depends(get_current_user_id)
):
    """
    List all scheduled reports for the current user
    """
    try:
        schedules = await report_scheduler.list_schedules(user_id)
        
        return [
            ScheduleResponse(
                id=schedule["id"],
                user_id=schedule["user_id"],
                report_type=schedule["report_type"],
                title=schedule["title"],
                frequency=schedule["frequency"],
                email_recipients=schedule["email_recipients"],
                next_run=schedule["next_run"],
                last_run=schedule["last_run"],
                is_active=schedule["is_active"]
            )
            for schedule in schedules
        ]
        
    except Exception as e:
        logger.error(f"Error listing schedules: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/schedules/{schedule_id}", response_model=ScheduleResponse)
async def get_schedule(
    schedule_id: str,
    user_id: str = Depends(get_current_user_id)
):
    """
    Get a specific schedule by ID
    
    - **schedule_id**: Schedule ID
    """
    try:
        schedule = await report_scheduler.get_schedule(schedule_id, user_id)
        
        if not schedule:
            raise HTTPException(
                status_code=404,
                detail=f"Schedule not found: {schedule_id}"
            )
        
        return ScheduleResponse(
            id=schedule["id"],
            user_id=schedule["user_id"],
            report_type=schedule["report_type"],
            title=schedule["title"],
            frequency=schedule["frequency"],
            email_recipients=schedule["email_recipients"],
            next_run=schedule["next_run"],
            last_run=schedule["last_run"],
            is_active=schedule["is_active"]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting schedule: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/schedules/{schedule_id}", response_model=ScheduleResponse)
async def update_schedule(
    schedule_id: str,
    request: UpdateScheduleRequest,
    user_id: str = Depends(get_current_user_id)
):
    """
    Update a scheduled report
    
    - **schedule_id**: Schedule ID
    - **title**: New title (optional)
    - **parameters**: New parameters (optional)
    - **frequency**: New frequency (optional)
    - **email_recipients**: New email recipients (optional)
    - **is_active**: New active status (optional)
    """
    try:
        # Build updates dict with only provided fields
        updates = {}
        if request.title is not None:
            updates["title"] = request.title
        if request.parameters is not None:
            updates["parameters"] = request.parameters
        if request.frequency is not None:
            updates["frequency"] = request.frequency
        if request.email_recipients is not None:
            updates["email_recipients"] = request.email_recipients
        if request.is_active is not None:
            updates["is_active"] = request.is_active
        
        # Update schedule
        schedule = await report_scheduler.update_schedule(
            schedule_id,
            user_id,
            updates
        )
        
        if not schedule:
            raise HTTPException(
                status_code=404,
                detail=f"Schedule not found: {schedule_id}"
            )
        
        return ScheduleResponse(
            id=schedule["id"],
            user_id=schedule["user_id"],
            report_type=schedule["report_type"],
            title=schedule["title"],
            frequency=schedule["frequency"],
            email_recipients=schedule["email_recipients"],
            next_run=schedule["next_run"],
            last_run=schedule["last_run"],
            is_active=schedule["is_active"]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating schedule: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/schedules/{schedule_id}")
async def delete_schedule(
    schedule_id: str,
    user_id: str = Depends(get_current_user_id)
):
    """
    Delete a scheduled report
    
    - **schedule_id**: Schedule ID
    """
    try:
        success = await report_scheduler.delete_schedule(schedule_id, user_id)
        
        if not success:
            raise HTTPException(
                status_code=404,
                detail=f"Schedule not found: {schedule_id}"
            )
        
        return {"message": "Schedule deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting schedule: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/schedules/{schedule_id}/toggle")
async def toggle_schedule(
    schedule_id: str,
    is_active: bool,
    user_id: str = Depends(get_current_user_id)
):
    """
    Toggle a schedule's active status
    
    - **schedule_id**: Schedule ID
    - **is_active**: New active status
    """
    try:
        schedule = await report_scheduler.toggle_schedule(
            schedule_id,
            user_id,
            is_active
        )
        
        if not schedule:
            raise HTTPException(
                status_code=404,
                detail=f"Schedule not found: {schedule_id}"
            )
        
        return ScheduleResponse(
            id=schedule["id"],
            user_id=schedule["user_id"],
            report_type=schedule["report_type"],
            title=schedule["title"],
            frequency=schedule["frequency"],
            email_recipients=schedule["email_recipients"],
            next_run=schedule["next_run"],
            last_run=schedule["last_run"],
            is_active=schedule["is_active"]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error toggling schedule: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# Analytics Endpoint
@router.get("/analytics")
async def get_report_analytics(
    user_id: str = Depends(get_current_user_id)
):
    """
    Get report generation analytics for the current user
    """
    try:
        analytics = await report_service.get_report_analytics(user_id)
        return analytics
        
    except Exception as e:
        logger.error(f"Error getting report analytics: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
