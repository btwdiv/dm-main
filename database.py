from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
import os
from dotenv import load_dotenv
import logging

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Database:
    client = None
    db = None
    
    @classmethod
    def connect(cls):
        """Connect to MongoDB database"""
        try:
            mongo_uri = os.getenv('mongo_uri') or os.getenv('MONGO_URI') or 'mongodb://localhost:27017'
            db_name = os.getenv('db_name') or os.getenv('DB_NAME') or 'drillmaster_db'

            # Serverless environments (like Vercel) can have cold-start + network jitter.
            # Use slightly higher defaults for Atlas unless explicitly overridden.
            is_vercel = bool(os.getenv("VERCEL"))
            is_atlas = "mongodb+srv://" in mongo_uri
            default_timeout_ms = "10000" if (is_vercel or is_atlas) else "2000"

            server_selection_timeout_ms = int(os.getenv('MONGO_SERVER_SELECTION_TIMEOUT_MS', default_timeout_ms))
            connect_timeout_ms = int(os.getenv('MONGO_CONNECT_TIMEOUT_MS', default_timeout_ms))
            socket_timeout_ms = int(os.getenv('MONGO_SOCKET_TIMEOUT_MS', default_timeout_ms))
            
            # Production SSL/TLS configuration for MongoDB Atlas
            cls.client = MongoClient(mongo_uri, 
                                   serverSelectionTimeoutMS=server_selection_timeout_ms,
                                   connectTimeoutMS=connect_timeout_ms,
                                   socketTimeoutMS=socket_timeout_ms,
                                   retryWrites=True,
                                   w='majority')
            
            cls.client.server_info()  # Force connection to check if server is running
            cls.db = cls.client[db_name]
            
            
            # Test the connection with a simple ping
            cls.db.command('ping')
            
            # Create indexes for better performance
            cls.create_indexes()
            
            logger.info(f"Successfully connected to MongoDB Atlas database: {db_name}")
            return cls.db
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"Failed to connect to MongoDB Atlas: {e}")
            print(f"[ERROR] Failed to connect to MongoDB Atlas: {e}")
            print("Please check:")
            print("1. Your IP address is whitelisted in MongoDB Atlas")
            print("2. Your username and password are correct")
            print("3. Network connectivity is working")
            print("4. SSL/TLS settings are correct")
            return None
        except Exception as e:
            logger.error(f"Unexpected error connecting to MongoDB: {e}")
            print(f"[ERROR] Unexpected error: {e}")
            return None
    
    @classmethod
    def get_db(cls):
        """Get database connection"""
        if cls.db is None:
            cls.connect()
        return cls.db
    
    @classmethod
    def create_indexes(cls):
        """Create indexes for efficient queries"""
        if cls.db is None:
            return
        
        try:
            # Users collection indexes
            cls.db.users.create_index("email", unique=True)
            cls.db.users.create_index("username", unique=True)
            
            # Training sessions indexes
            cls.db.trainings.create_index([("date", 1), ("time", 1)])
            cls.db.trainings.create_index("trainer_id")
            
            # Evaluations indexes
            cls.db.evaluations.create_index([("trainee_id", 1), ("training_id", 1)])
            
            # Resources indexes
            cls.db.resources.create_index("name")
            
            # Bookings indexes
            cls.db.bookings.create_index([("resource_id", 1), ("date", 1), ("start_time", 1)])
            logger.info("Database indexes created successfully")
        except Exception as e:
            logger.warning(f"Error creating indexes: {e}")

def get_db():
    """Get (lazy) database connection.

    Important: this is intentionally lazy to avoid hanging at import time when
    MongoDB isn't available (common in local dev and some deploy environments).
    """
    return Database.get_db()