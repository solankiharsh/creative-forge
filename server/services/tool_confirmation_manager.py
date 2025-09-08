import asyncio
from typing import Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass
class ToolConfirmationRequest:
    tool_call_id: str
    session_id: str
    tool_name: str
    arguments: Dict[str, Any]
    created_at: datetime
    confirmed: Optional[bool] = None


class ToolConfirmationManager:
    """Tool confirmation manager"""

    def __init__(self):
        self.pending_confirmations: Dict[str, ToolConfirmationRequest] = {}
        self.confirmation_timeout = timedelta(minutes=5)  # 5 minutes timeout

    async def request_confirmation(
        self,
        tool_call_id: str,
        session_id: str,
        tool_name: str,
        arguments: Dict[str, Any],
    ) -> bool:
        """Request tool confirmation, return if it has been confirmed"""
        request = ToolConfirmationRequest(
            tool_call_id=tool_call_id,
            session_id=session_id,
            tool_name=tool_name,
            arguments=arguments,
            created_at=datetime.now(),
        )

        self.pending_confirmations[tool_call_id] = request

        # Wait for confirmation or timeout
        try:
            await asyncio.wait_for(
                self._wait_for_confirmation(tool_call_id),
                timeout=self.confirmation_timeout.total_seconds(),
            )
            return request.confirmed is True
        except asyncio.TimeoutError:
            # Timeout, automatically cancel
            self.cancel_confirmation(tool_call_id)
            return False

    async def _wait_for_confirmation(self, tool_call_id: str):
        """Wait for confirmation"""
        while tool_call_id in self.pending_confirmations:
            request = self.pending_confirmations[tool_call_id]
            if request.confirmed is not None:
                return
            await asyncio.sleep(0.1)

    def confirm_tool(self, tool_call_id: str) -> bool:
        """Confirm tool call"""
        if tool_call_id in self.pending_confirmations:
            self.pending_confirmations[tool_call_id].confirmed = True
            return True
        return False

    def cancel_confirmation(self, tool_call_id: str) -> bool:
        """Cancel tool call"""
        if tool_call_id in self.pending_confirmations:
            self.pending_confirmations[tool_call_id].confirmed = False
            return True
        return False

    def get_pending_request(
        self, tool_call_id: str
    ) -> Optional[ToolConfirmationRequest]:
        """Get pending request"""
        return self.pending_confirmations.get(tool_call_id)

    def cleanup_expired(self):
        """Cleanup expired confirmation requests"""
        now = datetime.now()
        expired_ids = [
            tool_call_id
            for tool_call_id, request in self.pending_confirmations.items()
            if now - request.created_at > self.confirmation_timeout
        ]
        for tool_call_id in expired_ids:
            del self.pending_confirmations[tool_call_id]


# Global instance
tool_confirmation_manager = ToolConfirmationManager()
