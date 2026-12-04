from typing import Optional
from assets import ASSETS
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from schemas import (
    CompanyOverviewResponse,
    FilingSummary,
    Identity,
    TickerRecord,
    VerifyIdentityResponse,
)
from sec_explorer import (
    configure_sec_identity,
    fetch_all_tickers,
    get_company_filings,
    get_company_profile,
    get_financial_metrics,
)


app = FastAPI(title="SEC Explorer API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/assets")
def read_assets():
  return ASSETS


def _require_identity(
    first_name: str | None,
    last_name: str | None,
    email: str | None,
) -> str:
  user_identity = Identity(
      first_name=first_name,
      last_name=last_name,
      email=email,
  )
  return configure_sec_identity(user_identity)


@app.post("/identity/verify")
def verify_identity(identity: Identity):
  try:
    formatted = configure_sec_identity(identity)
    return {"status": "verified", "sec_identity": formatted}
  except ValueError as exc:
    raise HTTPException(status_code=400, detail=str(exc))


@app.get("/tickers")
def read_tickers(
    x_first_name: str | None = Header(default=None),
    x_last_name: str | None = Header(default=None),
    x_email: str | None = Header(default=None),
):
  try:
    _require_identity(x_first_name, x_last_name, x_email)
    return fetch_all_tickers()
  except ValueError as exc:
    raise HTTPException(status_code=400, detail=str(exc))


@app.get("/company/{ticker_or_cik}")
def read_company(
    ticker_or_cik: str,
    x_first_name: str | None = Header(default=None),
    x_last_name: str | None = Header(default=None),
    x_email: str | None = Header(default=None),
):
  try:
    active = _require_identity(x_first_name, x_last_name, x_email)
    return {
        "sec_identity": active,
        "profile": get_company_profile(ticker_or_cik),
        "metrics": get_financial_metrics(ticker_or_cik),
    }
  except ValueError as exc:
    raise HTTPException(status_code=400, detail=str(exc))
  except Exception as exc:
    raise HTTPException(status_code=404, detail=str(exc))


@app.get("/company/{ticker_or_cik}/filings", response_model=list[FilingSummary])
def read_company_filings(
    ticker_or_cik: str,
    limit: int = 200,
    x_first_name: Optional[str] = Header(None),
    x_last_name: Optional[str] = Header(None),
    x_email: Optional[str] = Header(None),
):
  _require_identity(x_first_name, x_last_name, x_email)
  try:
    return get_company_filings(ticker_or_cik, limit=limit)
  except ValueError as exc:
    raise HTTPException(status_code=404, detail=str(exc)) from exc
  except Exception as exc:
    raise HTTPException(status_code=500, detail=str(exc)) from exc
