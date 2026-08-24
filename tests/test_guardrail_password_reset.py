from app.agents.guardrail_agent import GuardrailAgent


def test_password_reset_policy_is_allowed_when_supported_by_context():
    guardrail = GuardrailAgent()
    answer = (
        "Employees should contact the IT service desk through the support portal "
        "and verify their identity using MFA."
    )

    allowed, safe_answer = guardrail.validate(
        "How do I reset my password?",
        answer,
        [
            "For password reset requests, employees should contact the IT service desk "
            "through the support portal and verify their identity using MFA."
        ],
    )

    assert allowed is True
    assert safe_answer == answer
