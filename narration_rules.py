# -*- coding: utf-8 -*-
"""
Tally Automation: Narration Rules & Transaction Playbook
Based on the Chartered Accountant AI Specification (Ozil Build Guide).
"""

import re
from typing import Dict, Any, List, Optional, Tuple

# 1. Banned words: These can NEVER be party or vendor names
BANNED_WORDS = {
    "bank", "bank accounts", "cash", "cash-in-hand", "profit & loss a/c", "p&l",
    "transfer", "cheque", "deposit", "withdrawal", "payment", "receipt", "contra",
    "of i", "bak", "upi", "neft", "rtgs", "imps", "vps", "chg", "int", "ref", "bil", "inft",
    "state", "india", "ltd", "pvt", "auto", "cr", "dr", "service", "washing", "repair",
    "bill", "nach", "ach", "ecs", "nfs", "mmt", "atm", "chq", "clg", "pos", "ips", "ecom",
    "i bank", "bank ltd", "ak mahindra", "bank of i", "bank upi", "phonepe", "paytm", "gpay",
    "google pay", "razorpay", "bharatpe", "citrus pay", "bbps"
}

# 2. Known Banking Stopwords / Fragments to clean from narrations
STOPWORDS = {
    "upi", "neft", "rtgs", "imps", "bil", "inft", "bak", "vps", "mmt", "atm", "chg", "int", "ref",
    "axis", "hdfc", "sbi", "icici", "kotak", "state", "bank", "of", "india", "ltd", "pvt", "ors", "pay",
    "andhra", "cash", "transfer", "ost", "ps", "wdl", "amt", "phone", "paytm", "gpay", "phonepe",
    "idbi", "canara", "syndicate", "baroda", "federal", "pnb", "central", "yes", "karur", "indusind",
    "hsbc", "standard", "chartered", "dbs", "corp", "corporation"
}

# 3. Known Indian Cities / Towns (Cities are locations, NEVER party names)
CITIES = {
    "hyderabad", "secunderabad", "guntur", "vijayawada", "delhi", "mumbai", "bangalore",
    "chennai", "kolkata", "pune", "noida", "thane", "panjagutta", "balanagar", "bhayander",
    "mira road", "medak", "markapur", "ahmedabad", "surat", "jaipur", "lucknow", "kanpur",
    "nagpur", "indore", "bhopal", "visakhapatnam", "patna", "vadodara", "ghaziabad", "ludhiana"
}

# 4. Standard Allowed Tally Accounting Groups
ALLOWED_TALLY_GROUPS = {
    "Sundry Debtors",
    "Sundry Creditors",
    "Cash-in-Hand",
    "Bank Accounts",
    "Bank OD A/c",
    "Indirect Expenses",
    "Direct Expenses",
    "Indirect Incomes",
    "Direct Incomes",
    "Duties & Taxes",
    "Loans & Advances (Asset)",
    "Secured Loans",
    "Unsecured Loans",
    "Capital Account",
    "Fixed Assets",
    "Investments",
    "Deposits (Asset)",
    "Current Assets",
    "Current Liabilities"
}


def clean_narration(raw: str) -> str:
    """
    Cleans a working copy of the narration while preserving key alphanumeric identifiers.
    Removes leftover fragments like 'OfI/', 'Bank/', 'I Bank', 'BANK LTD/', 'ak Mahindra/'.
    """
    n = str(raw or "").strip()
    # Strip leading bank prefixes/leftovers
    n = re.sub(r'^(?:OfI|Of\s*I|I\s*Bank|BANK\s*LTD|ak\s*Mahindra|Bank)[\/\s]+', '', n, flags=re.I)
    return n.strip()


def mask_sensitive_data(narration: str) -> str:
    """
    Masks account numbers, card numbers, phone numbers before sending to outside AI.
    """
    text = narration
    # Mask 10-digit mobile numbers (except in standard ref sequences)
    text = re.sub(r'\b[6-9]\d{9}\b', 'XXXXXXXXXX', text)
    # Mask card numbers (16 digits or 12 digits)
    text = re.sub(r'\b(?:\d{4}[-\s]?){3}\d{4}\b', 'XXXX-XXXX-XXXX-XXXX', text)
    # Mask bank account numbers (9 to 18 digits)
    text = re.sub(r'\b\d{11,18}\b', lambda m: m.group(0)[:3] + 'XXXXXX' + m.group(0)[-2:], text)
    return text


def extract_candidate_party(narration: str) -> Optional[Tuple[str, str]]:
    """
    Extracts candidate party name from UPI, NEFT, IMPS, or Cheque Clearing text.
    Returns (suggested_name, evidence_handle) or None.
    """
    n = clean_narration(narration)

    # 1. NEFT with asterisks: NEFT*IFSC*REF*PARTY
    neft_star = re.search(r'NEFT\*[A-Z0-9]+\*[A-Z0-9]+\*([A-Za-z0-9\s\.\&\-]+)', n, re.I)
    if neft_star:
        p = neft_star.group(1).strip()
        words = [w for w in p.split() if w.lower() not in {"cms", "utr", "neft"} and len(w) >= 2]
        if words:
            name = " ".join(words).title()
            if name.lower() not in CITIES and name.lower() not in BANNED_WORDS:
                return (name[:35], p)

    # 2. NEFT with hyphens: NEFT-REF-PARTY-REMARK-ACC-IFSC
    neft_hyphen = re.search(r'NEFT\-[A-Z0-9]+\-([A-Za-z\s\.\&\-]+?)\-', n, re.I)
    if neft_hyphen:
        p = neft_hyphen.group(1).strip()
        if len(p) >= 3 and p.lower() not in CITIES and p.lower() not in BANNED_WORDS:
            return (p.title()[:35], p)

    # 3. IMPS with hyphens: IMPS-REF-PARTY-BANK-ACC-REMARK
    imps_hyphen = re.search(r'IMPS\-\d+\-([A-Za-z\s\.\&\-]+?)\-', n, re.I)
    if imps_hyphen:
        p = imps_hyphen.group(1).strip()
        if len(p) >= 3 and p.lower() not in CITIES and p.lower() not in BANNED_WORDS:
            return (p.title()[:35], p)

    # 4. MMT/IMPS with slashes: MMT/IMPS/REF/[REMARK/]?PARTY/BANK
    mmt_match = re.search(r'MMT\/IMPS\/\d+\/(?:[A-Za-z0-9\s]+\/)?([A-Za-z\s\.\&\-]+?)\/(?:[A-Za-z0-9\s]+BANK|AXIS|HDFC|ICICI|SBI)', n, re.I)
    if mmt_match:
        p = mmt_match.group(1).strip()
        if len(p) >= 3 and p.lower() not in {"repair", "service", "car repair", "jetta"} and p.lower() not in CITIES:
            return (p.title()[:35], p)

    # 5. Cheque Clearing: CLG/PARTY/CHQ/BANK
    clg_match = re.search(r'CLG\/([A-Za-z\s\.\&\-]+?)\/\d+', n, re.I)
    if clg_match:
        p = clg_match.group(1).strip()
        if len(p) >= 3 and p.lower() not in CITIES and p.lower() not in BANNED_WORDS:
            return (p.title()[:35], p)

    # 6. UPI Handle: user@bank (including truncated @p / @o / @ok... handles)
    upi_at = re.search(r'([a-zA-Z0-9_\.\-]+)@(?:ok[a-zA-Z]*|icici|axis|hdfc|sbi|paytm|ybl|apl|ibl|kotak|p|o)\b', n, re.I)
    if upi_at:
        handle = upi_at.group(1)
        if not re.match(r'^\d+$', handle) and len(re.findall(r'[a-zA-Z]', handle)) >= 3:
            cleaned = re.sub(r'\d+', ' ', handle)
            cleaned = re.sub(r'[_\.\-]+', ' ', cleaned).strip()
            words = [w for w in cleaned.split() if w.lower() not in {"upi", "ok", "pay"} and w.lower() not in STOPWORDS and len(w) >= 2]
            if words:
                name = " ".join(words).title()
                if name.lower() not in CITIES and name.lower() not in BANNED_WORDS:
                    return (name[:35], handle)

    # 7. UPI slash pattern: [NUM/]?UPI/REF/[UPI|Ok|Pay|Parts|Oil|Car]?/NAME/BANK
    parts = [p.strip() for p in re.split(r'[\/\|\:]+', n) if p.strip()]
    upi_idx = -1
    for idx, p in enumerate(parts):
        if p.upper() == "UPI":
            upi_idx = idx
            break
    if upi_idx != -1 and len(parts) > upi_idx + 1:
        for p in parts[upi_idx + 1:]:
            if re.match(r'^\d+$', p) or len(p) < 3:
                continue
            # Strip trailing digits/dots from UPI usernames (e.g. satibabu.970095 -> Satibabu, evercarsindiapv -> Evercarsindiapv)
            p_clean = re.sub(r'[\d\.\@\-\_]+', ' ', p).strip()
            words = [w for w in p_clean.split() if w.lower() not in STOPWORDS and w.lower() not in {"parts", "oil", "car", "service", "repair", "gst", "ors"} and len(w) >= 3]
            if words:
                name = " ".join(words).title()
                if name.lower() not in CITIES and name.lower() not in BANNED_WORDS:
                    return (name[:35], p)

    return None


def apply_playbook_rules(narration: str, deposit: float, withdrawal: float, existing_ledgers: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """
    Applies fixed rules from Section 5 of the build guide for clear, unambiguous accounting cases.
    Returns structured answer dict or None.
    """
    n = clean_narration(narration)
    n_lower = n.lower()
    is_dep = deposit > 0

    # 1. Cash and Own Accounts (Contra)
    if any(k in n_lower for k in [
        "cash wdl", "atm wdl", "atm/spcnl", "atm/sfcnm", "nfs/", "cash withdrawn",
        "micro atm cash dep", "cash dep", "by cash -", "by cash-", "cash deposited"
    ]):
        has_cash = any(ex.get("name", "").strip().lower() in ["cash", "cash-in-hand"] for ex in existing_ledgers)
        return {
            "party": "",
            "party_evidence": "",
            "transaction_type": "Cash withdrawal / deposit",
            "voucher_type": "Contra",
            "ledger": "Cash",
            "group": "Cash-in-Hand",
            "confidence": "High",
            "reason": "ATM / Branch cash movement mapped to Cash-in-Hand per playbook.",
            "question": ""
        }

    # Transfer between own bank accounts
    if any(k in n_lower for k in ["trfr from: auto pride", "transfer to ca", "transfer from ca", "cheque transfer to", "to own a/c", "self transfer"]):
        return {
            "party": "",
            "party_evidence": "",
            "transaction_type": "Transfer between own bank accounts",
            "voucher_type": "Contra",
            "ledger": "Bank Accounts",
            "group": "Bank Accounts",
            "confidence": "Medium",
            "reason": "Internal bank transfer between company accounts.",
            "question": "Confirm which bank account is the other side of this transfer."
        }

    # 2. Bank Charges, SMS Fees, Card Fees (Indirect Expenses)
    if any(k in n_lower for k in [
        "comm - other misc", "atmcard amc", "inb e mandate", "nach fail insuf bal",
        "sms alert", "chg:", "charges", "folio charges", "annual fee", "card fee", "debit card charges"
    ]):
        has_chg = any(ex.get("name", "").strip().lower() == "bank charges" for ex in existing_ledgers)
        return {
            "party": "",
            "party_evidence": "",
            "transaction_type": "Bank, SMS or card charges",
            "voucher_type": "Payment",
            "ledger": "Bank Charges",
            "group": "Indirect Expenses",
            "confidence": "High",
            "reason": "Statutory bank fees and service charges per playbook.",
            "question": ""
        }

    # 3. Bank Interest Income (Indirect Incomes)
    if any(k in n_lower for k in [
        "interest credit", "credit interest capitalised", "int.pd:", "interest received", "fd interest"
    ]):
        return {
            "party": "",
            "party_evidence": "",
            "transaction_type": "Interest received",
            "voucher_type": "Receipt",
            "ledger": "Bank Interest Income",
            "group": "Indirect Incomes",
            "confidence": "High",
            "reason": "Quarterly or annual savings/FD interest credited by bank.",
            "question": ""
        }

    # 4. Income Tax Refund
    if any(k in n_lower for k in ["itdtax refund", "tax refund", "income tax refund"]):
        return {
            "party": "Income Tax Department",
            "party_evidence": "ITDTAX REFUND",
            "transaction_type": "Tax refund",
            "voucher_type": "Receipt",
            "ledger": "Income Tax Refund",
            "group": "Duties & Taxes",
            "confidence": "High",
            "reason": "Government income tax refund credit.",
            "question": ""
        }

    # 5. Taxes and Statutory Dues
    if any(k in n_lower for k in ["cbdt tax", "gst payment", "tds payment", "advance tax", "challan"]):
        return {
            "party": "",
            "party_evidence": "CBDT / GST",
            "transaction_type": "GST or TDS payment",
            "voucher_type": "Payment",
            "ledger": "Duties & Taxes",
            "group": "Duties & Taxes",
            "confidence": "High",
            "reason": "Government statutory tax remittance.",
            "question": ""
        }

    # 6. Fuel and Vehicle Running Expenses
    if any(k in n_lower for k in [
        "filling station", "bharat petroleum", "hpcl", "bpcl", "iocl", "petrol", "diesel",
        "kishan service station", "metrofuel", "discount on fuel purchase"
    ]):
        is_discount = "discount on fuel" in n_lower or is_dep
        return {
            "party": "",
            "party_evidence": "Fuel purchase / discount",
            "transaction_type": "Fuel and vehicle running",
            "voucher_type": "Receipt" if is_discount else "Payment",
            "ledger": "Fuel & Conveyance Expenses",
            "group": "Indirect Expenses",
            "confidence": "High",
            "reason": "Fuel merchant station payment or cashback credit.",
            "question": ""
        }

    # 7. Utilities & Everyday Overhead Expenses
    if any(k in n_lower for k in ["vodafone", "airtel", "reliance jio", "jio prep", "bsnl", "broadband"]):
        return {
            "party": "",
            "party_evidence": "Telecom",
            "transaction_type": "Rent, electricity, phone, internet",
            "voucher_type": "Payment",
            "ledger": "Telephone & Internet Expenses",
            "group": "Indirect Expenses",
            "confidence": "High",
            "reason": "Mobile or internet utility service provider payment.",
            "question": ""
        }

    if any(k in n_lower for k in ["tsspdcl", "bescom", "tneb", "power bill", "electricity"]):
        return {
            "party": "",
            "party_evidence": "Electricity",
            "transaction_type": "Rent, electricity, phone, internet",
            "voucher_type": "Payment",
            "ledger": "Electricity Expenses",
            "group": "Indirect Expenses",
            "confidence": "High",
            "reason": "Electricity board power bill payment.",
            "question": ""
        }

    if any(k in n_lower for k in ["swiggy", "zomato", "shadab food", "spicy resta", "wow momo", "almond house"]):
        return {
            "party": "",
            "party_evidence": "Restaurant / Food",
            "transaction_type": "Software, advertising, travel, food",
            "voucher_type": "Payment",
            "ledger": "Food & Refreshment Expenses",
            "group": "Indirect Expenses",
            "confidence": "High",
            "reason": "Food and business refreshment expenses.",
            "question": ""
        }

    # 8. Loan EMI / Financial Repayments
    if any(k in n_lower for k in [
        "homecrindfinpvtltd", "indiabulls housing finance", "hdfcmf-billpay", "canrobmfsip-billpay",
        "mirassmfsip-billpay", "emi 4923306", "emi 50037630"
    ]):
        return {
            "party": "",
            "party_evidence": "EMI / Financial Institution",
            "transaction_type": "Loan EMI",
            "voucher_type": "Payment",
            "ledger": "Loan Repayment",
            "group": "Loans & Advances (Asset)",
            "confidence": "High",
            "reason": "Loan installment or SIP EMI remittance per playbook.",
            "question": ""
        }

    return None


def validate_ai_response(resp: Dict[str, Any], raw_narration: str, deposit: float, withdrawal: float, existing_ledgers: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Rigorous code validation according to Section 3 & 4 of the guide.
    Rules:
    - Never invent names (no 'Hyderabad Vendor', 'Bank UPI').
    - Cities, bank fragments, and number strings are stripped or rejected.
    - If checks fail or confidence is low -> marked 'Needs review'.
    """
    n = clean_narration(raw_narration)
    n_lower = n.lower()
    is_dep = deposit > 0

    party = str(resp.get("party") or "").strip()
    ledger = str(resp.get("ledger") or "").strip()
    group = str(resp.get("group") or "").strip()
    conf = str(resp.get("confidence") or "Low").capitalize()
    reason = str(resp.get("reason") or "").strip()
    question = str(resp.get("question") or "").strip()
    v_type = resp.get("voucher_type") or ("Receipt" if is_dep else "Payment")

    # 1. Clean party name: Strip cities, numbers, or banned words
    if party.lower() in BANNED_WORDS or party.lower() in CITIES:
        party = ""
    if re.search(r'\d{4,}', party) or re.match(r'^[\d\s\.\/\-\@]+$', party):
        party = ""

    # Never allow invented labels like 'Hyderabad Vendor' or 'Bank UPI'
    if re.search(r'\b(?:vendor|customer|upi)\b', party, re.I):
        party = ""

    # 2. Check if party really appears in narration or UPI handle
    if party and party.lower() not in n_lower:
        cand_party = extract_candidate_party(n)
        if not cand_party or cand_party[0].lower() != party.lower():
            tally_match = any(ex.get("name", "").strip().lower() == party.lower() for ex in existing_ledgers)
            if not tally_match:
                party = ""

    # 3. If party is empty, check if it's purely reference numbers + city
    if not party:
        parts = [p.strip() for p in re.split(r'[\/\|\:]+', n) if p.strip()]
        has_letters = any(re.search(r'[a-zA-Z]{3,}', p) and p.lower() not in CITIES and p.lower() not in STOPWORDS for p in parts)
        if not has_letters:
            conf = "Low"
            reason = "Narration contains only reference numbers and location; no party identified."
            question = "Who was this payment to / received from?"

    # 4. Group validation
    if group not in ALLOWED_TALLY_GROUPS:
        group = "Sundry Debtors" if is_dep else "Sundry Creditors"

    # 5. Ledger naming rules
    if party:
        # Check against existing Tally ledgers (exact canonical spelling)
        matched_ex = next((ex for ex in existing_ledgers if ex.get("name", "").strip().lower() == party.lower()), None)
        if matched_ex:
            ledger = matched_ex["name"]
            group = matched_ex.get("parent") or group
            is_existing = True
            conf = "High"
        else:
            ledger = party
            is_existing = False
            if conf == "High":
                conf = "Medium"
    else:
        is_existing = any(ex.get("name", "").strip().lower() == ledger.lower() for ex in existing_ledgers)
        if not ledger:
            conf = "Low"

    return {
        "party": party,
        "party_evidence": resp.get("party_evidence") or "",
        "transaction_type": resp.get("transaction_type") or ("Receipt" if is_dep else "Payment"),
        "voucher_type": v_type,
        "ledger": ledger,
        "group": group,
        "confidence": conf,
        "reason": reason or ("Ready for approval" if conf != "Low" else "Needs review"),
        "question": question,
        "is_existing": is_existing
    }


STANDARD_HEADS = {
    "cash", "bank accounts", "bank charges", "bank interest income",
    "duties & taxes", "income tax refund", "fuel & conveyance expenses",
    "telephone & internet expenses", "electricity expenses",
    "food & refreshment expenses", "loan repayment", "salary & wages",
    "rent expenses", "software subscriptions", "professional & legal fees",
    "vehicle running expenses"
}


def normalize_ledger_key(name: str) -> str:
    """Case-insensitive, whitespace/punctuation-insensitive ledger matching key."""
    return re.sub(r'[^a-z0-9]', '', str(name or "").strip().lower())


def find_deterministic_tally_match(extracted_name: str, existing_ledgers: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """
    Strictly matches extracted_name against live TallyPrime ledgers:
    1) Exact case-insensitive match (ignores Capital/Small letters).
    2) Exact alphanumeric collapsed match (e.g. 'Vikranth Patel' <-> 'vikranthpatel').
    Never matches banned/generic names like 'Bank' or 'Of I' unless extracted_name itself is 'Cash'.
    """
    raw = str(extracted_name or "").strip()
    if not raw or raw.lower() == "assess":
        return None

    low = raw.lower()
    norm = normalize_ledger_key(raw)
    if not norm:
        return None

    # 1. Case-insensitive exact match
    for ex in existing_ledgers:
        ex_name = str(ex.get("name") or "").strip()
        if ex_name and ex_name.lower() == low:
            return ex

    # 2. Alphanumeric normalized exact match (skip generic banned fragments < 4 chars)
    if len(norm) >= 4:
        for ex in existing_ledgers:
            ex_name = str(ex.get("name") or "").strip()
            ex_norm = normalize_ledger_key(ex_name)
            if ex_norm and ex_norm == norm and ex_name.lower() not in {"bank", "bak", "of i"}:
                return ex

    return None


def validate_gemini_extraction(ai_item: Dict[str, Any], raw_narration: str, deposit: float, withdrawal: float) -> Dict[str, Any]:
    """
    Validates Gemini 2.5 Flash extraction output for a single bank row.
    Strict Priority:
    1. Clear Party Name first (UPI @handle, NEFT/IMPS/RTGS party, Cheque party) — NEVER overridden by memo keywords like /Gst/ or /Painting/.
    2. Clear Cash / Contra (ATM WDL, Cash Dep, Own Bank Transfer), explicit Bank Charges, or Bank Interest (only when NO party transfer exists).
    3. Exact Expense or Name present in the narration (never inventing artificial labels like 'Duties & Taxes' or 'Food & Refreshment Expenses').
    4. If unclear / numeric / only bank+city -> strictly 'Assess'.
    """
    n = clean_narration(raw_narration)
    n_lower = n.lower()
    n_alnum = re.sub(r'[^a-z]', '', n_lower)
    is_dep = float(deposit or 0) > 0

    default_group = "Sundry Debtors" if is_dep else "Sundry Creditors"
    v_type = "Receipt" if is_dep else "Payment"

    # Priority A: Unambiguous ATM / Branch Cash / Contra movement
    if any(k in n_lower for k in [
        "cash wdl", "atm wdl", "atm/spcnl", "atm/sfcnm", "nfs/", "cash withdrawn",
        "micro atm cash dep", "cash dep", "by cash -", "by cash-", "cash deposited"
    ]):
        return {
            "extracted_name": "Cash",
            "is_assess": False,
            "group": "Cash-in-Hand",
            "voucher_type": "Contra",
            "confidence": "High",
            "reason": "ATM / Branch cash movement mapped to Cash-in-Hand."
        }

    # Transfer between own company bank accounts (only when explicit)
    if any(k in n_lower for k in ["trfr from: auto pride", "transfer to ca", "transfer from ca", "cheque transfer to", "to own a/c", "self transfer"]):
        return {
            "extracted_name": "Bank Accounts",
            "is_assess": False,
            "group": "Bank Accounts",
            "voucher_type": "Contra",
            "confidence": "Medium",
            "reason": "Internal bank transfer between own accounts."
        }

    # Check if this row is a person/business transfer (UPI/NEFT/IMPS/RTGS/CLG)
    has_party_rail = ("@" in n) or any(tok in n_lower for tok in ["upi/", "/upi", "neft", "imps", "rtgs", "clg/"])

    # Bank Charges & Bank Interest ONLY when NO external party rail is present
    if not has_party_rail:
        if any(k in n_lower for k in [
            "sms alert", "debit card annual fee", "debit card chg", "card amc", "atmcard amc",
            "nach fail", "insufficient bal", "chq return chg", "cheque return",
            "comm - other misc", "bank charges", "service charges", "folio charges", "min bal chg"
        ]):
            return {
                "extracted_name": "Bank Charges",
                "is_assess": False,
                "group": "Indirect Expenses",
                "voucher_type": "Payment",
                "confidence": "High",
                "reason": "Explicit bank fee or penalty charge."
            }
        if any(k in n_lower for k in [":int.pd:", "int.pd:", "credit interest", "interest credit", "int. paid", "savings interest", "fd interest"]):
            return {
                "extracted_name": "Bank Interest Income",
                "is_assess": False,
                "group": "Indirect Incomes",
                "voucher_type": "Receipt" if is_dep else "Payment",
                "confidence": "High",
                "reason": "Explicit bank interest credit."
            }

    cand = str(ai_item.get("extracted_name") or ai_item.get("party") or ai_item.get("ledger") or "").strip()
    group = str(ai_item.get("group") or "").strip()
    reason = str(ai_item.get("reason") or "").strip()
    conf = str(ai_item.get("confidence") or "Medium").capitalize()
    if conf not in {"High", "Medium", "Low"}:
        conf = "Medium"

    # Normalize Assess / empty / unknown values immediately
    if not cand or cand.lower() in {"assess", "unknown", "na", "n/a", "none", "null", "needs review", "unidentified", "misc", "suspense"}:
        return {
            "extracted_name": "Assess",
            "is_assess": True,
            "group": default_group,
            "voucher_type": v_type,
            "confidence": "Low",
            "reason": reason or "No identifiable party or expense found in narration; marked Assess."
        }

    # Prevent Gemini from artificially turning a party/UPI narration into 'Duties & Taxes' or invented category labels
    invented_generic = {
        "duties & taxes", "food & refreshment expenses", "fuel & conveyance expenses",
        "telephone & internet expenses", "loan repayment", "vehicle running expenses",
        "software subscriptions", "professional & legal fees"
    }
    if cand.lower() in invented_generic:
        cand_in_narr = re.sub(r'[^a-z]', '', cand.lower()) in n_alnum
        if not cand_in_narr:
            det = extract_candidate_party(n)
            if det:
                cand = det[0]
                group = default_group
            else:
                cand = ""

    # Check if Cash / Bank Charges / Bank Interest returned directly by Gemini
    if cand.lower() in {"cash", "bank accounts", "bank charges", "bank interest income", "bank interest"}:
        if cand.lower() == "cash":
            group = "Cash-in-Hand"
            v_type = "Contra"
        elif cand.lower() == "bank accounts":
            group = "Bank Accounts"
            v_type = "Contra"
        elif "interest" in cand.lower():
            group = "Indirect Incomes"
        else:
            group = "Indirect Expenses"
        return {
            "extracted_name": cand,
            "is_assess": False,
            "group": group,
            "voucher_type": v_type,
            "confidence": "High",
            "reason": reason or "Matched cash or bank head."
        }

    # Reject banned words, bank names, city names, pure numbers, or fabricated generic labels
    cand_low = cand.lower()
    if (
        cand_low in BANNED_WORDS
        or cand_low in CITIES
        or cand_low in STOPWORDS
        or re.search(r'\d{4,}', cand)
        or re.match(r'^[\d\s\.\/\-\@\:\*]+$', cand)
        or re.search(r'\b(?:vendor|customer|unknown|upi party|bank party)\b', cand_low)
    ):
        cand = ""

    # Strip banking rail codes/cities accidentally left on name (preserve legitimate business words like India/Auto)
    RAIL_NOISE = {
        "upi", "neft", "rtgs", "imps", "bil", "inft", "bak", "vps", "mmt", "atm", "chg", "int", "ref",
        "axis", "hdfc", "sbi", "icici", "kotak", "andhra", "idbi", "canara", "syndicate", "baroda",
        "federal", "pnb", "yes", "karur", "indusind", "hsbc", "dbs", "ost", "ps", "wdl"
    }
    if cand:
        tokens = [t for t in re.split(r'\s+', cand) if t]
        clean_tokens = [
            t for t in tokens
            if t.lower() not in RAIL_NOISE and t.lower() not in CITIES and not re.match(r'^\d+$', t)
        ]
        cand = " ".join(clean_tokens).strip()
        if len(re.findall(r'[a-zA-Z]', cand)) < 3 or cand.lower() in BANNED_WORDS or cand.lower() in CITIES or cand.lower() in STOPWORDS:
            cand = ""

    # Verify extracted name relates to characters in the narration (prevent hallucination)
    if cand:
        cand_alnum = re.sub(r'[^a-z]', '', cand.lower())
        toks = [re.sub(r'[^a-z]', '', t.lower()) for t in cand.split() if len(re.sub(r'[^a-z]', '', t.lower())) >= 3]
        in_narr = (cand_alnum and cand_alnum in n_alnum) or any(t in n_alnum for t in toks)
        if not in_narr:
            det = extract_candidate_party(n)
            cand = det[0] if det else ""

    if not cand:
        det = extract_candidate_party(n)
        if det:
            cand = det[0]
        else:
            return {
                "extracted_name": "Assess",
                "is_assess": True,
                "group": default_group,
                "voucher_type": v_type,
                "confidence": "Low",
                "reason": "Narration lacks an identifiable party or expense name; marked Assess."
            }

    if group not in ALLOWED_TALLY_GROUPS:
        group = default_group

    if group in {"Sundry Debtors", "Sundry Creditors"}:
        group = default_group

    return {
        "extracted_name": cand[:45],
        "is_assess": False,
        "group": group,
        "voucher_type": v_type,
        "confidence": conf if conf != "Low" else "Medium",
        "reason": reason or "Extracted directly from narration."
    }
