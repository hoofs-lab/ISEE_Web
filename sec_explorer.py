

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


def _extract_address(company: Company) -> tuple[Optional[str], AddressParts]:
  empty_parts: AddressParts = {
      "street1": None,
      "street2": None,
      "city": None,
      "state": None,
      "zipcode": None,
  }
  addr = getattr(company, "business_address", None)
  if callable(addr):
    addr = addr()
  if addr is None:
    return None, empty_parts

  if isinstance(addr, str):
    return addr.strip() or None, empty_parts

  parts_dict: AddressParts = {
      "street1": str(getattr(addr, "street1", "") or "").strip() or None,
      "street2": str(getattr(addr, "street2", "") or "").strip() or None,
      "city": str(getattr(addr, "city", "") or "").strip() or None,
      "state": str(getattr(addr, "state_or_country", "") or "").strip() or None,
      "zipcode": str(getattr(addr, "zipcode", "") or "").strip() or None,
  }
  ordered = [
      parts_dict["street1"],
      parts_dict["street2"],
      parts_dict["city"],
      parts_dict["state"],
      parts_dict["zipcode"],
  ]
  cleaned = [p for p in ordered if p]
  full_str = ", ".join(cleaned) if cleaned else str(addr).strip() or None
  return full_str, parts_dict


  def _pick_company_attr(company: Company, *attrs: str) -> Optional[str]:
    data = getattr(company, "data", None)
    for obj in (company, data):
      if obj is None:
        continue
      for attr in attrs:
        val = getattr(obj, attr, None)
        if callable(val):
          try:
            val = val()
          except Exception:
            val = None
        if val not in (None, ""):
          if isinstance(val, list):
            return ", ".join(str(x) for x in val if x) or None
          return str(val).strip()
    return None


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
  full_address, address_parts = _extract_address(company)

  return {
      "name": str(getattr(company, "name", ticker_or_cik)),
      "tickers": [str(t) for t in (getattr(company, "tickers", None) or [])],
      "cik": str(company.cik).zfill(10),
      "sic": _pick_company_attr(company, "sic"),
      "industry": _pick_company_attr(company, "industry", "sic_description"),
      "exchange": _pick_company_attr(company, "exchanges", "exchange"),
      "filer_category": _pick_company_attr(company, "category", "filer_category"),
      "fiscal_year_end": _pick_company_attr(company, "fiscal_year_end"),
      "state_of_incorporation": _pick_company_attr(
          company, "state_of_incorporation_description", "state_of_incorporation"
      ),
      "phone": _pick_company_attr(company, "phone"),
      "address": full_address,
      "address_parts": address_parts,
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


