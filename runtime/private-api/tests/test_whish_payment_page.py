from app.billing.whish import payment_page
from fastapi import HTTPException


def test_payment_page_uses_validated_plan_id() -> None:
    response = payment_page("signals")

    html = response.body.decode()
    assert "/billing/whish/starter/request" in html
    assert "/billing/whish/signals/request" not in html


def test_payment_page_rejects_unknown_plan() -> None:
    try:
        payment_page("<script>")
    except HTTPException as exc:
        assert exc.status_code == 404
    else:
        raise AssertionError("Unknown plan should be rejected")
