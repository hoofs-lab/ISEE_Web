from typing import Any, Optional, TypedDict
from pydantic import BaseModel


class Identity(BaseModel):
  first_name: Optional[str] = None
  last_name: Optional[str] = None
  email: Optional[str] = None


class TickerRecord(TypedDict):
  cik: str
  ticker: str
  title: str


class AddressParts(TypedDict):
  street1: Optional[str]
  street2: Optional[str]
  city: Optional[str]
  state: Optional[str]
  zipcode: Optional[str]


class CompanyProfile(TypedDict):
  name: str
  tickers: list[str]
  cik: str
  sic: Optional[str]
  industry: Optional[str]
  exchange: Optional[str]
  filer_category: Optional[str]
  fiscal_year_end: Optional[str]
  state_of_incorporation: Optional[str]
  phone: Optional[str]
  address: Optional[str]
  address_parts: AddressParts
  icon_b64: Optional[str]


class FinancialMetrics(TypedDict):
  revenue: Optional[float]
  net_income: Optional[float]


class DataQualitySummary(TypedDict):
  has_xbrl: bool
  latest_annual_form: Optional[str]
  latest_annual_date: Optional[str]
  latest_quarterly_form: Optional[str]
  latest_quarterly_date: Optional[str]
  total_filings: int


class FilingSummary(TypedDict):
  file_number: Optional[str]
  description: Optional[str]
  file_type: str
  form: Optional[str]
  act: Optional[str]
  filing_date: str
  report_date: Optional[str]
  items: Optional[str]
  doc_name: str
  acceptanceDateTime: Optional[str]
  size_bytes: Optional[int]
  accession_number: str
  is_xbrl: bool
  is_inline_xbrl: bool


class AttachmentItem(TypedDict):
  sequence: Optional[str]
  document: Optional[str]
  description: Optional[str]
  file_type: str
  size_bytes: Optional[int]
  path: str


# For Table Card
class AttachmentsViewPayload(TypedDict):
  company: CompanyProfile
  filing: FilingSummary
  attachments: list[AttachmentItem]


class AttachmentContent(TypedDict):
  sequence: Optional[str]
  filename: str
  file_type: str
  content_mode: str  # "html" | "text" | "image_b64" | "table" | "archive"
  payload: Any       # str (HTML/texto/Base64) o list[dict] (filas/archivos internos)


class StatementRow(TypedDict):
  concept: str  # XBRL US-GAAP tag (e.g., "us-gaap_Revenues")
  label: str  # Human-readable line item (e.g., "Total Revenue")
  level: int  # Indentation depth for subtotals (0, 1, 2)
  values: dict[str, Optional[float]]  # Maps period date -> numeric value


class FinancialStatement(TypedDict):
  cik: str
  accession_number: str
  statement_type: str  # "income_statement" | "balance_sheet" | "cash_flow"
  currency: str  # e.g., "USD"
  periods: list[str]  # Ordered column headers (e.g., ["2026-09-26", "2025-09-27"])
  rows: list[StatementRow]

class NormalizedAnnualMetrics(TypedDict):
  ticker: str
  fiscal_year: int
  revenue: Optional[float]
  operating_income: Optional[float]
  net_income: Optional[float]
  free_cash_flow: Optional[float]
  total_debt: Optional[float]
  cash_and_equivalents: Optional[float]


class AIAnalysisResult(TypedDict):
  summary_markdown: str
  selected_peers: list[str]
  assumptions: dict[str, Any]
  excel_b64: Optional[str]
