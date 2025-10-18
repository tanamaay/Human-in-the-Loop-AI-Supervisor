"""Setup PostgreSQL database for AI Receptionist."""
import psycopg2
from psycopg2 import sql
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

def setup_database():
    """Create database if it doesn't exist."""
    try:
        # Connect to default postgres database
        print("Connecting to PostgreSQL...")
        conn = psycopg2.connect(
            host='localhost',
            port=5432,
            user='postgres',
            password='Patel@123',
            database='postgres'
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()
        
        # Check if database exists
        cur.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            ('ai_receptionist',)
        )
        exists = cur.fetchone()
        
        if not exists:
            # Create database
            cur.execute(
                sql.SQL("CREATE DATABASE {}").format(
                    sql.Identifier('ai_receptionist')
                )
            )
            print("[OK] Database 'ai_receptionist' created successfully!")
        else:
            print("[OK] Database 'ai_receptionist' already exists")
        
        cur.close()
        conn.close()
        
        # Test connection to new database
        print("\nTesting connection to ai_receptionist database...")
        test_conn = psycopg2.connect(
            host='localhost',
            port=5432,
            user='postgres',
            password='Patel@123',
            database='ai_receptionist'
        )
        print("[OK] Successfully connected to ai_receptionist database!")
        test_conn.close()
        
        # Initialize tables
        print("\nInitializing database tables...")
        from db import init_db
        init_db()
        print("[OK] Database tables created successfully!")
        
        # Initialize knowledge base
        print("\nInitializing knowledge base...")
        from db import SessionLocal
        from knowledge.service import KnowledgeService
        
        db = SessionLocal()
        try:
            knowledge_service = KnowledgeService(db)
            knowledge_service.initialize_default_knowledge()
            print("[OK] Knowledge base initialized with salon data!")
        finally:
            db.close()
        
        print("\n" + "="*60)
        print("[SUCCESS] PostgreSQL Setup Complete!")
        print("="*60)
        print("\nDatabase: ai_receptionist")
        print("Host: localhost:5432")
        print("User: postgres")
        print("\nYou can now run:")
        print("  python run_api.py")
        print("="*60)
        
        return True
        
    except psycopg2.OperationalError as e:
        print(f"\n[ERROR] Error connecting to PostgreSQL: {e}")
        print("\nPlease ensure:")
        print("  1. PostgreSQL is installed and running")
        print("  2. Username/password are correct")
        print("  3. PostgreSQL is listening on localhost:5432")
        return False
        
    except Exception as e:
        print(f"\n[ERROR] Error: {e}")
        return False


if __name__ == "__main__":
    setup_database()

