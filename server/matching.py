"""
Deterministic matching and normalization helpers for Payment Reconciliation Demo
Implements simple but effective matching algorithm
"""
from typing import List, Dict, Any, Tuple
from datetime import datetime
import logging
from db import get_db

def create_matches(internal_transactions: List[Dict], bank_transactions: List[Dict]) -> Dict[str, int]:
    """
    Create matches between internal and bank transactions using deterministic algorithm
    
    Args:
        internal_transactions: List of internal transaction documents
        bank_transactions: List of bank transaction documents
    
    Returns:
        Dictionary with match counts: {
            'auto_matched': int,
            'unmatched_internal': int,
            'unmatched_bank': int
        }
    """
    db = get_db()
    matches_collection = db.matches_s
    
    # Create lookup dictionary for bank transactions
    # Key: (date, amount, reference_norm)
    bank_lookup = {}
    bank_used = set()  # Track used bank transaction IDs
    
    for bank_tx in bank_transactions:
        key = (bank_tx['date'], bank_tx['amount'], bank_tx['reference_norm'])
        if key not in bank_lookup:
            bank_lookup[key] = []
        bank_lookup[key].append(bank_tx)
    
    # Sort internal transactions for consistent processing
    internal_sorted = sorted(internal_transactions, key=lambda x: (x['date'], x['amount'], x['reference_norm']))
    
    matches_created = 0
    
    # Process each internal transaction
    for internal_tx in internal_sorted:
        key = (internal_tx['date'], internal_tx['amount'], internal_tx['reference_norm'])
        
        # Find matching bank transaction that hasn't been used
        bank_match = None
        if key in bank_lookup:
            for bank_tx in bank_lookup[key]:
                if bank_tx['_id'] not in bank_used:
                    bank_match = bank_tx
                    bank_used.add(bank_tx['_id'])
                    break
        
        # Create match if found
        if bank_match:
            match_doc = {
                'internal_id': internal_tx['_id'],
                'bank_id': bank_match['_id'],
                'date': internal_tx['date'],
                'amount': internal_tx['amount'],
                'reference_norm': internal_tx['reference_norm'],
                'status': 'auto',
                'score': 1.0,
                'reason_codes': ['exact_tuple'],
                'created_at': datetime.utcnow(),
                'updated_at': datetime.utcnow()
            }
            
            matches_collection.insert_one(match_doc)
            matches_created += 1
    
    # Calculate unmatched counts
    total_internal = len(internal_transactions)
    total_bank = len(bank_transactions)
    unmatched_internal = total_internal - matches_created
    unmatched_bank = total_bank - len(bank_used)
    
    logging.info(f"Created {matches_created} automatic matches")
    logging.info(f"Unmatched internal: {unmatched_internal}, Unmatched bank: {unmatched_bank}")
    
    return {
        'auto_matched': matches_created,
        'unmatched_internal': unmatched_internal,
        'unmatched_bank': unmatched_bank
    }

def get_unmatched_transactions(transaction_type: str, limit: int = 100, offset: int = 0) -> List[Dict]:
    """
    Get unmatched transactions of specified type
    
    Args:
        transaction_type: 'internal' or 'bank'
        limit: Maximum number of results
        offset: Number of results to skip
    
    Returns:
        List of unmatched transaction documents
    """
    db = get_db()
    transactions_collection = db.transactions_s
    matches_collection = db.matches_s
    
    # Get all matched transaction IDs for the specified type
    field_name = 'internal_id' if transaction_type == 'internal' else 'bank_id'
    matched_ids = [match[field_name] for match in matches_collection.find({}, {field_name: 1})]
    
    # Find transactions not in the matched list
    query = {
        'type': transaction_type,
        '_id': {'$nin': matched_ids}
    }
    
    cursor = transactions_collection.find(query).skip(offset).limit(limit)
    return list(cursor)

def confirm_match(internal_id: str, bank_id: str) -> bool:
    """
    Confirm a match between internal and bank transactions
    Creates or updates match with 'confirmed' status
    
    Args:
        internal_id: Internal transaction ObjectId as string
        bank_id: Bank transaction ObjectId as string
    
    Returns:
        True if successful, False otherwise
    """
    from bson import ObjectId
    
    db = get_db()
    matches_collection = db.matches_s
    transactions_collection = db.transactions_s
    
    try:
        internal_oid = ObjectId(internal_id)
        bank_oid = ObjectId(bank_id)
        
        # Verify both transactions exist
        internal_tx = transactions_collection.find_one({'_id': internal_oid, 'type': 'internal'})
        bank_tx = transactions_collection.find_one({'_id': bank_oid, 'type': 'bank'})
        
        if not internal_tx or not bank_tx:
            logging.error(f"Transaction not found: internal={internal_id}, bank={bank_id}")
            return False
        
        # Check if match already exists
        existing_match = matches_collection.find_one({
            '$or': [
                {'internal_id': internal_oid},
                {'bank_id': bank_oid}
            ]
        })
        
        if existing_match:
            # Update existing match
            matches_collection.update_one(
                {'_id': existing_match['_id']},
                {
                    '$set': {
                        'internal_id': internal_oid,
                        'bank_id': bank_oid,
                        'status': 'confirmed',
                        'updated_at': datetime.utcnow()
                    },
                    '$addToSet': {'reason_codes': 'manual_confirm'}
                }
            )
        else:
            # Create new match
            match_doc = {
                'internal_id': internal_oid,
                'bank_id': bank_oid,
                'date': internal_tx['date'],
                'amount': internal_tx['amount'],
                'reference_norm': internal_tx['reference_norm'],
                'status': 'confirmed',
                'score': 1.0,
                'reason_codes': ['manual_confirm'],
                'created_at': datetime.utcnow(),
                'updated_at': datetime.utcnow()
            }
            matches_collection.insert_one(match_doc)
        
        logging.info(f"Confirmed match: internal={internal_id}, bank={bank_id}")
        return True
        
    except Exception as e:
        logging.error(f"Error confirming match: {e}")
        return False

def reject_match(match_id: str) -> bool:
    """
    Reject an existing match
    
    Args:
        match_id: Match ObjectId as string
    
    Returns:
        True if successful, False otherwise
    """
    from bson import ObjectId
    
    db = get_db()
    matches_collection = db.matches_s
    
    try:
        match_oid = ObjectId(match_id)
        
        result = matches_collection.update_one(
            {'_id': match_oid},
            {
                '$set': {
                    'status': 'rejected',
                    'updated_at': datetime.utcnow()
                }
            }
        )
        
        if result.matched_count > 0:
            logging.info(f"Rejected match: {match_id}")
            return True
        else:
            logging.error(f"Match not found: {match_id}")
            return False
            
    except Exception as e:
        logging.error(f"Error rejecting match: {e}")
        return False

def get_match_suggestions(internal_id: str, limit: int = 5) -> List[Dict]:
    """
    Get potential bank transaction matches for an internal transaction
    
    Args:
        internal_id: Internal transaction ObjectId as string
        limit: Maximum number of suggestions
    
    Returns:
        List of potential bank transaction matches with similarity scores
    """
    from bson import ObjectId
    
    db = get_db()
    transactions_collection = db.transactions_s
    matches_collection = db.matches_s
    
    try:
        internal_oid = ObjectId(internal_id)
        internal_tx = transactions_collection.find_one({'_id': internal_oid, 'type': 'internal'})
        
        if not internal_tx:
            return []
        
        # Get already matched bank transaction IDs
        matched_bank_ids = [match['bank_id'] for match in matches_collection.find({}, {'bank_id': 1})]
        
        # Find similar bank transactions
        suggestions = []
        
        # Exact match candidates (same date, amount, reference_norm)
        exact_candidates = transactions_collection.find({
            'type': 'bank',
            '_id': {'$nin': matched_bank_ids},
            'date': internal_tx['date'],
            'amount': internal_tx['amount'],
            'reference_norm': internal_tx['reference_norm']
        }).limit(limit)
        
        for candidate in exact_candidates:
            candidate['similarity_score'] = 1.0
            candidate['match_reasons'] = ['exact_match']
            suggestions.append(candidate)
        
        # If we need more suggestions, look for partial matches
        if len(suggestions) < limit:
            remaining = limit - len(suggestions)
            
            # Same date and amount
            partial_candidates = transactions_collection.find({
                'type': 'bank',
                '_id': {'$nin': matched_bank_ids + [s['_id'] for s in suggestions]},
                'date': internal_tx['date'],
                'amount': internal_tx['amount']
            }).limit(remaining)
            
            for candidate in partial_candidates:
                candidate['similarity_score'] = 0.8
                candidate['match_reasons'] = ['same_date_amount']
                suggestions.append(candidate)
        
        return suggestions[:limit]
        
    except Exception as e:
        logging.error(f"Error getting match suggestions: {e}")
        return []
