"""
CSV/XLSX parsing functions for Payment Reconciliation Demo
Handles file parsing and data normalization
"""
import pandas as pd
import re
from datetime import datetime
from typing import List, Dict, Any
import logging

def normalize_reference(reference: str) -> str:
    """
    Normalize reference string for matching
    - Convert to lowercase
    - Remove non-alphanumeric characters
    - Condense multiple spaces to single space
    - Strip whitespace
    """
    if not reference:
        return ""
    
    # Convert to lowercase
    normalized = reference.lower()
    
    # Remove non-alphanumeric characters except spaces
    normalized = re.sub(r'[^a-z0-9\s]', '', normalized)
    
    # Condense multiple spaces to single space
    normalized = re.sub(r'\s+', ' ', normalized)
    
    # Strip whitespace
    normalized = normalized.strip()
    
    return normalized

def parse_date(date_str: str) -> str:
    """
    Parse date string to ISO format (YYYY-MM-DD)
    Handles common date formats
    """
    if not date_str:
        raise ValueError("Empty date string")
    
    # Common date formats to try
    formats = [
        '%Y-%m-%d',    # 2023-12-31
        '%d/%m/%Y',    # 31/12/2023
        '%m/%d/%Y',    # 12/31/2023
        '%d-%m-%Y',    # 31-12-2023
        '%m-%d-%Y',    # 12-31-2023
        '%Y/%m/%d',    # 2023/12/31
        '%d.%m.%Y',    # 31.12.2023
        '%Y%m%d',      # 20231231
    ]
    
    for fmt in formats:
        try:
            dt = datetime.strptime(str(date_str).strip(), fmt)
            return dt.strftime('%Y-%m-%d')
        except ValueError:
            continue
    
    raise ValueError(f"Unable to parse date: {date_str}")

def parse_amount(amount_str: str) -> float:
    """
    Parse amount string to float
    Handles common currency formats
    """
    if not amount_str:
        return 0.0
    
    # Convert to string and clean
    amount_str = str(amount_str).strip()
    
    # Remove currency symbols and commas
    amount_str = re.sub(r'[£$€,]', '', amount_str)
    
    # Handle parentheses as negative (accounting format)
    if amount_str.startswith('(') and amount_str.endswith(')'):
        amount_str = '-' + amount_str[1:-1]
    
    try:
        return float(amount_str)
    except ValueError:
        raise ValueError(f"Unable to parse amount: {amount_str}")

def parse_csv_file(file_path: str, transaction_type: str) -> List[Dict[str, Any]]:
    """
    Parse CSV file and return list of transaction dictionaries
    
    Args:
        file_path: Path to CSV file
        transaction_type: 'internal' or 'bank'
    
    Returns:
        List of transaction dictionaries
    """
    try:
        # Read CSV file
        df = pd.read_csv(file_path)
        
        # Expected columns (flexible mapping)
        column_mapping = _get_column_mapping(df.columns.tolist(), transaction_type)
        
        transactions = []
        
        for index, row in df.iterrows():
            try:
                # Extract and normalize data
                date_raw = row[column_mapping['date']]
                amount_raw = row[column_mapping['amount']]
                reference_raw = row[column_mapping['reference']]
                
                # Parse and validate
                date_iso = parse_date(date_raw)
                amount = parse_amount(amount_raw)
                reference = str(reference_raw) if pd.notna(reference_raw) else ""
                reference_norm = normalize_reference(reference)
                
                # Create transaction document
                transaction = {
                    'type': transaction_type,
                    'date': date_iso,
                    'amount': amount,
                    'reference': reference,
                    'reference_norm': reference_norm,
                    'comments': []
                }
                
                # Add transaction_id if available (usually for bank statements)
                if 'transaction_id' in column_mapping and pd.notna(row[column_mapping['transaction_id']]):
                    transaction['transaction_id'] = str(row[column_mapping['transaction_id']])
                
                transactions.append(transaction)
                
            except Exception as e:
                logging.warning(f"Skipping row {index + 1} due to error: {e}")
                continue
        
        logging.info(f"Parsed {len(transactions)} transactions from {file_path}")
        return transactions
        
    except Exception as e:
        logging.error(f"Error parsing CSV file {file_path}: {e}")
        raise

def parse_xlsx_file(file_path: str, transaction_type: str) -> List[Dict[str, Any]]:
    """
    Parse XLSX file and return list of transaction dictionaries
    
    Args:
        file_path: Path to XLSX file
        transaction_type: 'internal' or 'bank'
    
    Returns:
        List of transaction dictionaries
    """
    try:
        # Read XLSX file (first sheet)
        df = pd.read_excel(file_path, sheet_name=0)
        
        # Expected columns (flexible mapping)
        column_mapping = _get_column_mapping(df.columns.tolist(), transaction_type)
        
        transactions = []
        
        for index, row in df.iterrows():
            try:
                # Extract and normalize data
                date_raw = row[column_mapping['date']]
                amount_raw = row[column_mapping['amount']]
                reference_raw = row[column_mapping['reference']]
                
                # Parse and validate
                date_iso = parse_date(date_raw)
                amount = parse_amount(amount_raw)
                reference = str(reference_raw) if pd.notna(reference_raw) else ""
                reference_norm = normalize_reference(reference)
                
                # Create transaction document
                transaction = {
                    'type': transaction_type,
                    'date': date_iso,
                    'amount': amount,
                    'reference': reference,
                    'reference_norm': reference_norm,
                    'comments': []
                }
                
                # Add transaction_id if available (usually for bank statements)
                if 'transaction_id' in column_mapping and pd.notna(row[column_mapping['transaction_id']]):
                    transaction['transaction_id'] = str(row[column_mapping['transaction_id']])
                
                transactions.append(transaction)
                
            except Exception as e:
                logging.warning(f"Skipping row {index + 1} due to error: {e}")
                continue
        
        logging.info(f"Parsed {len(transactions)} transactions from {file_path}")
        return transactions
        
    except Exception as e:
        logging.error(f"Error parsing XLSX file {file_path}: {e}")
        raise

def _get_column_mapping(columns: List[str], transaction_type: str) -> Dict[str, str]:
    """
    Map CSV/XLSX columns to expected field names
    Uses fuzzy matching for common column name variations
    """
    columns_lower = [col.lower() for col in columns]
    mapping = {}
    
    # Date field mapping
    date_candidates = ['date', 'transaction_date', 'trans_date', 'value_date', 'posting_date']
    mapping['date'] = _find_best_match(date_candidates, columns, columns_lower)
    
    # Amount field mapping
    amount_candidates = ['amount', 'value', 'transaction_amount', 'trans_amount', 'debit', 'credit']
    mapping['amount'] = _find_best_match(amount_candidates, columns, columns_lower)
    
    # Reference field mapping
    reference_candidates = ['reference', 'description', 'narrative', 'memo', 'details', 'transaction_reference']
    mapping['reference'] = _find_best_match(reference_candidates, columns, columns_lower)
    
    # Transaction ID (optional, mainly for bank statements)
    id_candidates = ['transaction_id', 'trans_id', 'id', 'reference_number', 'ref_no']
    try:
        mapping['transaction_id'] = _find_best_match(id_candidates, columns, columns_lower)
    except ValueError:
        # Transaction ID is optional
        pass
    
    return mapping

def _find_best_match(candidates: List[str], columns: List[str], columns_lower: List[str]) -> str:
    """Find the best matching column name from candidates"""
    for candidate in candidates:
        if candidate in columns_lower:
            # Return original case column name
            index = columns_lower.index(candidate)
            return columns[index]
    
    # If no exact match, try partial matching
    for candidate in candidates:
        for i, col_lower in enumerate(columns_lower):
            if candidate in col_lower or col_lower in candidate:
                return columns[i]
    
    raise ValueError(f"No matching column found for candidates: {candidates}")

def parse_file(file_path: str, transaction_type: str) -> List[Dict[str, Any]]:
    """
    Parse file based on extension (CSV or XLSX)
    
    Args:
        file_path: Path to file
        transaction_type: 'internal' or 'bank'
    
    Returns:
        List of transaction dictionaries
    """
    if file_path.lower().endswith('.csv'):
        return parse_csv_file(file_path, transaction_type)
    elif file_path.lower().endswith(('.xlsx', '.xls')):
        return parse_xlsx_file(file_path, transaction_type)
    else:
        raise ValueError(f"Unsupported file format: {file_path}")
