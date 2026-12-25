from core.permission_manager import PermissionManager


def test_read_only_requires_no_confirmation():
    permissions = PermissionManager(
        confirmation_prompt=lambda message: False
    )
    authorized, reason = permissions.authorize(
        "read_only",
        False,
        "calculator",
    )
    assert authorized is True
    assert reason is None


def test_low_risk_confirmation_cancellation():
    permissions = PermissionManager(
        low_risk_confirmation=True,
        confirmation_prompt=lambda message: False,
    )
    authorized, reason = permissions.authorize(
        "low_risk_action",
        True,
        "open_website",
    )
    assert authorized is False
    assert reason == "Action cancelled by the user"


def test_sensitive_action_always_requires_confirmation():
    permissions = PermissionManager(
        low_risk_confirmation=False,
        confirmation_prompt=lambda message: True,
    )
    authorized, reason = permissions.authorize(
        "sensitive_action",
        False,
        "future_action",
    )
    assert authorized is True
    assert reason is None
