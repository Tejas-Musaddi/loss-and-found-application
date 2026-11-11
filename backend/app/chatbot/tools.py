"""
FindMate AI Assistant — Authorized Tool Definitions & Dispatchers.
Implements the 8 authorized backend tools specified in Section 6.
"""

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from app.models.enums import ItemStatus, ReportType
from app.models.tables import Profile
from app.schemas.claim import ClaimCreate
from app.schemas.report import ReportCreate
from app.services.claim_service import ClaimService
from app.services.matching_service import MatchingService
from app.services.report_service import ReportService

# Tool schema definitions for Google Gemini Function Calling
FINDMATE_TOOL_DECLARATIONS = [
    {
        "name": "create_lost_report",
        "description": "File a new report for an item lost by the user on campus.",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Name or title of the lost item"},
                "category": {
                    "type": "string",
                    "description": "Category (Electronics, Bags & Wallets, Keys, Cards & IDs, Books & Stationery, Clothing & Apparel, Jewelry & Watches, Bottles & Tumblers, Other)",
                },
                "color": {"type": "string", "description": "Primary colour of item"},
                "brand": {"type": "string", "description": "Brand/maker if known"},
                "description": {"type": "string", "description": "Public description of the lost item"},
                "location_name": {"type": "string", "description": "Building, hall, or general campus area where lost"},
                "location_details": {"type": "string", "description": "Specific desk, room, or floor details"},
                "incident_date": {"type": "string", "description": "Approximate ISO date/time when lost"},
                "private_details": {
                    "type": "string",
                    "description": "Private identifying marks (serial number, lockscreen, hidden engraving)",
                },
            },
            "required": ["title", "category", "description", "location_name"],
        },
    },
    {
        "name": "create_found_report",
        "description": "File a report for an item found by the user on campus.",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Name or title of the found item"},
                "category": {"type": "string", "description": "Item category"},
                "color": {"type": "string", "description": "Primary colour"},
                "brand": {"type": "string", "description": "Brand name if visible"},
                "description": {"type": "string", "description": "Public description of the found item"},
                "location_name": {"type": "string", "description": "Location where item was found"},
                "location_details": {"type": "string", "description": "Where the physical item is currently kept"},
                "incident_date": {"type": "string", "description": "Approximate ISO date/time when found"},
            },
            "required": ["title", "category", "description", "location_name", "location_details"],
        },
    },
    {
        "name": "search_reports",
        "description": "Search campus lost and found reports by keywords, category, or report type.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Keyword to search in title, description, or location"},
                "report_type": {"type": "string", "enum": ["LOST", "FOUND"], "description": "Optional filter by type"},
                "category": {"type": "string", "description": "Optional category filter"},
            },
        },
    },
    {
        "name": "get_my_reports",
        "description": "Retrieve all lost and found reports filed by the current user.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "get_my_report_status",
        "description": "Check the current operational status and match count of a specific report owned by the user.",
        "parameters": {
            "type": "object",
            "properties": {
                "report_id": {"type": "string", "description": "UUID of the report to check"},
            },
            "required": ["report_id"],
        },
    },
    {
        "name": "find_potential_matches",
        "description": "Discover potential matching reports for a given item using the weighted matching engine.",
        "parameters": {
            "type": "object",
            "properties": {
                "report_id": {"type": "string", "description": "UUID of the report to find matches for"},
            },
            "required": ["report_id"],
        },
    },
    {
        "name": "submit_claim",
        "description": "Submit an ownership claim on a found item report.",
        "parameters": {
            "type": "object",
            "properties": {
                "report_id": {"type": "string", "description": "UUID of the found item report"},
                "claim_reason": {"type": "string", "description": "Explanation of why this item belongs to you"},
                "proof_description": {"type": "string", "description": "Confidential proof of ownership"},
            },
            "required": ["report_id", "claim_reason", "proof_description"],
        },
    },
    {
        "name": "get_application_help",
        "description": "Retrieve guidance on how the Lost & Found platform, claim verification, and recovery works.",
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "Topic: reporting, matching, claims, security, handover"},
            },
        },
    },
]


class FindMateToolExecutor:
    """Dispatches authorized tool calls to backend services."""

    def __init__(self):
        self.report_service = ReportService()
        self.matching_service = MatchingService()
        self.claim_service = ClaimService()

    def execute_tool(
        self, tool_name: str, arguments: dict[str, Any], current_user: Profile
    ) -> dict[str, Any]:
        """Execute a tool with current user context."""
        try:
            if tool_name == "create_lost_report":
                date_val = arguments.get("incident_date")
                parsed_date = datetime.fromisoformat(date_val) if date_val else datetime.now(timezone.utc)
                rep_in = ReportCreate(
                    title=arguments["title"],
                    report_type=ReportType.LOST,
                    category=arguments.get("category", "Other"),
                    color=arguments.get("color"),
                    brand=arguments.get("brand"),
                    description=arguments["description"],
                    location_name=arguments["location_name"],
                    location_details=arguments.get("location_details"),
                    incident_date=parsed_date,
                    private_details=arguments.get("private_details"),
                )
                res = self.report_service.create_report(current_user, rep_in)
                return {
                    "status": "success",
                    "report_id": str(res.id),
                    "title": res.title,
                    "message": f"Lost report successfully filed with ID: {res.id}",
                }

            elif tool_name == "create_found_report":
                date_val = arguments.get("incident_date")
                parsed_date = datetime.fromisoformat(date_val) if date_val else datetime.now(timezone.utc)
                rep_in = ReportCreate(
                    title=arguments["title"],
                    report_type=ReportType.FOUND,
                    category=arguments.get("category", "Other"),
                    color=arguments.get("color"),
                    brand=arguments.get("brand"),
                    description=arguments["description"],
                    location_name=arguments["location_name"],
                    location_details=arguments.get("location_details", "Kept with finder"),
                    incident_date=parsed_date,
                )
                res = self.report_service.create_report(current_user, rep_in)
                return {
                    "status": "success",
                    "report_id": str(res.id),
                    "title": res.title,
                    "message": f"Found report successfully filed with ID: {res.id}",
                }

            elif tool_name == "search_reports":
                query = arguments.get("query")
                rtype = arguments.get("report_type")
                report_type = ReportType(rtype) if rtype else None
                cat = arguments.get("category")
                res = self.report_service.list_reports(
                    current_user=current_user,
                    report_type=report_type,
                    category=cat,
                    query=query,
                    page=1,
                    page_size=5,
                )
                return {
                    "status": "success",
                    "total_found": res.total,
                    "items": [
                        {
                            "id": str(i.id),
                            "title": i.title,
                            "type": i.report_type.value,
                            "category": i.category,
                            "location": i.location_name,
                            "status": i.status.value,
                        }
                        for i in res.items
                    ],
                }

            elif tool_name == "get_my_reports":
                res = self.report_service.list_my_reports(current_user, page=1, page_size=10)
                return {
                    "status": "success",
                    "total": res.total,
                    "reports": [
                        {
                            "id": str(i.id),
                            "title": i.title,
                            "type": i.report_type.value,
                            "status": i.status.value,
                            "matches": i.match_count,
                        }
                        for i in res.items
                    ],
                }

            elif tool_name == "get_my_report_status":
                rep = self.report_service.get_report(arguments["report_id"], current_user)
                return {
                    "status": "success",
                    "id": str(rep.id),
                    "title": rep.title,
                    "report_status": rep.status.value,
                    "match_count": rep.match_count,
                }

            elif tool_name == "find_potential_matches":
                matches_res = self.matching_service.find_potential_matches(
                    arguments["report_id"], current_user, min_score=20.0, limit=5
                )
                return {
                    "status": "success",
                    "target_report_id": str(matches_res.target_report_id),
                    "matches_found": len(matches_res.matches),
                    "top_matches": [
                        {
                            "id": str(m.report.id),
                            "title": m.report.title,
                            "type": m.report.report_type.value,
                            "location": m.report.location_name,
                            "score": m.match_score,
                            "reasons": m.explanations,
                        }
                        for m in matches_res.matches
                    ],
                }

            elif tool_name == "submit_claim":
                claim_in = ClaimCreate(
                    claim_reason=arguments["claim_reason"],
                    proof_description=arguments["proof_description"],
                )
                claim_res = self.claim_service.submit_claim(
                    arguments["report_id"], current_user, claim_in
                )
                return {
                    "status": "success",
                    "claim_id": str(claim_res.id),
                    "report_id": str(claim_res.report_id),
                    "claim_status": claim_res.status.value,
                    "message": "Claim submitted for administrator review.",
                }

            elif tool_name == "get_application_help":
                topic = arguments.get("topic", "general").lower()
                help_texts = {
                    "reporting": "You can report Lost or Found items with title, category, location, and description. For lost items, you can also add private evidence to prove ownership later.",
                    "matching": "Our system continuously compares lost and found items based on Category (30%), Text Similarity (30%), Location (20%), Date (15%), and Attributes (5%).",
                    "claims": "If you see your item in the Found catalog, submit a claim with private details. Campus administrators review and approve genuine claims.",
                    "security": "Campus security oversees physical custody of valuable items until verified handovers are completed in person.",
                }
                return {
                    "status": "success",
                    "help": help_texts.get(topic, help_texts["reporting"]),
                }

            else:
                return {"status": "error", "message": f"Unknown tool: {tool_name}"}

        except Exception as e:
            return {"status": "error", "error_message": str(e)}
