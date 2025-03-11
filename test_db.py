import psycopg2
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_db_connection():
    """Test PostgreSQL database connection."""
    try:
        # Database connection parameters
        params = {
            'host': '77.160.195.198',
            'port': '4444',
            'dbname': 'xswarm', 
            'user': 'harun',
            'password': 'nsungi'
        }
        
        # Connect to database
        logger.info(f"Testing connection to PostgreSQL database at {params['host']}:{params['port']}/{params['dbname']}")
        conn = psycopg2.connect(**params)
        
        # Create a cursor
        cur = conn.cursor()
        
        # Test the connection by getting PostgreSQL version
        cur.execute("SELECT version();")
        version = cur.fetchone()
        logger.info(f"Connected to PostgreSQL: {version[0]}")
        
        # Get list of tables
        cur.execute("""
            SELECT table_name FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """)
        tables = cur.fetchall()
        logger.info("Tables in database:")
        for table in tables:
            logger.info(f"- {table[0]}")
            
            # Count rows in table
            cur.execute(f"SELECT COUNT(*) FROM {table[0]}")
            count = cur.fetchone()[0]
            logger.info(f"  Rows: {count}")
        
        # Close cursor and connection
        cur.close()
        conn.close()
        
        return True
    except Exception as e:
        logger.error(f"Error connecting to PostgreSQL: {str(e)}")
        return False

if __name__ == "__main__":
    if test_db_connection():
        print("Database connection test succeeded!")
    else:
        print("Database connection test failed!")