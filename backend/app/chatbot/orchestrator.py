"""
FindMate AI Assistant Orchestration Engine.
Integrates Google Gemini with structured tool calling and graceful fallback.
"""

import json
import re
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID
import httpx
from fastapi import HTTPException, status

from app.chatbot.tools import FINDMATE_TOOL_DECLARATIONS, FindMateToolExecutor
from app.core.config import get_settings
from app.models.tables import Profile
from app.repositories.chat_repository import ChatRepository
from app.schemas.chat import (
    ChatMessageResponse,
    ChatSessionResponse,
    ChatTurnResponse,
)

SYSTEM_PROMPT = """You are FindMate, the intelligent AI assistant for the Lost & Found platform.
Your mission is to help members report lost items, report found items, locate verified campus/public drop points,
search existing records, check potential matches, file support tickets, and submit ownership claims safely.

Rules you MUST strictly follow:
1. When a user wants to report a lost or found item, extract: title, category, colour, location, date/time, and description.
2. If important details are missing, politely ask the user for them before submitting.
3. If an item was found on campus, offer to look up the designated institution custodian and room details.
4. If an item was found in a public space, help them find verified partner drop points for physical safekeeping.
5. When executing a tool, use ONLY the authorized backend tools.
6. Never invent report IDs, claims, drop points, or search results. Always report the actual returned tool output.
7. Never approve or reject claims automatically (only human administrators can approve claims).
8. Keep personal identifying evidence safe and minimize unnecessary PII.
9. Be encouraging, concise, empathetic, and professional.
"""


class FindMateOrchestrator:
    """Manages chat turns, Gemini API interactions, and tool executions."""

    def __init__(self, chat_repo: Optional[ChatRepository] = None):
        self.chat_repo = chat_repo or ChatRepository()
        self.executor = FindMateToolExecutor()
        self.settings = get_settings()

    def create_session(
        self, current_user: Profile, title: Optional[str] = None
    ) -> ChatSessionResponse:
        """Create a new chat session."""
        session_data = {
            "user_id": current_user.id,
            "community_id": current_user.community_id,
            "title": title or "Chat with FindMate",
            "context": {"created_by": str(current_user.id)},
        }
        session = self.chat_repo.create_session(session_data)
        return ChatSessionResponse.model_validate(session)

    def list_sessions(self, current_user: Profile) -> list[ChatSessionResponse]:
        """List user's sessions."""
        sessions = self.chat_repo.list_sessions_by_user(current_user.id)
        return [ChatSessionResponse.model_validate(s) for s in sessions]

    def get_messages(
        self, session_id: UUID | str, current_user: Profile
    ) -> list[ChatMessageResponse]:
        """Get message history."""
        session = self.chat_repo.get_session(session_id)
        if not session or str(session.user_id) != str(current_user.id):
            raise HTTPException(status_code=404, detail="Chat session not found.")
        messages = self.chat_repo.list_messages(session_id)
        return [ChatMessageResponse.model_validate(m) for m in messages]

    async def handle_turn(
        self,
        session_id: UUID | str,
        user_message_text: str,
        current_user: Profile,
    ) -> ChatTurnResponse:
        """Process one conversational turn."""
        session = self.chat_repo.get_session(session_id)
        if not session or str(session.user_id) != str(current_user.id):
            raise HTTPException(status_code=404, detail="Chat session not found.")

        # 1. Save user message to database
        user_msg = self.chat_repo.create_message(
            {
                "session_id": session.id,
                "sender_role": "user",
                "content": user_message_text,
            }
        )

        history = self.chat_repo.list_messages(session.id)

        # 2. Try Gemini API first if configured and not placeholder
        api_key = self.settings.gemini_api_key.strip()
        assistant_text = ""
        action_name = None
        structured_info = None

        if api_key and not api_key.startswith("placeholder"):
            try:
                assistant_text, action_name, structured_info = await self._call_gemini(
                    history, user_message_text, current_user
                )
            except Exception as e:
                # Fallback to intelligent local intent engine if Gemini call fails
                assistant_text, action_name, structured_info = self._local_fallback(
                    user_message_text, current_user
                )
        else:
            # Local intent parser when Gemini key is not configured
            assistant_text, action_name, structured_info = self._local_fallback(
                user_message_text, current_user
            )

        # 3. Save assistant message to database
        asst_msg = self.chat_repo.create_message(
            {
                "session_id": session.id,
                "sender_role": "assistant",
                "content": assistant_text,
                "tool_calls": [{"action": action_name, "data": structured_info}] if action_name else None,
            }
        )

        return ChatTurnResponse(
            user_message=ChatMessageResponse.model_validate(user_msg),
            assistant_message=ChatMessageResponse.model_validate(asst_msg),
            action_performed=action_name,
            structured_data=structured_info,
        )

    async def _call_gemini(
        self, history: list, new_message: str, current_user: Profile
    ) -> tuple[str, Optional[str], Optional[dict[str, Any]]]:
        """Calls Google Gemini API with tool definitions."""
        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={self.settings.gemini_api_key}"

        # Build contents from message history
        contents = []
        for msg in history[-8:]:  # Last 8 messages for context
            role = "user" if msg.sender_role == "user" else "model"
            if msg.content and msg.content.strip():
                contents.append({"role": role, "parts": [{"text": msg.content.strip()}]})

        # Ensure the current user message is always present
        if not contents or contents[-1].get("parts", [{}])[0].get("text") != new_message.strip():
            contents.append({"role": "user", "parts": [{"text": new_message.strip()}]})

        # Gemini tool declaration format
        tools = [{"function_declarations": FINDMATE_TOOL_DECLARATIONS}]

        payload = {
            "contents": contents,
            "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "tools": tools,
        }

        async with httpx.AsyncClient(timeout=12.0) as client:
            resp = await client.post(endpoint, json=payload)
            if resp.status_code != 200:
                raise RuntimeError(f"Gemini API returned status {resp.status_code}: {resp.text}")

            result = resp.json()
            candidates = result.get("candidates", [])
            if not candidates:
                return "I'm having trouble understanding right now. How can I help you?", None, None

            content = candidates[0].get("content", {})
            parts = content.get("parts", [])

            # Check for function call
            for part in parts:
                if "functionCall" in part:
                    fn_call = part["functionCall"]
                    fn_name = fn_call.get("name")
                    fn_args = fn_call.get("args", {})

                    # Execute tool locally
                    tool_result = self.executor.execute_tool(fn_name, fn_args, current_user)

                    # Now send tool result back to Gemini for final response
                    followup_payload = {
                        "contents": contents + [
                            {"role": "model", "parts": [part]},
                            {
                                "role": "function",
                                "parts": [
                                    {
                                        "functionResponse": {
                                            "name": fn_name,
                                            "response": tool_result,
                                        }
                                    }
                                ],
                            },
                        ],
                        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                    }

                    followup_resp = await client.post(endpoint, json=followup_payload)
                    if followup_resp.status_code == 200:
                        f_res = followup_resp.json()
                        f_parts = f_res.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                        final_text = "".join([p.get("text", "") for p in f_parts])
                        return final_text, fn_name, tool_result

                    return f"Action {fn_name} executed successfully: {tool_result}", fn_name, tool_result

                elif "text" in part:
                    return part["text"], None, None

        return "I'm listening. Please let me know what item you lost or found.", None, None

    def _local_fallback(
        self, text: str, current_user: Profile
    ) -> tuple[str, Optional[str], Optional[dict[str, Any]]]:
        """Intelligent local conversational fallback when Gemini API is offline or unconfigured."""
        lowered = text.lower().strip()

        # 1. User wants to search reports
        if any(w in lowered for w in ["search", "look for", "find item", "anyone seen"]):
            # Extract query keyword
            match = re.search(r"(?:search|for|find|seen)\s+(?:a|an|the|my)?\s*([a-zA-Z0-9\s]+)", lowered)
            kw = match.group(1).strip() if match else lowered
            kw = re.sub(r"\b(please|can you|help me)\b", "", kw).strip()
            tool_res = self.executor.execute_tool("search_reports", {"query": kw}, current_user)
            count = tool_res.get("total_found", 0)
            items = tool_res.get("items", [])

            if count > 0:
                summary = f"I found **{count}** report(s) matching '{kw}':\n\n"
                for it in items[:3]:
                    summary += f"- **{it['title']}** ({it['type']}) at {it['location']} — *Status: {it['status']}*\n"
                summary += "\nYou can view more in the Explore catalog or ask me to check a specific report ID!"
                return summary, "search_reports", tool_res
            else:
                return f"I searched our database for '{kw}', but didn't find any matching active reports. Would you like me to help you file a report?", "search_reports", tool_res

        # 2. User reporting a lost item
        if any(w in lowered for w in ["lost my", "lost a", "i lost", "misplaced"]):
            # Extract color
            colors = ["black", "blue", "silver", "red", "white", "grey", "gray", "gold", "green", "brown"]
            found_color = next((c for c in colors if c in lowered), None)

            # Extract location
            locations = ["library", "cafeteria", "canteen", "lab", "gym", "hall", "auditorium", "student center"]
            found_loc = next((l.title() for l in locations if l in lowered), "Campus Main Quad")

            # Extract title
            item_match = re.search(r"lost (?:my|a|an)?\s*([a-zA-Z\s]+?)(?:near|in|at|yesterday|today|on|\.|$)", lowered)
            item_name = item_match.group(1).strip().title() if item_match else "Lost Item"
            if found_color and found_color.title() not in item_name:
                item_name = f"{found_color.title()} {item_name}"

            # If user already confirms or provides enough info
            if "confirm" in lowered or "yes" in lowered or len(lowered.split()) > 7:
                tool_res = self.executor.execute_tool(
                    "create_lost_report",
                    {
                        "title": item_name,
                        "category": "Electronics" if any(k in lowered for k in ["phone", "laptop", "headphone", "charger", "airpods"]) else "Bags & Wallets" if any(k in lowered for k in ["wallet", "bag", "purse", "backpack"]) else "Other",
                        "color": found_color.title() if found_color else None,
                        "description": text,
                        "location_name": found_loc,
                        "incident_date": datetime.now(timezone.utc).isoformat(),
                    },
                    current_user,
                )
                rep_id = tool_res.get("report_id", "N/A")
                return (
                    f"✅ **I've filed your lost report!**\n\n"
                    f"- **Item:** {item_name}\n"
                    f"- **Location:** {found_loc}\n"
                    f"- **Report ID:** `{rep_id}`\n\n"
                    f"Our matching engine is now monitoring for matching found items. You will receive an alert as soon as someone finds it!",
                    "create_lost_report",
                    tool_res,
                )
            else:
                return (
                    f"I can help you report your lost **{item_name}**!\n\n"
                    f"To make sure our matching engine finds it quickly, please confirm:\n"
                    f"1. **Location:** Was it lost near {found_loc}?\n"
                    f"2. **Unique Details:** Any serial number, stickers, or lockscreen details?\n\n"
                    f"Reply with 'yes, submit it' or give me any extra details to proceed.",
                    None,
                    None,
                )

        # 3. User checking status / my reports
        if any(w in lowered for w in ["my reports", "status", "check report"]):
            tool_res = self.executor.execute_tool("get_my_reports", {}, current_user)
            reps = tool_res.get("reports", [])
            if reps:
                lines = [f"Here are your active reports (Total: {len(reps)}):"]
                for r in reps[:4]:
                    lines.append(f"- **{r['title']}** [{r['type']}] — Status: `{r['status']}` (Matches: {r['matches']})")
                return "\n".join(lines), "get_my_reports", tool_res
            else:
                return "You don't have any active reports filed right now. Would you like to report a lost or found item?", "get_my_reports", tool_res

        # 4. Help
        if any(w in lowered for w in ["help", "how does", "what can you do"]):
            tool_res = self.executor.execute_tool("get_application_help", {"topic": "reporting"}, current_user)
            return (
                f"👋 **I'm FindMate, your campus Lost & Found assistant!**\n\n"
                f"Here are a few things I can do for you:\n"
                f"1. 📢 **File a Lost Item:** Tell me what you lost (e.g. *'I lost my black wallet near the library yesterday'*)\n"
                f"2. 📦 **Report a Found Item:** Tell me what you picked up and where you left it\n"
                f"3. 🔍 **Search the Catalog:** Ask me *'Has anyone found an Apple Pencil?'*\n"
                f"4. 🎯 **Check Matches & Status:** Say *'Check my reports'*\n\n"
                f"How can I help you today?",
                "get_application_help",
                tool_res,
            )

        # Default greeting / prompt
        return (
            f"Hello {current_user.full_name}! I'm FindMate. "
            f"Tell me what item you lost or found, or ask me to search campus reports for you.",
            None,
            None,
        )
