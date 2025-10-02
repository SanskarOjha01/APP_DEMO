"""
API client for Payment Reconciliation Demo desktop application
Handles communication with localhost:5000 Flask server
"""
import requests
from typing import Dict, Any, Optional, List
import logging

class APIClient:
    """Simple API client for localhost Flask server"""
    
    def __init__(self, base_url: str = "http://127.0.0.1:5000"):
        self.base_url = base_url
        self.token = None
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json'
        })
    
    def _get_headers(self) -> Dict[str, str]:
        """Get headers with authentication token"""
        headers = {}
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'
        return headers
    
    def _make_request(self, method: str, endpoint: str, **kwargs) -> requests.Response:
        """Make HTTP request with error handling"""
        url = f"{self.base_url}{endpoint}"
        headers = kwargs.pop('headers', {})
        headers.update(self._get_headers())
        
        try:
            response = self.session.request(method, url, headers=headers, timeout=30, **kwargs)
            return response
        except requests.exceptions.RequestException as e:
            logging.error(f"API request failed: {e}")
            raise
    
    def register(self, email: str, password: str) -> Dict[str, Any]:
        """Register new user"""
        response = self._make_request('POST', '/api/auth/register', json={
            'email': email,
            'password': password
        })
        return response.json(), response.status_code
    
    def login(self, email: str, password: str) -> Dict[str, Any]:
        """Login and store JWT access token"""
        response = self._make_request('POST', '/api/auth/login', json={
            'email': email,
            'password': password
        })
        
        data = response.json()
        if response.status_code == 200 and 'access_token' in data:
            self.token = data['access_token']
            logging.info("Successfully logged in with JWT")
        
        return data, response.status_code
    
    def logout(self) -> Dict[str, Any]:
        """Logout and clear token"""
        response = self._make_request('POST', '/api/auth/logout')
        self.token = None
        return response.json(), response.status_code
    
    def upload_files(self, internal_file_path: str, bank_file_path: str) -> Dict[str, Any]:
        """Upload transaction files"""
        files = {}
        
        try:
            with open(internal_file_path, 'rb') as f:
                files['internal_file'] = f
                with open(bank_file_path, 'rb') as f2:
                    files['bank_file'] = f2
                    
                    response = self._make_request(
                        'POST', 
                        '/api/upload',
                        files=files,
                        headers=self._get_headers()
                    )
            
            return response.json(), response.status_code
            
        except Exception as e:
            logging.error(f"File upload error: {e}")
            return {'error': str(e)}, 500
    
    def run_workflow(self) -> Dict[str, Any]:
        """Run matching workflow"""
        response = self._make_request('POST', '/api/workflow/run')
        return response.json(), response.status_code
    
    def get_transactions(self, transaction_type: str = 'internal', limit: int = 100, offset: int = 0) -> Dict[str, Any]:
        """Get transactions with pagination"""
        params = {
            'type': transaction_type,
            'limit': limit,
            'offset': offset
        }
        response = self._make_request('GET', '/api/transactions', params=params)
        return response.json(), response.status_code
    
    def get_matches(self, status: str = 'auto', limit: int = 100, offset: int = 0, transaction_type: str = None) -> Dict[str, Any]:
        """Get matches with filtering"""
        params = {
            'status': status,
            'limit': limit,
            'offset': offset
        }
        if transaction_type:
            params['type'] = transaction_type
            
        response = self._make_request('GET', '/api/matches', params=params)
        return response.json(), response.status_code
    
    def confirm_match(self, internal_id: str, bank_id: str) -> Dict[str, Any]:
        """Confirm a match"""
        response = self._make_request('POST', '/api/matches/confirm', json={
            'internal_id': internal_id,
            'bank_id': bank_id
        })
        return response.json(), response.status_code
    
    def reject_match(self, match_id: str) -> Dict[str, Any]:
        """Reject a match"""
        response = self._make_request('POST', '/api/matches/reject', json={
            'match_id': match_id
        })
        return response.json(), response.status_code
    
    def get_match_suggestions(self, internal_id: str, limit: int = 5) -> Dict[str, Any]:
        """Get match suggestions for internal transaction"""
        response = self._make_request('GET', f'/api/matches/suggestions/{internal_id}', params={'limit': limit})
        return response.json(), response.status_code
    
    def add_comment(self, entity_type: str, entity_id: str, comment: str) -> Dict[str, Any]:
        """Add comment to transaction or match"""
        response = self._make_request('POST', '/api/comments/add', json={
            'entity_type': entity_type,
            'entity_id': entity_id,
            'comment': comment
        })
        return response.json(), response.status_code
    
    def get_summary(self) -> Dict[str, Any]:
        """Get reconciliation summary"""
        response = self._make_request('GET', '/api/insights/summary')
        return response.json(), response.status_code
    
    def get_reasons(self) -> Dict[str, Any]:
        """Get reason code frequency"""
        response = self._make_request('GET', '/api/insights/reasons')
        return response.json(), response.status_code
    
    def get_aging(self) -> Dict[str, Any]:
        """Get aging analysis"""
        response = self._make_request('GET', '/api/insights/aging')
        return response.json(), response.status_code
    
    def generate_report(self, report_format: str = 'pdf') -> Dict[str, Any]:
        """Generate report"""
        response = self._make_request('GET', '/api/report', params={'format': report_format})
        return response.json(), response.status_code
    
    def health_check(self) -> bool:
        """Check if server is running"""
        try:
            response = self._make_request('GET', '/health')
            return response.status_code == 200
        except:
            return False
