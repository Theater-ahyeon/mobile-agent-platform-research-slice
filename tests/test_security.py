from agent_runtime.security import SafetyPolicy


def test_high_risk_requires_confirmation():
    policy = SafetyPolicy()
    assert policy.check({"type": "tap", "risk_level": "high"}).code == "confirmation_required"
    assert policy.check({"type": "tap", "risk_level": "high"}, user_confirmed=True).allowed


def test_stop_and_takeover_are_local_guards():
    policy = SafetyPolicy()
    policy.stop()
    assert policy.check({"type": "tap", "risk_level": "low"}).code == "stopped"
    policy.clear_stop()
    policy.pause_for_user()
    assert policy.check({"type": "tap", "risk_level": "low"}).code == "user_takeover"
    assert policy.check({"type": "resume", "risk_level": "low"}).code == "confirmation_required"
    assert policy.check({"type": "resume", "risk_level": "low"}, user_confirmed=True).allowed


def test_blocked_current_package_is_enforced():
    policy = SafetyPolicy(blocked_packages={"com.example.blocked"})
    decision = policy.check({"type": "tap", "risk_level": "low", "target": {}, "_current_package": "com.example.blocked"})
    assert decision.code == "blocked_package"
