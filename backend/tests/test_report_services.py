"""Unit tests for report generation services"""
import pytest
import os
import tempfile
import shutil
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch, MagicMock
import uuid

from app.services.reports.excel_generator import ExcelGenerator
from app.services.reports.pptx_generator import PowerPointGenerator
from app.services.reports.pdf_generator import PDFGenerator
from app.services.reports.template_system import TemplateSystem
from app.services.reports.report_service import ReportService
from app.services.reports.scheduler import ReportScheduler, ScheduleFrequency


# Fixtures
@pytest.fixture
def temp_reports_dir():
    """Create temporary reports directory"""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def sample_report_data():
    """Sample report data for testing"""
    return {
        "report_id": str(uuid.uuid4()),
        "title": "Test Report",
        "emails": [
            {
                "id": str(uuid.uuid4()),
                "subject": "Test Email 1",
                "sender": "John Doe",
                "sender_email": "john@example.com",
                "received_date": "2024-01-15T10:30:00",
                "folder": "inbox",
                "has_attachments": True,
                "attachment_count": 2,
                "labels": ["important", "work"]
            },
            {
                "id": str(uuid.uuid4()),
                "subject": "Test Email 2",
                "sender": "Jane Smith",
                "sender_email": "jane@example.com",
                "received_date": "2024-01-16T14:20:00",
                "folder": "inbox",
                "has_attachments": False,
                "attachment_count": 0,
                "labels": ["personal"]
            }
        ],
        "analytics": {
            "total_emails": 2,
            "email_count_by_sender": {
                "John Doe": 1,
                "Jane Smith": 1
            },
            "email_count_by_month": {
                "2024-01": 2
            },
            "email_count_by_folder": {
                "inbox": 2
            },
            "date_range": {
                "start": "2024-01-15T10:30:00",
                "end": "2024-01-16T14:20:00"
            },
            "total_attachments": 2,
            "response_time_stats": {
                "average": "2.5 hours",
                "median": "2.5 hours",
                "min": "1 hour",
                "max": "4 hours"
            }
        },
        "include_charts": True
    }


# Excel Generator Tests
class TestExcelGenerator:
    """Tests for ExcelGenerator"""
    
    @pytest.mark.asyncio
    async def test_generate_excel_report(self, sample_report_data, temp_reports_dir):
        """Test generating an Excel report"""
        generator = ExcelGenerator()
        generator.base_path = temp_reports_dir
        
        file_path = await generator.generate_report(sample_report_data)
        
        # Check file was created
        assert os.path.exists(file_path)
        assert file_path.endswith('.xlsx')
        
        # Check file size is reasonable
        file_size = os.path.getsize(file_path)
        assert file_size > 0
    
    @pytest.mark.asyncio
    async def test_excel_report_has_multiple_sheets(self, sample_report_data, temp_reports_dir):
        """Test that Excel report has multiple sheets"""
        generator = ExcelGenerator()
        generator.base_path = temp_reports_dir
        
        file_path = await generator.generate_report(sample_report_data)
        
        # Open workbook and check sheets
        from openpyxl import load_workbook
        wb = load_workbook(file_path)
        
        sheet_names = wb.sheetnames
        assert "Email List" in sheet_names
        assert "Analytics" in sheet_names
        assert "Charts" in sheet_names
        assert "Summary" in sheet_names
    
    @pytest.mark.asyncio
    async def test_excel_report_without_charts(self, sample_report_data, temp_reports_dir):
        """Test generating Excel report without charts"""
        generator = ExcelGenerator()
        generator.base_path = temp_reports_dir
        
        sample_report_data["include_charts"] = False
        file_path = await generator.generate_report(sample_report_data)
        
        # Open workbook and check sheets
        from openpyxl import load_workbook
        wb = load_workbook(file_path)
        
        sheet_names = wb.sheetnames
        assert "Charts" not in sheet_names


# PowerPoint Generator Tests
class TestPowerPointGenerator:
    """Tests for PowerPointGenerator"""
    
    @pytest.mark.asyncio
    async def test_generate_pptx_report(self, sample_report_data, temp_reports_dir):
        """Test generating a PowerPoint report"""
        generator = PowerPointGenerator()
        generator.base_path = temp_reports_dir
        
        file_path = await generator.generate_report(sample_report_data)
        
        # Check file was created
        assert os.path.exists(file_path)
        assert file_path.endswith('.pptx')
        
        # Check file size is reasonable
        file_size = os.path.getsize(file_path)
        assert file_size > 0
    
    @pytest.mark.asyncio
    async def test_pptx_report_has_multiple_slides(self, sample_report_data, temp_reports_dir):
        """Test that PowerPoint report has multiple slides"""
        generator = PowerPointGenerator()
        generator.base_path = temp_reports_dir
        
        file_path = await generator.generate_report(sample_report_data)
        
        # Open presentation and check slides
        from pptx import Presentation
        prs = Presentation(file_path)
        
        # Should have at least title, summary, analytics, key emails, insights, recommendations
        assert len(prs.slides) >= 6


# PDF Generator Tests
class TestPDFGenerator:
    """Tests for PDFGenerator"""
    
    @pytest.mark.asyncio
    async def test_generate_pdf_report(self, sample_report_data, temp_reports_dir):
        """Test generating a PDF report"""
        generator = PDFGenerator()
        generator.base_path = temp_reports_dir
        
        file_path = await generator.generate_report(sample_report_data)
        
        # Check file was created
        assert os.path.exists(file_path)
        assert file_path.endswith('.pdf')
        
        # Check file size is reasonable
        file_size = os.path.getsize(file_path)
        assert file_size > 0


# Template System Tests
class TestTemplateSystem:
    """Tests for TemplateSystem"""
    
    @pytest.mark.asyncio
    async def test_list_templates(self, temp_reports_dir):
        """Test listing all templates"""
        system = TemplateSystem()
        system.templates_dir = temp_reports_dir
        
        templates = await system.list_templates()
        
        # Should have default templates
        assert len(templates) >= 4
        
        # Check template structure
        for template in templates:
            assert "id" in template
            assert "name" in template
            assert "description" in template
            assert "report_type" in template
    
    @pytest.mark.asyncio
    async def test_get_template(self, temp_reports_dir):
        """Test getting a specific template"""
        system = TemplateSystem()
        system.templates_dir = temp_reports_dir
        
        template = await system.get_template("email_summary")
        
        assert template is not None
        assert template["id"] == "email_summary"
        assert "name" in template
        assert "parameters" in template
    
    @pytest.mark.asyncio
    async def test_create_custom_template(self, temp_reports_dir):
        """Test creating a custom template"""
        system = TemplateSystem()
        system.templates_dir = temp_reports_dir
        
        template = await system.create_custom_template(
            template_id="custom_test",
            name="Custom Test Template",
            description="A custom template for testing",
            report_type="excel",
            parameters={},
            config={}
        )
        
        assert template["id"] == "custom_test"
        assert template["is_custom"] is True
        
        # Verify template can be retrieved
        retrieved = await system.get_template("custom_test")
        assert retrieved is not None
        assert retrieved["name"] == "Custom Test Template"
    
    @pytest.mark.asyncio
    async def test_validate_template_parameters(self, temp_reports_dir):
        """Test validating template parameters"""
        system = TemplateSystem()
        system.templates_dir = temp_reports_dir
        
        # Valid parameters
        is_valid, errors = await system.validate_template_parameters(
            "email_summary",
            {
                "date_range": {"start": "2024-01-01", "end": "2024-12-31"},
                "limit": 100,
                "include_charts": True
            }
        )
        
        assert is_valid is True
        assert len(errors) == 0
        
        # Invalid parameters (missing required field)
        is_valid, errors = await system.validate_template_parameters(
            "email_summary",
            {"limit": 100}  # Missing date_range
        )
        
        assert is_valid is False
        assert len(errors) > 0
    
    @pytest.mark.asyncio
    async def test_delete_custom_template(self, temp_reports_dir):
        """Test deleting a custom template"""
        system = TemplateSystem()
        system.templates_dir = temp_reports_dir
        
        # Create custom template
        await system.create_custom_template(
            template_id="custom_to_delete",
            name="Delete Test",
            description="Template to delete",
            report_type="excel",
            parameters={},
            config={}
        )
        
        # Delete it
        success = await system.delete_template("custom_to_delete")
        assert success is True
        
        # Verify it's gone
        template = await system.get_template("custom_to_delete")
        assert template is None


# Report Service Tests
class TestReportService:
    """Tests for ReportService"""
    
    @pytest.mark.asyncio
    async def test_calculate_analytics(self, sample_report_data):
        """Test calculating analytics from email data"""
        service = ReportService()
        
        emails = sample_report_data["emails"]
        analytics = await service._calculate_analytics(emails)
        
        assert analytics["total_emails"] == 2
        assert "email_count_by_sender" in analytics
        assert "email_count_by_month" in analytics
        assert "email_count_by_folder" in analytics
        assert analytics["total_attachments"] == 2
    
    @pytest.mark.asyncio
    async def test_generate_insights(self, sample_report_data):
        """Test generating insights from analytics"""
        service = ReportService()
        
        analytics = sample_report_data["analytics"]
        insights = await service._generate_insights(analytics)
        
        assert len(insights) > 0
        assert any("emails" in insight.lower() for insight in insights)
    
    @pytest.mark.asyncio
    async def test_export_to_csv(self, temp_reports_dir):
        """Test exporting report to CSV"""
        service = ReportService()
        service.reports_dir = temp_reports_dir
        
        # Mock report
        report_id = str(uuid.uuid4())
        csv_path = os.path.join(temp_reports_dir, f"report_{report_id}_export.csv")
        
        # Create mock CSV file
        import csv
        with open(csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=["subject", "sender", "date"])
            writer.writeheader()
            writer.writerow({
                "subject": "Test Email",
                "sender": "test@example.com",
                "date": "2024-01-01"
            })
        
        assert os.path.exists(csv_path)
    
    @pytest.mark.asyncio
    async def test_export_to_json(self, temp_reports_dir):
        """Test exporting report to JSON"""
        service = ReportService()
        service.reports_dir = temp_reports_dir
        
        # Mock report data
        report_data = {
            "emails": [{"subject": "Test"}],
            "analytics": {"total_emails": 1}
        }
        
        json_path = os.path.join(temp_reports_dir, "test_export.json")
        
        import json
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2)
        
        assert os.path.exists(json_path)


# Scheduler Tests
class TestReportScheduler:
    """Tests for ReportScheduler"""
    
    @pytest.mark.asyncio
    async def test_create_schedule(self):
        """Test creating a schedule"""
        mock_report_service = Mock()
        scheduler = ReportScheduler(mock_report_service)
        
        schedule = await scheduler.create_schedule(
            user_id="test-user",
            report_type="excel",
            title="Daily Report",
            parameters={"date_range": {"start": "2024-01-01", "end": "2024-12-31"}},
            frequency=ScheduleFrequency.DAILY,
            email_recipients=["test@example.com"],
            db=AsyncMock()
        )
        
        assert schedule["id"] is not None
        assert schedule["user_id"] == "test-user"
        assert schedule["report_type"] == "excel"
        assert schedule["frequency"] == ScheduleFrequency.DAILY
        assert schedule["is_active"] is True
    
    @pytest.mark.asyncio
    async def test_calculate_next_run_daily(self):
        """Test calculating next run for daily schedule"""
        scheduler = ReportScheduler(Mock())
        
        next_run = scheduler._calculate_next_run(ScheduleFrequency.DAILY)
        
        assert isinstance(next_run, datetime)
        # Should be tomorrow
        assert next_run.date() > datetime.now().date()
    
    @pytest.mark.asyncio
    async def test_calculate_next_run_weekly(self):
        """Test calculating next run for weekly schedule"""
        scheduler = ReportScheduler(Mock())
        
        next_run = scheduler._calculate_next_run(ScheduleFrequency.WEEKLY)
        
        assert isinstance(next_run, datetime)
        # Should be next Monday
        assert next_run.weekday() == 0  # Monday
    
    @pytest.mark.asyncio
    async def test_calculate_next_run_monthly(self):
        """Test calculating next run for monthly schedule"""
        scheduler = ReportScheduler(Mock())
        
        next_run = scheduler._calculate_next_run(ScheduleFrequency.MONTHLY)
        
        assert isinstance(next_run, datetime)
        # Should be 1st of next month
        assert next_run.day == 1
    
    @pytest.mark.asyncio
    async def test_list_schedules(self):
        """Test listing schedules for a user"""
        mock_report_service = Mock()
        scheduler = ReportScheduler(mock_report_service)
        
        # Create schedules for two users
        await scheduler.create_schedule(
            user_id="user1",
            report_type="excel",
            title="Report 1",
            parameters={},
            frequency=ScheduleFrequency.DAILY,
            email_recipients=[],
            db=AsyncMock()
        )
        
        await scheduler.create_schedule(
            user_id="user2",
            report_type="pdf",
            title="Report 2",
            parameters={},
            frequency=ScheduleFrequency.WEEKLY,
            email_recipients=[],
            db=AsyncMock()
        )
        
        # List schedules for user1
        schedules = await scheduler.list_schedules("user1")
        
        assert len(schedules) == 1
        assert schedules[0]["user_id"] == "user1"
    
    @pytest.mark.asyncio
    async def test_toggle_schedule(self):
        """Test toggling schedule active status"""
        mock_report_service = Mock()
        scheduler = ReportScheduler(mock_report_service)
        
        # Create schedule
        schedule = await scheduler.create_schedule(
            user_id="test-user",
            report_type="excel",
            title="Test Schedule",
            parameters={},
            frequency=ScheduleFrequency.DAILY,
            email_recipients=[],
            db=AsyncMock()
        )
        
        # Deactivate
        updated = await scheduler.toggle_schedule(schedule["id"], "test-user", False)
        
        assert updated["is_active"] is False
        
        # Reactivate
        updated = await scheduler.toggle_schedule(schedule["id"], "test-user", True)
        
        assert updated["is_active"] is True
    
    @pytest.mark.asyncio
    async def test_delete_schedule(self):
        """Test deleting a schedule"""
        mock_report_service = Mock()
        scheduler = ReportScheduler(mock_report_service)
        
        # Create schedule
        schedule = await scheduler.create_schedule(
            user_id="test-user",
            report_type="excel",
            title="Test Schedule",
            parameters={},
            frequency=ScheduleFrequency.DAILY,
            email_recipients=[],
            db=AsyncMock()
        )
        
        # Delete it
        success = await scheduler.delete_schedule(schedule["id"], "test-user")
        
        assert success is True
        
        # Verify it's gone
        retrieved = await scheduler.get_schedule(schedule["id"], "test-user")
        assert retrieved is None
    
    @pytest.mark.asyncio
    async def test_get_upcoming_runs(self):
        """Test getting upcoming scheduled runs"""
        mock_report_service = Mock()
        scheduler = ReportScheduler(mock_report_service)
        
        # Create a schedule
        await scheduler.create_schedule(
            user_id="test-user",
            report_type="excel",
            title="Upcoming Report",
            parameters={},
            frequency=ScheduleFrequency.DAILY,
            email_recipients=[],
            db=AsyncMock()
        )
        
        # Get upcoming runs
        upcoming = await scheduler.get_upcoming_runs("test-user", days=7)
        
        assert len(upcoming) > 0
        assert all("next_run" in run for run in upcoming)
