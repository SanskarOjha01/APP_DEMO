"""
Flask routes for Payment Reconciliation Demo
All API routes consolidated for simplicity
"""
import os
import uuid
from datetime import datetime, timedelta
from functools import wraps
from flask import Blueprint, request, jsonify, send_file, render_template_string
from flask_jwt_extended import (
    JWTManager, create_access_token, jwt_required, 
    get_jwt_identity, get_jwt
)
from werkzeug.utils import secure_filename
from bson import ObjectId
import bcrypt
import logging

from db import get_db
from config import Config
from parsing import parse_file
from matching import create_matches, get_unmatched_transactions, confirm_match, reject_match, get_match_suggestions
from reporting import generate_report

# Create blueprint
api_bp = Blueprint('api', __name__)

def write_audit_log(action: str, details: dict = None, user_id: str = None):
    """Write audit log entry"""
    db = get_db()
    audit_log = {
        'timestamp': datetime.utcnow(),
        'action': action,
        'details': details or {},
        'user_id': user_id
    }
    db.audit_logs_s.insert_one(audit_log)

# JWT authentication will be handled by @jwt_required decorator
# No need for custom require_auth decorator

# Authentication routes
@api_bp.route('/auth/register', methods=['POST'])
def register():
    """Register new user"""
    try:
        data = request.get_json()
        
        if not data or not data.get('email') or not data.get('password'):
            return jsonify({'error': 'Email and password required'}), 400
        
        email = data['email'].lower().strip()
        password = data['password']
        
        if len(password) < 6:
            return jsonify({'error': 'Password must be at least 6 characters'}), 400
        
        db = get_db()
        
        # Check if user already exists
        if db.users_s.find_one({'email': email}):
            return jsonify({'error': 'User already exists'}), 409
        
        # Hash password with bcrypt
        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        
        # Create user document
        user_doc = {
            'email': email,
            'password': password_hash,
            'created_at': datetime.utcnow()
        }
        
        result = db.users_s.insert_one(user_doc)
        user_id = str(result.inserted_id)
        
        write_audit_log('user_registered', {'email': email}, user_id)
        
        return jsonify({
            'message': '✅ User registered successfully',
            'user_id': user_id
        }), 201
        
    except Exception as e:
        logging.error(f"Registration error: {e}")
        return jsonify({'error': 'Registration failed'}), 500

@api_bp.route('/auth/login', methods=['POST'])
def login():
    """Login user and return JWT access token"""
    try:
        data = request.get_json()
        
        if not data or not data.get('email') or not data.get('password'):
            return jsonify({'error': 'Email and password required'}), 400
        
        email = data['email'].lower().strip()
        password = data['password']
        
        db = get_db()
        user = db.users_s.find_one({'email': email})
        
        if not user:
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # Check password with bcrypt
        if not bcrypt.checkpw(password.encode('utf-8'), user['password']):
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # Create JWT access token
        access_token = create_access_token(identity=str(user['_id']))
        
        write_audit_log('user_login', {'email': email}, str(user['_id']))
        
        return jsonify({
            'message': '✅ Login successful',
            'access_token': access_token,
            'user_id': str(user['_id'])
        }), 200
        
    except Exception as e:
        logging.error(f"Login error: {e}")
        return jsonify({'error': 'Login failed'}), 500

@api_bp.route('/auth/logout', methods=['POST'])
@jwt_required()
def logout():
    """Logout user (JWT tokens are stateless, so just log the action)"""
    try:
        current_user_id = get_jwt_identity()
        write_audit_log('user_logout', {}, current_user_id)
        
        return jsonify({'message': '✅ Logged out successfully'}), 200
        
    except Exception as e:
        logging.error(f"Logout error: {e}")
        return jsonify({'error': 'Logout failed'}), 500

# Upload and workflow routes
@api_bp.route('/upload', methods=['POST'])
@jwt_required()
def upload_files():
    """Upload and parse transaction files"""
    if 'internal_file' not in request.files or 'bank_file' not in request.files:
        return jsonify({'error': 'Both internal_file and bank_file required'}), 400
    
    internal_file = request.files['internal_file']
    bank_file = request.files['bank_file']
    
    if not internal_file.filename or not bank_file.filename:
        return jsonify({'error': 'Both files must have filenames'}), 400
    
    # Ensure upload directory exists
    Config.ensure_directories()
    
    try:
        # Save files
        internal_filename = secure_filename(f"internal_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{internal_file.filename}")
        bank_filename = secure_filename(f"bank_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{bank_file.filename}")
        
        internal_path = os.path.join(Config.UPLOAD_DIR, internal_filename)
        bank_path = os.path.join(Config.UPLOAD_DIR, bank_filename)
        
        internal_file.save(internal_path)
        bank_file.save(bank_path)
        
        # Parse files
        internal_transactions = parse_file(internal_path, 'internal')
        bank_transactions = parse_file(bank_path, 'bank')
        
        # Insert transactions into database
        db = get_db()
        
        if internal_transactions:
            db.transactions_s.insert_many(internal_transactions)
        if bank_transactions:
            db.transactions_s.insert_many(bank_transactions)
        
        # Log upload
        write_audit_log('files_uploaded', {
            'internal_file': internal_filename,
            'bank_file': bank_filename,
            'internal_count': len(internal_transactions),
            'bank_count': len(bank_transactions)
        }, get_jwt_identity())
        
        return jsonify({
            'message': 'Files uploaded and parsed successfully',
            'parsed_internal': len(internal_transactions),
            'parsed_bank': len(bank_transactions)
        })
        
    except Exception as e:
        logging.error(f"Upload error: {e}")
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500

@api_bp.route('/workflow/run', methods=['POST'])
@jwt_required()
def run_workflow():
    """Run matching workflow on uploaded transactions"""
    try:
        db = get_db()
        
        # Get unmatched transactions
        internal_transactions = list(db.transactions_s.find({'type': 'internal'}))
        bank_transactions = list(db.transactions_s.find({'type': 'bank'}))
        
        if not internal_transactions and not bank_transactions:
            return jsonify({'error': 'No transactions found. Upload files first.'}), 400
        
        # Run matching
        match_results = create_matches(internal_transactions, bank_transactions)
        
        # Log workflow completion
        write_audit_log('workflow_completed', match_results, get_jwt_identity())
        
        return jsonify({
            'message': 'Workflow completed successfully',
            **match_results,
            'parsed_internal': len(internal_transactions),
            'parsed_bank': len(bank_transactions)
        })
        
    except Exception as e:
        logging.error(f"Workflow error: {e}")
        return jsonify({'error': f'Workflow failed: {str(e)}'}), 500

# Browse and review routes
@api_bp.route('/transactions', methods=['GET'])
@jwt_required()
def get_transactions():
    """Get transactions with pagination and filtering"""
    transaction_type = request.args.get('type', 'internal')
    limit = min(int(request.args.get('limit', 100)), 1000)
    offset = int(request.args.get('offset', 0))
    
    if transaction_type not in ['internal', 'bank']:
        return jsonify({'error': 'Invalid transaction type'}), 400
    
    db = get_db()
    
    # Get transactions
    cursor = db.transactions_s.find({'type': transaction_type}).skip(offset).limit(limit)
    transactions = []
    
    for tx in cursor:
        tx['_id'] = str(tx['_id'])
        transactions.append(tx)
    
    # Get total count
    total = db.transactions_s.count_documents({'type': transaction_type})
    
    return jsonify({
        'transactions': transactions,
        'total': total,
        'limit': limit,
        'offset': offset
    })

@api_bp.route('/matches', methods=['GET'])
@jwt_required()
def get_matches():
    """Get matches with filtering"""
    status = request.args.get('status', 'auto')
    limit = min(int(request.args.get('limit', 100)), 1000)
    offset = int(request.args.get('offset', 0))
    
    db = get_db()
    
    if status in ['auto', 'confirmed', 'rejected']:
        # Get matches with specific status
        cursor = db.matches_s.find({'status': status}).skip(offset).limit(limit)
        matches = []
        
        for match in cursor:
            match['_id'] = str(match['_id'])
            match['internal_id'] = str(match['internal_id'])
            match['bank_id'] = str(match['bank_id'])
            matches.append(match)
        
        total = db.matches_s.count_documents({'status': status})
        
    elif status == 'unmatched':
        # Get unmatched transactions
        transaction_type = request.args.get('type', 'internal')
        matches = get_unmatched_transactions(transaction_type, limit, offset)
        
        for match in matches:
            match['_id'] = str(match['_id'])
        
        # Count unmatched
        matched_ids = [match['internal_id' if transaction_type == 'internal' else 'bank_id'] 
                      for match in db.matches_s.find({}, {'internal_id': 1, 'bank_id': 1})]
        total = db.transactions_s.count_documents({
            'type': transaction_type,
            '_id': {'$nin': matched_ids}
        })
    else:
        return jsonify({'error': 'Invalid status'}), 400
    
    return jsonify({
        'matches': matches,
        'total': total,
        'limit': limit,
        'offset': offset
    })

@api_bp.route('/matches/confirm', methods=['POST'])
@jwt_required()
def confirm_match_route():
    """Confirm a match between internal and bank transactions"""
    data = request.get_json()
    
    if not data or not data.get('internal_id') or not data.get('bank_id'):
        return jsonify({'error': 'internal_id and bank_id required'}), 400
    
    success = confirm_match(data['internal_id'], data['bank_id'])
    
    if success:
        write_audit_log('match_confirmed', {
            'internal_id': data['internal_id'],
            'bank_id': data['bank_id']
        }, get_jwt_identity())
        
        return jsonify({'message': 'Match confirmed successfully'})
    else:
        return jsonify({'error': 'Failed to confirm match'}), 500

@api_bp.route('/matches/reject', methods=['POST'])
@jwt_required()
def reject_match_route():
    """Reject a match"""
    data = request.get_json()
    
    if not data or not data.get('match_id'):
        return jsonify({'error': 'match_id required'}), 400
    
    success = reject_match(data['match_id'])
    
    if success:
        write_audit_log('match_rejected', {
            'match_id': data['match_id']
        }, get_jwt_identity())
        
        return jsonify({'message': 'Match rejected successfully'})
    else:
        return jsonify({'error': 'Failed to reject match'}), 500

@api_bp.route('/matches/suggestions/<internal_id>', methods=['GET'])
@jwt_required()
def get_suggestions(internal_id):
    """Get match suggestions for an internal transaction"""
    limit = min(int(request.args.get('limit', 5)), 20)
    
    suggestions = get_match_suggestions(internal_id, limit)
    
    for suggestion in suggestions:
        suggestion['_id'] = str(suggestion['_id'])
    
    return jsonify({'suggestions': suggestions})

@api_bp.route('/comments/add', methods=['POST'])
@jwt_required()
def add_comment():
    """Add comment to transaction or match"""
    data = request.get_json()
    
    if not data or not data.get('entity_type') or not data.get('entity_id') or not data.get('comment'):
        return jsonify({'error': 'entity_type, entity_id, and comment required'}), 400
    
    entity_type = data['entity_type']
    entity_id = data['entity_id']
    comment = data['comment'].strip()
    
    if entity_type not in ['internal', 'bank', 'match']:
        return jsonify({'error': 'Invalid entity_type'}), 400
    
    try:
        db = get_db()
        
        if entity_type in ['internal', 'bank']:
            # Add comment to transaction
            result = db.transactions_s.update_one(
                {'_id': ObjectId(entity_id), 'type': entity_type},
                {'$push': {'comments': {
                    'text': comment,
                    'user_id': get_jwt_identity(),
                    'timestamp': datetime.utcnow()
                }}}
            )
        else:
            # Add comment to match
            result = db.matches_s.update_one(
                {'_id': ObjectId(entity_id)},
                {'$push': {'comments': {
                    'text': comment,
                    'user_id': get_jwt_identity(),
                    'timestamp': datetime.utcnow()
                }}}
            )
        
        if result.matched_count > 0:
            write_audit_log('comment_added', {
                'entity_type': entity_type,
                'entity_id': entity_id,
                'comment': comment
            }, get_jwt_identity())
            
            return jsonify({'message': 'Comment added successfully'})
        else:
            return jsonify({'error': 'Entity not found'}), 404
            
    except Exception as e:
        logging.error(f"Comment error: {e}")
        return jsonify({'error': 'Failed to add comment'}), 500

# Insights and reporting routes
@api_bp.route('/insights/summary', methods=['GET'])
@jwt_required()
def get_summary():
    """Get reconciliation summary"""
    db = get_db()
    
    # Count queries
    total_internal = db.transactions_s.count_documents({'type': 'internal'})
    total_bank = db.transactions_s.count_documents({'type': 'bank'})
    matched_count = db.matches_s.count_documents({'status': {'$in': ['auto', 'confirmed']}})
    
    # Amount aggregations
    internal_pipeline = [
        {'$match': {'type': 'internal'}},
        {'$group': {'_id': None, 'total': {'$sum': '$amount'}}}
    ]
    internal_result = list(db.transactions_s.aggregate(internal_pipeline))
    internal_amount = internal_result[0]['total'] if internal_result else 0
    
    bank_pipeline = [
        {'$match': {'type': 'bank'}},
        {'$group': {'_id': None, 'total': {'$sum': '$amount'}}}
    ]
    bank_result = list(db.transactions_s.aggregate(bank_pipeline))
    bank_amount = bank_result[0]['total'] if bank_result else 0
    
    return jsonify({
        'total_internal': total_internal,
        'total_bank': total_bank,
        'matched_count': matched_count,
        'unmatched_internal': total_internal - matched_count,
        'unmatched_bank': total_bank - matched_count,
        'internal_amount': internal_amount,
        'bank_amount': bank_amount,
        'match_rate': (matched_count / max(total_internal, 1)) * 100
    })

@api_bp.route('/insights/reasons', methods=['GET'])
@jwt_required()
def get_reasons():
    """Get frequency of reason codes"""
    db = get_db()
    
    pipeline = [
        {'$unwind': '$reason_codes'},
        {'$group': {'_id': '$reason_codes', 'count': {'$sum': 1}}},
        {'$sort': {'count': -1}}
    ]
    
    results = list(db.matches_s.aggregate(pipeline))
    reasons = [{'reason': r['_id'], 'count': r['count']} for r in results]
    
    return jsonify({'reasons': reasons})

@api_bp.route('/insights/aging', methods=['GET'])
@jwt_required()
def get_aging():
    """Get aging analysis of unmatched internal transactions"""
    db = get_db()
    
    # Get matched internal IDs
    matched_ids = [match['internal_id'] for match in db.matches_s.find({}, {'internal_id': 1})]
    
    # Get unmatched internal transactions
    unmatched = list(db.transactions_s.find({
        'type': 'internal',
        '_id': {'$nin': matched_ids}
    }, {'date': 1, 'amount': 1}))
    
    # Calculate aging buckets
    today = datetime.now().date()
    buckets = {
        '0-3 days': {'count': 0, 'amount': 0},
        '4-7 days': {'count': 0, 'amount': 0},
        '8-30 days': {'count': 0, 'amount': 0},
        '31+ days': {'count': 0, 'amount': 0}
    }
    
    for tx in unmatched:
        tx_date = datetime.strptime(tx['date'], '%Y-%m-%d').date()
        days_old = (today - tx_date).days
        
        if days_old <= 3:
            bucket = '0-3 days'
        elif days_old <= 7:
            bucket = '4-7 days'
        elif days_old <= 30:
            bucket = '8-30 days'
        else:
            bucket = '31+ days'
        
        buckets[bucket]['count'] += 1
        buckets[bucket]['amount'] += tx['amount']
    
    return jsonify({'aging_buckets': buckets})

@api_bp.route('/report', methods=['GET'])
@jwt_required()
def generate_report_route():
    """Generate reconciliation report"""
    report_format = request.args.get('format', 'pdf').lower()
    
    if report_format not in ['pdf', 'xlsx']:
        return jsonify({'error': 'Invalid format. Use pdf or xlsx'}), 400
    
    try:
        result = generate_report(report_format)
        
        write_audit_log('report_generated', {
            'format': report_format,
            'run_id': result['run_id']
        }, get_jwt_identity())
        
        return jsonify(result)
        
    except Exception as e:
        logging.error(f"Report generation error: {e}")
        return jsonify({'error': f'Report generation failed: {str(e)}'}), 500

@api_bp.route('/report/download/<run_id>', methods=['GET'])
@jwt_required()
def download_report(run_id):
    """Download generated report"""
    report_format = request.args.get('format', 'pdf').lower()
    
    # Find report file
    import glob
    pattern = os.path.join(Config.REPORT_DIR, f"*{run_id.split('-')[0]}*.{report_format}")
    files = glob.glob(pattern)
    
    if not files:
        return jsonify({'error': 'Report not found'}), 404
    
    file_path = files[0]
    
    return send_file(
        file_path,
        as_attachment=True,
        download_name=f"reconciliation_report_{run_id}.{report_format}"
    )

# UI route for report details
@api_bp.route('/ui/report-details', methods=['GET'])
def report_details():
    """Simple HTML page for report details"""
    run_id = request.args.get('run_id', 'unknown')
    
    # Get latest summary data
    db = get_db()
    
    total_internal = db.transactions_s.count_documents({'type': 'internal'})
    total_bank = db.transactions_s.count_documents({'type': 'bank'})
    matched_count = db.matches_s.count_documents({'status': {'$in': ['auto', 'confirmed']}})
    
    html_template = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Payment Reconciliation - Report Details</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; background-color: #f5f5f5; }
            .container { max-width: 800px; margin: 0 auto; background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
            h1 { color: #333; border-bottom: 2px solid #007acc; padding-bottom: 10px; }
            .summary { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin: 20px 0; }
            .metric { background: #f8f9fa; padding: 15px; border-radius: 5px; text-align: center; }
            .metric h3 { margin: 0 0 10px 0; color: #666; font-size: 14px; }
            .metric .value { font-size: 24px; font-weight: bold; color: #007acc; }
            .footer { margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee; color: #666; font-size: 12px; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Payment Reconciliation Dashboard</h1>
            <p><strong>Run ID:</strong> {{ run_id }}</p>
            <p><strong>Generated:</strong> {{ timestamp }}</p>
            
            <div class="summary">
                <div class="metric">
                    <h3>Total Internal</h3>
                    <div class="value">{{ total_internal }}</div>
                </div>
                <div class="metric">
                    <h3>Total Bank</h3>
                    <div class="value">{{ total_bank }}</div>
                </div>
                <div class="metric">
                    <h3>Matched</h3>
                    <div class="value">{{ matched_count }}</div>
                </div>
                <div class="metric">
                    <h3>Match Rate</h3>
                    <div class="value">{{ match_rate }}%</div>
                </div>
            </div>
            
            <div class="footer">
                <p>Payment Reconciliation Demo - Generated from localhost:5000</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    match_rate = round((matched_count / max(total_internal, 1)) * 100, 1)
    
    return render_template_string(
        html_template,
        run_id=run_id,
        timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        total_internal=total_internal,
        total_bank=total_bank,
        matched_count=matched_count,
        match_rate=match_rate
    )
