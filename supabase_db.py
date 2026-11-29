# -*- coding: utf-8 -*-
"""
Tally Automation: Supabase Database Client & Activity Logger
Implements Section 2 of Ozil Build Guide.
"""

import os
import json
import urllib.request
import urllib.error
from typing import Dict, Any, List, Optional

# Supabase URL & Anon Key (Can be overridden by Render environment variables)
SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://vzzedjamwtsjuyhyuguu.supabase.co").rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InZ6emVkamFtd3RzanV5aHl1Z3V1Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODI3MjUwMDYsImV4cCI6MjA5ODMwMTAwNn0.n0wpCnJTuL6_S09hY8Y7p4hbFd3HasNIZ5uO1TKbRCQ")

def call_supabase_rpc(function_name: str, payload: Dict[str, Any], timeout: float = 8.0) -> Optional[Any]:
    """
    Invokes a PostgreSQL stored procedure on Supabase with SECURITY DEFINER.
    Returns parsed response or None on failure.
    """
    if not SUPABASE_URL or not SUPABASE_KEY:
        return None
    url = f"{SUPABASE_URL}/rest/v1/rpc/{function_name}"
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "User-Agent": "TallyAutomation-Backend/2.0"
    }
    try:
        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data_bytes, headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status in (200, 201):
                return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        # Graceful non-blocking error handling
        print(f"[Supabase Notice] {function_name} error: {e}")
        return None
    return None


def record_activity(action: str, affected_record: str = "", old_val: str = "", new_val: str = "", result: str = "success", company_name: str = "TallyPrime") -> bool:
    """
    Records an entry in Supabase activity_log.
    """
    res = call_supabase_rpc("fn_record_activity", {
        "p_company_name": company_name or "TallyPrime",
        "p_action": action,
        "p_affected_record": affected_record[:100],
        "p_old_value": str(old_val)[:100],
        "p_new_value": str(new_val)[:100],
        "p_result": result[:50]
    })
    return bool(res and res.get("success"))


def sync_statement_to_supabase(file_name: str, bank_ledger: str, row_count: int, op_bal: float, cl_bal: float, txns: List[Dict[str, Any]], company_name: str = "TallyPrime") -> bool:
    """
    Saves or updates statement and transactions in Supabase.
    """
    payload_txns = []
    for t in txns:
        payload_txns.append({
            "row_no": t.get("row_no") or t.get("id"),
            "date": str(t.get("date") or ""),
            "raw_narration": str(t.get("narration") or ""),
            "deposit": float(t.get("deposit") or 0),
            "withdrawal": float(t.get("withdrawal") or 0),
            "balance": float(t.get("balance") or 0),
            "assigned_ledger": str(t.get("assigned_ledger") or ""),
            "status": str(t.get("send_status") or "unassigned")
        })

    res = call_supabase_rpc("fn_sync_statement", {
        "p_company_name": company_name or "TallyPrime",
        "p_file_name": file_name,
        "p_bank_ledger": bank_ledger,
        "p_row_count": row_count,
        "p_opening_balance": op_bal,
        "p_closing_balance": cl_bal,
        "p_transactions": payload_txns
    }, timeout=15.0)

    return bool(res and res.get("success"))


def get_party_memory_from_supabase(company_name: str = "TallyPrime") -> List[Dict[str, Any]]:
    """
    Retrieves approved learned parties for this company from Supabase.
    """
    res = call_supabase_rpc("fn_get_party_memory", {
        "p_company_name": company_name or "TallyPrime"
    })
    if isinstance(res, list):
        return res
    return []


def save_party_memory_to_supabase(identifier: str, approved_party: str, approved_ledger: str, approved_group: str, company_name: str = "TallyPrime") -> bool:
    """
    Stores an approved party/ledger mapping in Supabase party_memory.
    """
    res = call_supabase_rpc("fn_save_party_memory", {
        "p_company_name": company_name or "TallyPrime",
        "p_identifier": identifier,
        "p_approved_party": approved_party,
        "p_approved_ledger": approved_ledger,
        "p_approved_group": approved_group
    })
    return bool(res and res.get("success"))


def record_correction_to_supabase(old_answer: str, corrected_answer: str, narration: str, company_name: str = "TallyPrime") -> bool:
    """
    Records a user correction in Supabase corrections table.
    """
    res = call_supabase_rpc("fn_record_correction", {
        "p_company_name": company_name or "TallyPrime",
        "p_old_answer": old_answer,
        "p_corrected_answer": corrected_answer,
        "p_narration": narration
    })
    return bool(res and res.get("success"))


def record_posting_to_supabase(voucher_id: str, tally_response: str, status: str, company_name: str = "TallyPrime") -> bool:
    """
    Records a voucher dispatch in Supabase posting_log.
    """
    res = call_supabase_rpc("fn_record_posting_log", {
        "p_company_name": company_name or "TallyPrime",
        "p_voucher_id": voucher_id,
        "p_tally_response": tally_response[:300],
        "p_status": status
    })
    return bool(res and res.get("success"))
