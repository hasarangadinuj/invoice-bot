import re 
from pathlib import Path

import pdfplumber
import pandas as pd
from dateutil import parser as dateparser

INPUT_FOLDER = Path("input")
OUTPUT_FOLDER = Path("output")
EXCEL_FILE = OUTPUT_FOLDER / "invoices.xlsx"
CSV_FILE = OUTPUT_FOLDER / "invoices.csv"
DAY_FIRST = True  # Set to True if dates are in day-first format (e.g., DD/MM/YYYY), False for month-first (e.g., MM/DD/YYYY)

MONEY = re.compile(r"\d{1,3}(?:,\d{3})*(?:\.\d{1,2})?|\d+\.\d{1,2}") # Matches monetary values like 1,234.56 or 1234.56
MONTHS = "jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec"
DATE = re.compile(
    r"\d{4}[/-]\d{1,2}[/-]\d{1,2}"                               # 2026-03-14
    r"|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"                            # 14/03/2026
    rf"|\d{{1,2}}\s*(?:{MONTHS})[a-z]*\.?,?\s*\d{{2,4}}"         # 14 March 2026
    rf"|(?:{MONTHS})[a-z]*\.?\s*\d{{1,2}},?\s*\d{{2,4}}",        # March 14, 2026
    re.IGNORECASE,
)

def to_number(text):
    text = text.replace(",", "")
    try:
        return round(float(text), 2)
    except ValueError:
        return None

def find_after_label(text, labels):
    lines = text.splitlines()
    for label in labels:
        for i, line in enumerate(lines):
            if label in line.lower():
                numbers = MONEY.findall(line)
                if numbers:
                    return to_number(numbers[-1])
                if i + 1 < len(lines):
                    numbers = MONEY.findall(lines[i + 1])
                    if numbers:
                        return to_number(numbers[-1])

    return None

def find_invoice_number(text):
    match = re.search(
        r"invoice\s*(?:number|no|num|#)\.?\s*[:\-]?\s*([A-Za-z0-9\-/]+)",
        text, re.IGNORECASE,
    )
    return match.group(1) if match else None

def find_date(text):
    match = DATE.search(text)
    if not match:
        return None
    try:
        parsed = dateparser.parse(match.group(0), dayfirst=DAY_FIRST, fuzzy=True)
        return parsed.strftime("%Y-%m-%d")
    except Exception:
        return None

def find_vendor(text):
    for line in text.splitlines()[:5]:
        line = line.strip()
        if len(line) > 3 and not any(w in line.lower() for w in ["invoice", "date", "page"]):
            return line
    return None

def extract_invoice(path):
    with pdfplumber.open(path) as pdf:
        text = "\n".join((page.extract_text() or "") for page in pdf.pages)

    return {
        "invoice_number": find_invoice_number(text),
        "invoice_date": find_date(text),
        "vendor": find_vendor(text),
        "total": find_after_label(text, ["grand total", "total amount due", "total", "amount due", "balance due"]),
        "source_file": path.name,
    }

def main():
    OUTPUT_FOLDER.mkdir(exist_ok=True)
    INPUT_FOLDER.mkdir(exist_ok=True)

    pdf_files = sorted(INPUT_FOLDER.glob("*.pdf"))
    if not pdf_files:
        print("No PDF files found in the 'input' folder.")
        return

    rows = []
    for path in pdf_files:
        print(f"Reading {path.name} ...")
        row = extract_invoice(path)
        rows.append(row)
        print(f"   -> {row}")

    df = pd.DataFrame(rows)
    df.to_excel(EXCEL_FILE, index=False)
    df.to_csv(CSV_FILE, index=False)
    print(f"\nDone! Saved {len(rows)} invoice(s) to {EXCEL_FILE}")


if __name__ == "__main__":
    main()