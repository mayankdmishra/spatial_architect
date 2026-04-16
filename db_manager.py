import psycopg2
from qgis.core import QgsMessageLog, Qgis

class DatabaseManager:
    def __init__(self, conn_details):
        self.conn_details = conn_details

    def run_spatial_setup(self):
        conn = None
        try:
            conn = psycopg2.connect(self.conn_details)
            cur = conn.cursor()

            # Step 0: Ensure the "Spatial Engine" is turned on
            cur.execute("CREATE EXTENSION IF NOT EXISTS postgis;")
            # Atomic block: Schema -> Table -> Feature
            cur.execute("CREATE SCHEMA IF NOT EXISTS architect_staging;")
            cur.execute("""
                CREATE TABLE IF NOT EXISTS architect_staging.test_points (
                    id SERIAL PRIMARY KEY,
                    name TEXT,
                    geom GEOMETRY(Point, 4326)
                );
            """)
            cur.execute("INSERT INTO architect_staging.test_points (name, geom) VALUES (%s, ST_GeomFromText(%s, 4326));", 
                        ("Plugin Initialized", "POINT(0 0)"))
            
            conn.commit()
            return True, "Success"
        except Exception as e:
            if conn: conn.rollback()
            return False, str(e)
        finally:
            if conn: conn.close()
