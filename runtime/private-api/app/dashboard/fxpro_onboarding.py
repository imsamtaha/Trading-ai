"""Disabled FxPro connector placeholder for the public, paper-only ATLAS build."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

router = APIRouter(tags=["fxpro-status"])
FXPRO_CONNECT_PATH = "/connect/fxpro-mt5"
LEGACY_FXPRO_CONNECT_PATH = "/connect/fxpro"
DEFAULT_FXPRO_URL = None

def fxpro_open_account_url():
    # This public dashboard does not direct users to broker onboarding.
    return None

def current_fxpro_demo_account():
    raise RuntimeError("FxPro account access is unavailable in the public ATLAS workspace.")

@router.get(FXPRO_CONNECT_PATH + "/status", include_in_schema=False)
def fxpro_mt5_status():
    raise HTTPException(status_code=503, detail="FxPro account data is not connected. This workspace supports public market data and paper simulation only.")

@router.post(FXPRO_CONNECT_PATH + "/verify", include_in_schema=False)
def fxpro_mt5_verify():
    raise HTTPException(status_code=410, detail="Broker account verification is disabled in this public ATLAS build.")

@router.get(LEGACY_FXPRO_CONNECT_PATH, include_in_schema=False)
def legacy_fxpro_mobile_entry():
    return RedirectResponse(url=FXPRO_CONNECT_PATH, status_code=308)

@router.get(FXPRO_CONNECT_PATH, response_class=HTMLResponse, include_in_schema=False)
def fxpro_mt5_entry():
    return HTMLResponse(
        "<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>ATLAS · Data Source Status</title>"
        "<body style='font:16px system-ui;background:#0b0f14;color:#f4f4f4;padding:28px;max-width:680px;margin:auto'>"
        "<h1>ATLAS INTELLIGENT</h1><h2>FxPro MT5 feed unavailable</h2>"
        "<p>This workspace does not connect to broker accounts, collect broker credentials, or submit orders.</p>"
        "<p>Use the public market-data view and paper portfolio for analysis and simulations.</p>"
        "<p><a href='/' style='color:#ff8a27'>Return to ATLAS dashboard</a></p></body></html>",
        headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"},
    )
