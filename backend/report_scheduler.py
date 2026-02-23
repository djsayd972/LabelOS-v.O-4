# LabelOS - Report Scheduler
# Automated report generation and distribution system
# Supports templates, scheduling, and multiple output formats
#
# ARCHITECTURE:
# - Template-based report definitions
# - CRON-style scheduling (optional APScheduler)
# - Multiple output formats (JSON, CSV, HTML)
# - Distribution via storage/download

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Response
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
from enum import Enum
import uuid
import asyncio
import logging
import json
import csv
import io
import os

logger = logging.getLogger(__name__)


# ============== ENUMS ==============

class ReportType(str, Enum):
    FINANCE_SUMMARY = "finance_summary"
    ROYALTY_STATEMENT = "royalty_statement"
    RELEASE_CALENDAR = "release_calendar"
    TASK_REPORT = "task_report"
    KPI_DASHBOARD = "kpi_dashboard"
    AUDIT_TRAIL = "audit_trail"
    ARTIST_PORTFOLIO = "artist_portfolio"
    CONTRACT_STATUS = "contract_status"
    TEAM_ACTIVITY = "team_activity"
    CUSTOM = "custom"


class OutputFormat(str, Enum):
    JSON = "json"
    CSV = "csv"
    HTML = "html"


class JobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ScheduleType(str, Enum):
    MANUAL = "manual"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    CRON = "cron"


# ============== MODELS ==============

class ScheduleConfig(BaseModel):
    enabled: bool = False
    type: ScheduleType = ScheduleType.MANUAL
    expression: Optional[str] = None  # CRON expression for type=cron
    timezone: str = "Europe/Paris"
    hour: int = 9  # Default hour for daily/weekly/monthly
    day_of_week: int = 1  # Monday for weekly
    day_of_month: int = 1  # 1st for monthly


class DistributionConfig(BaseModel):
    email_enabled: bool = False
    email_recipients: List[str] = []
    webhook_enabled: bool = False
    webhook_url: Optional[str] = None


class ReportTemplateCreate(BaseModel):
    code: str
    name: str
    description: Optional[str] = None
    type: ReportType
    config: Optional[Dict[str, Any]] = None
    output_format: OutputFormat = OutputFormat.JSON
    schedule: Optional[ScheduleConfig] = None
    distribution: Optional[DistributionConfig] = None


class GenerateReportRequest(BaseModel):
    template_id: Optional[str] = None
    template_code: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    output_format: Optional[OutputFormat] = None


class ReportJob(BaseModel):
    id: str
    workspace_id: str
    template_code: str
    status: str
    trigger: str
    output_format: str
    created_at: str
    completed_at: Optional[str] = None
    duration_ms: Optional[int] = None
    file_size: Optional[int] = None
    error: Optional[str] = None


class GeneratedReport(BaseModel):
    id: str
    job_id: str
    template_code: str
    name: str
    format: str
    file_size: int
    generated_at: str
    download_count: int


# ============== DEFAULT TEMPLATES ==============

DEFAULT_TEMPLATES = [
    {
        "code": "finance_summary_monthly",
        "name": "Rapport Finance Mensuel",
        "description": "Résumé financier complet du mois",
        "type": "finance_summary",
        "config": {
            "include_sections": ["budgets", "expenses", "revenues", "trends"],
            "period": "mtd"
        },
        "output_format": "html"
    },
    {
        "code": "kpi_dashboard_weekly",
        "name": "Dashboard KPI Hebdomadaire",
        "description": "Tableau de bord des indicateurs clés",
        "type": "kpi_dashboard",
        "config": {
            "categories": ["finance", "ops", "releases", "artists"]
        },
        "output_format": "json"
    },
    {
        "code": "release_calendar_upcoming",
        "name": "Calendrier Releases",
        "description": "Releases planifiées sur 90 jours",
        "type": "release_calendar",
        "config": {
            "days_ahead": 90,
            "include_past": 30
        },
        "output_format": "html"
    },
    {
        "code": "task_report_overdue",
        "name": "Rapport Tâches en Retard",
        "description": "Liste des tâches en retard avec assignations",
        "type": "task_report",
        "config": {
            "filter": "overdue",
            "include_details": True
        },
        "output_format": "html"
    },
    {
        "code": "artist_portfolio_all",
        "name": "Portfolio Artistes",
        "description": "Vue complète du catalogue artistes",
        "type": "artist_portfolio",
        "config": {
            "include_releases": True,
            "include_stats": True
        },
        "output_format": "html"
    },
    {
        "code": "contract_status_expiring",
        "name": "Contrats Expirants",
        "description": "Contrats arrivant à échéance sous 90 jours",
        "type": "contract_status",
        "config": {
            "days_until_expiry": 90
        },
        "output_format": "html"
    },
    {
        "code": "audit_trail_monthly",
        "name": "Journal d'Audit Mensuel",
        "description": "Historique des actions du mois",
        "type": "audit_trail",
        "config": {
            "period": "mtd",
            "categories": ["security", "data", "finance"]
        },
        "output_format": "json"
    },
    {
        "code": "team_activity_weekly",
        "name": "Activité Équipe",
        "description": "Résumé de l'activité de l'équipe",
        "type": "team_activity",
        "config": {
            "period": "last_7d",
            "include_tasks": True,
            "include_logins": True
        },
        "output_format": "html"
    }
]


# ============== REPORT GENERATORS ==============

class ReportGenerators:
    """Collection of report generation functions"""
    
    def __init__(self, db):
        self.db = db
    
    async def finance_summary(self, workspace_id: str, params: Dict) -> Dict:
        """Generate finance summary report data"""
        period = params.get("period", "mtd")
        
        # Get budgets
        budgets = await self.db.finance_budgets.find(
            {"workspace_id": workspace_id},
            {"_id": 0}
        ).to_list(100)
        
        # Get expenses
        expenses = await self.db.finance_expenses.find(
            {"workspace_id": workspace_id},
            {"_id": 0}
        ).to_list(1000)
        
        # Aggregate by category
        by_category = {}
        for exp in expenses:
            cat = exp.get("category", "other")
            if cat not in by_category:
                by_category[cat] = {"count": 0, "total": 0, "items": []}
            by_category[cat]["count"] += 1
            by_category[cat]["total"] += exp.get("amount", 0)
            by_category[cat]["items"].append({
                "description": exp.get("description", ""),
                "amount": exp.get("amount", 0),
                "date": exp.get("date", ""),
                "status": exp.get("status", "")
            })
        
        total_budget = sum(b.get("total_amount", 0) or 0 for b in budgets)
        total_expenses = sum(exp.get("amount", 0) or 0 for exp in expenses)
        
        return {
            "title": f"Rapport Finance - {datetime.now(timezone.utc).strftime('%B %Y')}",
            "period": period,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "summary": {
                "total_budget": total_budget,
                "total_expenses": total_expenses,
                "remaining": total_budget - total_expenses,
                "utilization_pct": round((total_expenses / total_budget * 100), 1) if total_budget else 0
            },
            "budgets": budgets,
            "expenses_by_category": by_category,
            "expense_count": len(expenses)
        }
    
    async def kpi_dashboard(self, workspace_id: str, params: Dict) -> Dict:
        """Generate KPI dashboard report data"""
        from kpi_engine import KPIEngine
        
        engine = KPIEngine(self.db)
        dashboard = await engine.get_dashboard(workspace_id)
        
        # Convert Pydantic models to dicts for JSON serialization
        by_category_dict = {}
        for cat, kpis in dashboard.by_category.items():
            by_category_dict[cat] = [
                kpi if isinstance(kpi, dict) else kpi
                for kpi in kpis
            ]
        
        return {
            "title": "Dashboard KPI",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "summary": dashboard.summary,
            "by_category": by_category_dict,
            "alerts": dashboard.alerts
        }
    
    async def release_calendar(self, workspace_id: str, params: Dict) -> Dict:
        """Generate release calendar report data"""
        days_ahead = params.get("days_ahead", 90)
        include_past = params.get("include_past", 30)
        
        now = datetime.now(timezone.utc)
        start_date = (now - timedelta(days=include_past)).isoformat()
        end_date = (now + timedelta(days=days_ahead)).isoformat()
        
        releases = await self.db.releases.find(
            {
                "tenant_id": workspace_id,
                "status": {"$nin": ["cancelled"]},
                "$or": [
                    {"release_date": {"$gte": start_date, "$lte": end_date}},
                    {"release_date": {"$exists": False}}
                ]
            },
            {"_id": 0}
        ).sort("release_date", 1).to_list(200)
        
        # Group by month
        by_month = {}
        upcoming = []
        past = []
        no_date = []
        
        for release in releases:
            release_date = release.get("release_date")
            if not release_date:
                no_date.append(release)
                continue
            
            try:
                rd = datetime.fromisoformat(release_date.replace("Z", "+00:00"))
                month_key = rd.strftime("%Y-%m")
                
                if month_key not in by_month:
                    by_month[month_key] = []
                by_month[month_key].append(release)
                
                if rd > now:
                    upcoming.append(release)
                else:
                    past.append(release)
            except (ValueError, TypeError):
                no_date.append(release)
        
        return {
            "title": "Calendrier Releases",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "period": {
                "start": start_date[:10],
                "end": end_date[:10]
            },
            "summary": {
                "total": len(releases),
                "upcoming": len(upcoming),
                "past": len(past),
                "no_date": len(no_date)
            },
            "by_month": by_month,
            "upcoming_releases": upcoming[:20],
            "recent_releases": past[:10]
        }
    
    async def task_report(self, workspace_id: str, params: Dict) -> Dict:
        """Generate task report data"""
        filter_type = params.get("filter", "all")
        include_details = params.get("include_details", True)
        
        now = datetime.now(timezone.utc).isoformat()
        
        # Build query based on filter
        query = {"workspace_id": workspace_id}
        if filter_type == "overdue":
            query["deadline"] = {"$lt": now}
            query["status"] = {"$nin": ["done", "COMPLETED", "cancelled"]}
        elif filter_type == "open":
            query["status"] = {"$nin": ["done", "COMPLETED", "cancelled"]}
        elif filter_type == "completed":
            query["status"] = {"$in": ["done", "COMPLETED"]}
        
        tasks = await self.db.pms_tasks.find(
            query,
            {"_id": 0}
        ).sort("deadline", 1).to_list(500)
        
        # Group by assignee
        by_assignee = {}
        by_status = {}
        by_priority = {}
        
        for task in tasks:
            assignee = task.get("assigned_to") or "non_assigné"
            status = task.get("status") or "unknown"
            priority = task.get("priority") or "normal"
            
            if assignee not in by_assignee:
                by_assignee[assignee] = []
            by_assignee[assignee].append(task)
            
            if status not in by_status:
                by_status[status] = 0
            by_status[status] += 1
            
            if priority not in by_priority:
                by_priority[priority] = 0
            by_priority[priority] += 1
        
        return {
            "title": f"Rapport Tâches - {filter_type.capitalize()}",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "filter": filter_type,
            "summary": {
                "total": len(tasks),
                "by_status": by_status,
                "by_priority": by_priority,
                "assignees_count": len(by_assignee)
            },
            "by_assignee": {str(k): len(v) for k, v in by_assignee.items()},
            "tasks": tasks if include_details else []
        }
    
    async def artist_portfolio(self, workspace_id: str, params: Dict) -> Dict:
        """Generate artist portfolio report data"""
        include_releases = params.get("include_releases", True)
        include_stats = params.get("include_stats", True)
        
        artists = await self.db.artists.find(
            {"tenant_id": workspace_id},
            {"_id": 0}
        ).to_list(500)
        
        artist_data = []
        for artist in artists:
            data = {
                "id": artist.get("id"),
                "stage_name": artist.get("stage_name"),
                "legal_name": artist.get("legal_name"),
                "status": artist.get("status"),
                "country": artist.get("country"),
                "main_genre": artist.get("main_genre"),
                "email": artist.get("email")
            }
            
            if include_releases:
                releases = await self.db.releases.find(
                    {"tenant_id": workspace_id, "artist_id": artist.get("id")},
                    {"_id": 0, "title": 1, "status": 1, "release_date": 1}
                ).to_list(50)
                data["releases"] = releases
                data["release_count"] = len(releases)
            
            if include_stats:
                release_count = await self.db.releases.count_documents({
                    "tenant_id": workspace_id,
                    "artist_id": artist.get("id")
                })
                data["total_releases"] = release_count
            
            artist_data.append(data)
        
        # Group by status
        by_status = {}
        for a in artists:
            status = a.get("status", "unknown")
            if status not in by_status:
                by_status[status] = 0
            by_status[status] += 1
        
        return {
            "title": "Portfolio Artistes",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "summary": {
                "total_artists": len(artists),
                "by_status": by_status
            },
            "artists": artist_data
        }
    
    async def contract_status(self, workspace_id: str, params: Dict) -> Dict:
        """Generate contract status report data"""
        days_until_expiry = params.get("days_until_expiry", 90)
        
        now = datetime.now(timezone.utc)
        expiry_cutoff = (now + timedelta(days=days_until_expiry)).isoformat()
        
        # Get expiring contracts
        expiring = await self.db.contracts.find(
            {
                "workspace_id": workspace_id,
                "status": "active",
                "end_date": {"$lte": expiry_cutoff, "$gte": now.isoformat()}
            },
            {"_id": 0}
        ).sort("end_date", 1).to_list(100)
        
        # Get pending signature
        pending_signature = await self.db.contracts.find(
            {
                "workspace_id": workspace_id,
                "status": "pending_signature"
            },
            {"_id": 0}
        ).to_list(50)
        
        # Get all active
        active = await self.db.contracts.count_documents({
            "workspace_id": workspace_id,
            "status": "active"
        })
        
        return {
            "title": f"Statut Contrats - Expirations {days_until_expiry}j",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "summary": {
                "active_contracts": active,
                "expiring_soon": len(expiring),
                "pending_signature": len(pending_signature)
            },
            "expiring_contracts": expiring,
            "pending_signatures": pending_signature
        }
    
    async def audit_trail(self, workspace_id: str, params: Dict) -> Dict:
        """Generate audit trail report data"""
        period = params.get("period", "mtd")
        categories = params.get("categories", [])
        
        # Calculate date range
        now = datetime.now(timezone.utc)
        if period == "mtd":
            start_date = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        elif period == "last_7d":
            start_date = now - timedelta(days=7)
        elif period == "last_30d":
            start_date = now - timedelta(days=30)
        else:
            start_date = now - timedelta(days=30)
        
        query = {
            "workspace_id": workspace_id,
            "timestamp": {"$gte": start_date.isoformat()}
        }
        
        if categories:
            query["category"] = {"$in": categories}
        
        logs = await self.db.audit_logs.find(
            query,
            {"_id": 0}
        ).sort("timestamp", -1).limit(1000).to_list(1000)
        
        # Group by action
        by_action = {}
        by_user = {}
        
        for log in logs:
            action = log.get("action", "unknown")
            user_id = log.get("user_id", "system")
            
            if action not in by_action:
                by_action[action] = 0
            by_action[action] += 1
            
            if user_id not in by_user:
                by_user[user_id] = 0
            by_user[user_id] += 1
        
        return {
            "title": f"Journal d'Audit - {period.upper()}",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "period": {
                "start": start_date.isoformat(),
                "end": now.isoformat()
            },
            "summary": {
                "total_events": len(logs),
                "by_action": by_action,
                "unique_users": len(by_user)
            },
            "by_user": by_user,
            "recent_logs": logs[:100]
        }
    
    async def team_activity(self, workspace_id: str, params: Dict) -> Dict:
        """Generate team activity report data"""
        period = params.get("period", "last_7d")
        include_tasks = params.get("include_tasks", True)
        
        # Calculate date range
        now = datetime.now(timezone.utc)
        if period == "last_7d":
            start_date = now - timedelta(days=7)
        elif period == "last_30d":
            start_date = now - timedelta(days=30)
        else:
            start_date = now - timedelta(days=7)
        
        # Get active members
        members = await self.db.workspace_memberships.find(
            {"workspace_id": workspace_id, "status": "ACTIVE"},
            {"_id": 0}
        ).to_list(100)
        
        member_activity = []
        for member in members:
            user_id = member.get("user_id")
            
            activity = {
                "user_id": user_id,
                "role": member.get("role"),
                "joined_at": member.get("joined_at")
            }
            
            if include_tasks:
                # Tasks completed
                completed = await self.db.pms_tasks.count_documents({
                    "workspace_id": workspace_id,
                    "assigned_to": user_id,
                    "status": {"$in": ["done", "COMPLETED"]},
                    "completed_at": {"$gte": start_date.isoformat()}
                })
                
                # Tasks assigned
                assigned = await self.db.pms_tasks.count_documents({
                    "workspace_id": workspace_id,
                    "assigned_to": user_id,
                    "status": {"$nin": ["done", "COMPLETED", "cancelled"]}
                })
                
                activity["tasks_completed"] = completed
                activity["tasks_assigned"] = assigned
            
            member_activity.append(activity)
        
        return {
            "title": f"Activité Équipe - {period}",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "period": {
                "start": start_date.isoformat(),
                "end": now.isoformat()
            },
            "summary": {
                "active_members": len(members),
                "total_tasks_completed": sum(m.get("tasks_completed", 0) for m in member_activity),
                "total_tasks_pending": sum(m.get("tasks_assigned", 0) for m in member_activity)
            },
            "members": member_activity
        }


# ============== REPORT SCHEDULER ==============

class ReportScheduler:
    """
    Report scheduling and generation system.
    """
    
    GENERATOR_MAP = {
        ReportType.FINANCE_SUMMARY: "finance_summary",
        ReportType.ROYALTY_STATEMENT: "finance_summary",
        ReportType.RELEASE_CALENDAR: "release_calendar",
        ReportType.TASK_REPORT: "task_report",
        ReportType.KPI_DASHBOARD: "kpi_dashboard",
        ReportType.AUDIT_TRAIL: "audit_trail",
        ReportType.ARTIST_PORTFOLIO: "artist_portfolio",
        ReportType.CONTRACT_STATUS: "contract_status",
        ReportType.TEAM_ACTIVITY: "team_activity",
    }
    
    def __init__(self, db):
        self.db = db
        self.generators = ReportGenerators(db)
    
    async def initialize_workspace_templates(self, workspace_id: str):
        """Initialize default report templates for workspace"""
        for template in DEFAULT_TEMPLATES:
            existing = await self.db.report_templates.find_one({
                "workspace_id": workspace_id,
                "code": template["code"]
            })
            
            if not existing:
                await self.db.report_templates.insert_one({
                    "id": str(uuid.uuid4()),
                    "workspace_id": workspace_id,
                    **template,
                    "schedule": {"enabled": False, "type": "manual"},
                    "distribution": {"email_enabled": False, "webhook_enabled": False},
                    "created_at": datetime.now(timezone.utc).isoformat()
                })
        
        logger.info(f"Initialized {len(DEFAULT_TEMPLATES)} report templates for workspace {workspace_id}")
    
    async def list_templates(self, workspace_id: str) -> List[Dict]:
        """List all report templates for workspace"""
        templates = await self.db.report_templates.find(
            {"workspace_id": workspace_id},
            {"_id": 0}
        ).to_list(100)
        return templates
    
    async def get_template(self, workspace_id: str, template_code: str) -> Optional[Dict]:
        """Get a specific template"""
        return await self.db.report_templates.find_one(
            {"workspace_id": workspace_id, "code": template_code},
            {"_id": 0}
        )
    
    async def create_template(
        self,
        workspace_id: str,
        template: ReportTemplateCreate,
        created_by: str
    ) -> str:
        """Create a custom report template"""
        template_id = str(uuid.uuid4())
        
        doc = {
            "id": template_id,
            "workspace_id": workspace_id,
            "code": template.code,
            "name": template.name,
            "description": template.description,
            "type": template.type.value,
            "config": template.config or {},
            "output_format": template.output_format.value,
            "schedule": template.schedule.model_dump() if template.schedule else {"enabled": False, "type": "manual"},
            "distribution": template.distribution.model_dump() if template.distribution else {"email_enabled": False},
            "created_by": created_by,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await self.db.report_templates.insert_one(doc)
        return template_id
    
    async def generate_report(
        self,
        workspace_id: str,
        template_code: str,
        parameters: Dict = None,
        output_format: OutputFormat = None,
        triggered_by: str = "manual",
        user_id: str = None
    ) -> Dict:
        """Generate a report from template"""
        # Get template
        template = await self.get_template(workspace_id, template_code)
        if not template:
            raise ValueError(f"Template '{template_code}' not found")
        
        # Create job
        job_id = str(uuid.uuid4())
        start_time = datetime.now(timezone.utc)
        
        job = {
            "id": job_id,
            "workspace_id": workspace_id,
            "template_id": template.get("id"),
            "template_code": template_code,
            "status": JobStatus.PROCESSING.value,
            "trigger": triggered_by,
            "parameters": parameters or template.get("config", {}),
            "output_format": (output_format or OutputFormat(template.get("output_format", "json"))).value,
            "created_at": start_time.isoformat(),
            "created_by": user_id
        }
        await self.db.report_jobs.insert_one(job)
        
        try:
            # Generate report data
            report_type = ReportType(template.get("type"))
            generator_name = self.GENERATOR_MAP.get(report_type)
            
            if not generator_name:
                raise ValueError(f"No generator for report type '{report_type}'")
            
            generator = getattr(self.generators, generator_name, None)
            if not generator:
                raise ValueError(f"Generator '{generator_name}' not implemented")
            
            # Execute generator
            params = {**template.get("config", {}), **(parameters or {})}
            report_data = await generator(workspace_id, params)
            
            # Format output
            final_format = output_format or OutputFormat(template.get("output_format", "json"))
            formatted_output = self._format_output(report_data, final_format)
            
            # Calculate size
            file_size = len(formatted_output.encode('utf-8'))
            
            # Store generated report
            report_id = str(uuid.uuid4())
            report_name = f"{template.get('name')} - {start_time.strftime('%d/%m/%Y %H:%M')}"
            
            generated = {
                "id": report_id,
                "workspace_id": workspace_id,
                "job_id": job_id,
                "template_code": template_code,
                "name": report_name,
                "format": final_format.value,
                "content": formatted_output,
                "data": report_data,
                "file_size": file_size,
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "expires_at": (datetime.now(timezone.utc) + timedelta(days=90)).isoformat(),
                "download_count": 0
            }
            await self.db.generated_reports.insert_one(generated)
            
            # Update job
            duration_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
            await self.db.report_jobs.update_one(
                {"id": job_id},
                {"$set": {
                    "status": JobStatus.COMPLETED.value,
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "duration_ms": duration_ms,
                    "result": {
                        "report_id": report_id,
                        "file_size": file_size
                    }
                }}
            )
            
            return {
                "job_id": job_id,
                "report_id": report_id,
                "status": "completed",
                "format": final_format.value,
                "file_size": file_size,
                "duration_ms": duration_ms
            }
            
        except Exception as e:
            logger.error(f"Report generation failed: {e}")
            await self.db.report_jobs.update_one(
                {"id": job_id},
                {"$set": {
                    "status": JobStatus.FAILED.value,
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "error": str(e)
                }}
            )
            raise
    
    def _format_output(self, data: Dict, format: OutputFormat) -> str:
        """Format report data to specified output format"""
        if format == OutputFormat.JSON:
            return json.dumps(data, indent=2, ensure_ascii=False, default=str)
        
        elif format == OutputFormat.CSV:
            # Flatten data for CSV
            output = io.StringIO()
            
            # Try to extract a list from data for CSV
            items = []
            for key, value in data.items():
                if isinstance(value, list) and len(value) > 0:
                    items = value
                    break
            
            if items and isinstance(items[0], dict):
                writer = csv.DictWriter(output, fieldnames=items[0].keys())
                writer.writeheader()
                writer.writerows(items)
            else:
                # Fallback: write key-value pairs
                writer = csv.writer(output)
                writer.writerow(["Key", "Value"])
                for k, v in data.items():
                    if not isinstance(v, (list, dict)):
                        writer.writerow([k, v])
            
            return output.getvalue()
        
        elif format == OutputFormat.HTML:
            return self._generate_html(data)
        
        return json.dumps(data, indent=2, ensure_ascii=False, default=str)
    
    def _generate_html(self, data: Dict) -> str:
        """Generate HTML report from data"""
        title = data.get("title", "Rapport")
        generated_at = data.get("generated_at", "")
        summary = data.get("summary", {})
        
        html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{ 
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #f5f5f5;
            color: #333;
            line-height: 1.6;
            padding: 20px;
        }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 12px;
            margin-bottom: 20px;
        }}
        .header h1 {{ font-size: 28px; margin-bottom: 10px; }}
        .header .meta {{ opacity: 0.9; font-size: 14px; }}
        .card {{
            background: white;
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        }}
        .card h2 {{ 
            font-size: 18px; 
            color: #667eea;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 2px solid #f0f0f0;
        }}
        .summary-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
        }}
        .summary-item {{
            background: #f8f9fa;
            padding: 15px;
            border-radius: 8px;
            text-align: center;
        }}
        .summary-item .value {{
            font-size: 28px;
            font-weight: bold;
            color: #667eea;
        }}
        .summary-item .label {{
            font-size: 13px;
            color: #666;
            margin-top: 5px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
        }}
        th, td {{
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #eee;
        }}
        th {{
            background: #f8f9fa;
            font-weight: 600;
            color: #555;
        }}
        tr:hover {{ background: #f8f9fa; }}
        .badge {{
            display: inline-block;
            padding: 4px 10px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: 500;
        }}
        .badge-success {{ background: #d4edda; color: #155724; }}
        .badge-warning {{ background: #fff3cd; color: #856404; }}
        .badge-danger {{ background: #f8d7da; color: #721c24; }}
        .footer {{
            text-align: center;
            padding: 20px;
            color: #999;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{title}</h1>
            <div class="meta">Généré le {generated_at[:16].replace('T', ' à ') if generated_at else 'N/A'}</div>
        </div>
"""
        
        # Summary section
        if summary:
            html += '<div class="card"><h2>Résumé</h2><div class="summary-grid">'
            for key, value in summary.items():
                if not isinstance(value, (dict, list)):
                    label = key.replace("_", " ").title()
                    formatted_value = f"{value:,}" if isinstance(value, (int, float)) else str(value)
                    html += f'<div class="summary-item"><div class="value">{formatted_value}</div><div class="label">{label}</div></div>'
            html += '</div></div>'
        
        # Data tables
        for key, value in data.items():
            if key in ["title", "generated_at", "summary", "period"]:
                continue
            
            if isinstance(value, list) and len(value) > 0 and isinstance(value[0], dict):
                label = key.replace("_", " ").title()
                html += f'<div class="card"><h2>{label}</h2><table><thead><tr>'
                
                # Headers
                headers = list(value[0].keys())[:8]  # Limit columns
                for h in headers:
                    html += f'<th>{h.replace("_", " ").title()}</th>'
                html += '</tr></thead><tbody>'
                
                # Rows (limit to 50)
                for item in value[:50]:
                    html += '<tr>'
                    for h in headers:
                        cell_value = item.get(h, "")
                        if isinstance(cell_value, (list, dict)):
                            cell_value = "..."
                        html += f'<td>{cell_value}</td>'
                    html += '</tr>'
                
                html += '</tbody></table></div>'
        
        html += """
        <div class="footer">
            Rapport généré par LabelOS Report Scheduler
        </div>
    </div>
</body>
</html>"""
        
        return html
    
    async def get_report(self, workspace_id: str, report_id: str) -> Optional[Dict]:
        """Get a generated report"""
        return await self.db.generated_reports.find_one(
            {"workspace_id": workspace_id, "id": report_id},
            {"_id": 0}
        )
    
    async def list_reports(
        self,
        workspace_id: str,
        template_code: str = None,
        limit: int = 20
    ) -> List[Dict]:
        """List generated reports"""
        query = {"workspace_id": workspace_id}
        if template_code:
            query["template_code"] = template_code
        
        reports = await self.db.generated_reports.find(
            query,
            {"_id": 0, "content": 0, "data": 0}  # Exclude large fields
        ).sort("generated_at", -1).limit(limit).to_list(limit)
        
        return reports
    
    async def list_jobs(
        self,
        workspace_id: str,
        status: str = None,
        limit: int = 20
    ) -> List[Dict]:
        """List report jobs"""
        query = {"workspace_id": workspace_id}
        if status:
            query["status"] = status
        
        jobs = await self.db.report_jobs.find(
            query,
            {"_id": 0}
        ).sort("created_at", -1).limit(limit).to_list(limit)
        
        return jobs
    
    async def get_report_content(self, workspace_id: str, report_id: str) -> Optional[str]:
        """Get report content for download"""
        report = await self.db.generated_reports.find_one(
            {"workspace_id": workspace_id, "id": report_id}
        )
        
        if not report:
            return None
        
        # Increment download count
        await self.db.generated_reports.update_one(
            {"id": report_id},
            {
                "$inc": {"download_count": 1},
                "$set": {"last_downloaded": datetime.now(timezone.utc).isoformat()}
            }
        )
        
        return report.get("content")


# ============== ROUTES ==============

def create_report_routes(db):
    """Create Report Scheduler API routes"""
    router = APIRouter(prefix="/api/reports", tags=["report-scheduler"])
    
    from auth_enhanced import get_current_user
    
    scheduler = ReportScheduler(db)
    
    @router.get("/templates")
    async def list_templates(user: dict = Depends(get_current_user)):
        """List all report templates"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        templates = await scheduler.list_templates(workspace_id)
        return {"templates": templates, "count": len(templates)}
    
    @router.get("/templates/{template_code}")
    async def get_template(
        template_code: str,
        user: dict = Depends(get_current_user)
    ):
        """Get a specific template"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        template = await scheduler.get_template(workspace_id, template_code)
        if not template:
            raise HTTPException(status_code=404, detail="Template not found")
        
        return template
    
    @router.post("/templates")
    async def create_template(
        template: ReportTemplateCreate,
        user: dict = Depends(get_current_user)
    ):
        """Create a custom report template"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        # Check permission
        role = user.get("system_role") or user.get("role")
        if role not in ["SYSTEM_ADMIN", "LABEL_ADMIN", "OPS_MANAGER"]:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        
        # Check for duplicate code
        existing = await scheduler.get_template(workspace_id, template.code)
        if existing:
            raise HTTPException(status_code=400, detail="Template code already exists")
        
        template_id = await scheduler.create_template(workspace_id, template, user["id"])
        return {"id": template_id, "code": template.code, "status": "created"}
    
    @router.post("/generate")
    async def generate_report(
        request: GenerateReportRequest,
        background_tasks: BackgroundTasks,
        user: dict = Depends(get_current_user)
    ):
        """Generate a report from template"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        template_code = request.template_code
        if not template_code and request.template_id:
            # Look up by ID
            template = await db.report_templates.find_one({"id": request.template_id}, {"code": 1})
            if template:
                template_code = template.get("code")
        
        if not template_code:
            raise HTTPException(status_code=400, detail="Template code or ID required")
        
        try:
            result = await scheduler.generate_report(
                workspace_id=workspace_id,
                template_code=template_code,
                parameters=request.parameters,
                output_format=request.output_format,
                triggered_by="api",
                user_id=user["id"]
            )
            return result
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except Exception as e:
            logger.error(f"Report generation error: {e}")
            raise HTTPException(status_code=500, detail="Report generation failed")
    
    @router.get("/jobs")
    async def list_jobs(
        status: Optional[str] = None,
        limit: int = 20,
        user: dict = Depends(get_current_user)
    ):
        """List report generation jobs"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        jobs = await scheduler.list_jobs(workspace_id, status, limit)
        return {"jobs": jobs, "count": len(jobs)}
    
    @router.get("/generated")
    async def list_generated_reports(
        template_code: Optional[str] = None,
        limit: int = 20,
        user: dict = Depends(get_current_user)
    ):
        """List generated reports"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        reports = await scheduler.list_reports(workspace_id, template_code, limit)
        return {"reports": reports, "count": len(reports)}
    
    @router.get("/generated/{report_id}")
    async def get_generated_report(
        report_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Get a generated report"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        report = await scheduler.get_report(workspace_id, report_id)
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")
        
        # Remove content for metadata view
        report.pop("content", None)
        return report
    
    @router.get("/download/{report_id}")
    async def download_report(
        report_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Download a generated report"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        report = await scheduler.get_report(workspace_id, report_id)
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")
        
        content = await scheduler.get_report_content(workspace_id, report_id)
        if not content:
            raise HTTPException(status_code=404, detail="Report content not found")
        
        format_type = report.get("format", "json")
        filename = f"report_{report_id[:8]}.{format_type}"
        
        # Set content type
        content_types = {
            "json": "application/json",
            "csv": "text/csv",
            "html": "text/html"
        }
        content_type = content_types.get(format_type, "application/octet-stream")
        
        return Response(
            content=content,
            media_type=content_type,
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )
    
    @router.post("/initialize")
    async def initialize_templates(user: dict = Depends(get_current_user)):
        """Initialize default report templates for workspace"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        role = (user.get("system_role") or user.get("role") or "").upper().replace("-", "_")
        if role not in ["SYSTEM_ADMIN", "LABEL_ADMIN"]:
            raise HTTPException(status_code=403, detail="Admin access required")
        
        await scheduler.initialize_workspace_templates(workspace_id)
        return {"status": "initialized", "template_count": len(DEFAULT_TEMPLATES)}
    
    return router, scheduler
