from __future__ import annotations

from typing import Callable, Optional


class PermissionManager:
    def __init__(
        self,
        low_risk_confirmation: bool = True,
        confirmation_prompt: Optional[Callable[[str], bool]] = None,
    ) -> None:
        self.low_risk_confirmation = low_risk_confirmation
        self.confirmation_prompt = confirmation_prompt or self._cli_prompt

    @staticmethod
    def _cli_prompt(message: str) -> bool:
        try:
            answer = input(f"{message} [y/N]: ").strip().lower()
        except EOFError:
            return False
        return answer in {"y", "yes"}

    def authorize(
        self,
        permission: str,
        requires_confirmation: bool,
        tool_name: str,
    ) -> tuple[bool, Optional[str]]:
        if permission == "sensitive_action":
            approved = self.confirmation_prompt(
                f"SENSITIVE ACTION: Permit ULTRON to execute '{tool_name}'?"
            )
            if not approved:
                return False, "Action cancelled by the user"
            return True, None
        if permission == "low_risk_action" and (
            requires_confirmation or self.low_risk_confirmation
        ):
            approved = self.confirmation_prompt(
                f"Permit ULTRON to execute '{tool_name}'?"
            )
            if not approved:
                return False, "Action cancelled by the user"
        return True, None
