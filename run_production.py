# Production deployment configuration
# Use this file for production deployment

import os
from dotenv import load_dotenv

# Load production environment
load_dotenv('.env.production')

# Import and configure the app
from app import app

# Production settings
app.config['DEBUG'] = False
app.config['TESTING'] = False
app.config['ENV'] = 'production'

if __name__ == '__main__':
    debug_mode = os.getenv('DEBUG', 'False').lower() == 'true'
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 5000))
    
    print(f"Starting DrillMaster in production mode on {host}:{port}")
    app.run(debug=debug_mode, host=host, port=port)
