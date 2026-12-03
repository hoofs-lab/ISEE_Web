

import base64
from functools import lru_cache
import os
from typing import Optional
from edgar import Company, set_identity
from edgar.reference.tickers import get_company_tickers
from schemas import (
    CompanyProfile,
    FinancialMetrics,
    Identity,
    TickerRecord,
)


def _format_identity(identity: Identity) -> str:
  first_name = (identity.first_name or "").strip().title()
  last_name = (identity.last_name or "").strip().title()
  email = (identity.email or "").strip().lower()

  if not (first_name and last_name and "@" in email and "." in email):
    raise ValueError(
        "Please check information: valid full name and email required."
    )

  return f"{first_name} {last_name} {email}"


def _clean_identifier(ticker_or_cik: str) -> str:
  cleaned = (ticker_or_cik or "").strip().upper()
  if not cleaned:
    raise ValueError("Please enter a Ticker symbol or CIK number.")
  if cleaned.isdigit():
    if len(cleaned) > 10:
      raise ValueError(
          f"Invalid CIK '{cleaned}': CIK cannot exceed 10 digits."
      )
    return cleaned.zfill(10)
  return cleaned


def _get_company(ticker_or_cik: str) -> Company:
  cleaned = _clean_identifier(ticker_or_cik)
  try:
    company = Company(cleaned)
  except Exception as e:
    raise ValueError(f"No company found for '{cleaned}'.") from e

  if not getattr(company, "cik", None):
    raise ValueError(f"No company found for '{cleaned}'.")
  return company


def _encode_company_icon(company: Company) -> Optional[str]:
  try:
    icon_bytes = company.get_icon()
    if icon_bytes:
      return base64.b64encode(icon_bytes).decode("utf-8")
  except Exception:
    pass
  return None


def _format_business_address(company: Company) -> Optional[str]:
  addr = getattr(company, "business_address", None)
  if not addr:
    return None

  if isinstance(addr, dict):
    parts = [
        addr.get("street1"),
        addr.get("street2"),
        addr.get("city"),
        addr.get("state_or_country") or addr.get("stateOrCountry"),
        addr.get("zipcode") or addr.get("zip_code"),
    ]
  else:
    parts = [
        getattr(addr, "street1", None),
        getattr(addr, "street2", None),
        getattr(addr, "city", None),
        getattr(addr, "state_or_country", None)
        or getattr(addr, "stateOrCountry", None),
        getattr(addr, "zipcode", None) or getattr(addr, "zip_code", None),
    ]

  cleaned_parts = [str(p).strip() for p in parts if p]
  return ", ".join(cleaned_parts) if cleaned_parts else None


def configure_sec_identity(
    identity: Optional[Identity] = None,
) -> str:
  sec_identity = _format_identity(identity)
  set_identity(sec_identity)
  return sec_identity


@lru_cache(maxsize=1)
def fetch_all_tickers() -> list[TickerRecord]:
  raw = get_company_tickers()

  if hasattr(raw, "to_pandas"):
    df = raw.to_pandas()
  elif hasattr(raw, "data") and hasattr(raw.data, "to_pandas"):
    df = raw.data.to_pandas()
  elif hasattr(raw, "data"):
    df = raw.data
  else:
    df = raw

  records: list[TickerRecord] = []
  rows = df.to_dict(orient="records") if hasattr(df, "to_dict") else list(df)

  for row in rows:
    if isinstance(row, dict):
      cik_val = row.get("cik") or row.get("cik_str") or ""
      ticker_val = row.get("ticker") or ""
      title_val = row.get("title") or row.get("name") or row.get("company") or ""
    else:
      cik_val = getattr(row, "cik", "") or getattr(row, "cik_str", "")
      ticker_val = getattr(row, "ticker", "")
      title_val = (
          getattr(row, "title", "")
          or getattr(row, "name", "")
          or getattr(row, "company", "")
      )

    if cik_val and ticker_val:
      records.append({
          "cik": str(cik_val).zfill(10),
          "ticker": str(ticker_val).upper(),
          "title": str(title_val),
      })

  return records


def get_company_profile(ticker_or_cik: str) -> CompanyProfile:
  company = _get_company(ticker_or_cik)

  return {
      "name": str(company.name),
      "tickers": [str(t) for t in (company.tickers or [])],
      "cik": str(company.cik).zfill(10),
      "sic": str(company.sic) if company.sic else None,
      "industry": str(company.industry) if company.industry else None,
      "address": _format_business_address(company),
      "icon_b64": _encode_company_icon(company),
  }


def get_financial_metrics(ticker_or_cik: str) -> FinancialMetrics:
  company = _get_company(ticker_or_cik)
  financials = company.get_financials()

  if not financials:
    return {"revenue": None, "net_income": None}

  revenue = financials.get_revenue()
  net_income = financials.get_net_income()

  return {
      "revenue": float(revenue) if revenue is not None else None,
      "net_income": float(net_income) if net_income is not None else None,
  }


