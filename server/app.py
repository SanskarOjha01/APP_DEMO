"""
Main Flask application for Payment Reconciliation Demo
Entry point for the server running on 127.0.0.1:5000
"""
import logging
from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager

from config import Config
from routes import api_bp
from db import close_connection

def create_app():
    """Create and configure Flask application"""
    app = Flask(__name__)
    
    # Load configuration
    app.config['SECRET_KEY'] = Config.SECRET_KEY
    app.config['JWT_SECRET_KEY'] = Config.JWT_SECRET_KEY
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = Config.JWT_ACCESS_TOKEN_EXPIRES
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
    
    # Initialize JWT
    jwt = JWTManager(app)
    
    # Enable CORS for desktop client
    CORS(app, origins=['http://127.0.0.1:*', 'http://localhost:*'])
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Register blueprints
    app.register_blueprint(api_bp, url_prefix='/api')
    
    # Add UI routes directly to app
    from routes import report_details
    app.add_url_rule('/ui/report-details', 'report_details', report_details, methods=['GET'])
    
    # Health check endpoint
    @app.route('/health')
    def health_check():
        return {'status': 'healthy', 'service': 'payment-reconciliation'}
    
    # Root endpoint
    @app.route('/')
    def root():
        return {
            'service': 'Payment Reconciliation Demo',
            'version': '1.0.0',
            'endpoints': {
                'auth': '/api/auth/*',
                'upload': '/api/upload',
                'workflow': '/api/workflow/*',
                'transactions': '/api/transactions',
                'matches': '/api/matches',
                'insights': '/api/insights/*',
                'reports': '/api/report',
                'ui': '/ui/*',
                'health': '/health'
            }
        }
    
    # Ensure directories exist
    Config.ensure_directories()
    
    # Cleanup on shutdown
    @app.teardown_appcontext
    def cleanup(error):
        if error:
            logging.error(f"Application error: {error}")
    
    return app

def main():
    """Main entry point"""
    app = create_app()
    
    try:
        logging.info(f"Starting Payment Reconciliation Demo on {Config.HOST}:{Config.PORT}")
        app.run(
            host=Config.HOST,
            port=Config.PORT,
            debug=Config.DEBUG,
            threaded=True
        )
    except KeyboardInterrupt:
        logging.info("Server shutdown requested")
    finally:
        close_connection()
        logging.info("Server stopped")

if __name__ == '__main__':
    main()
