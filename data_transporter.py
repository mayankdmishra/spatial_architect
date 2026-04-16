# [[file:data_transporter.py]]
import os
import psycopg2
from qgis.core import (QgsVectorLayer, QgsVectorFileWriter, 
                       QgsFeature, QgsGeometry)
from qgis.PyQt.QtWidgets import QMessageBox
# delete this line. its a gitworking testing.
class DataTransporter:
    def __init__(self, iface, conn_details):
        self.iface = iface
        self.conn_details = conn_details

    def upload_geopackage_layer(self, gpkg_path, table_name, mode='append'):
        """Imports GPKG to PostGIS with spatial duplication checks."""
        vlayer = QgsVectorLayer(gpkg_path, "TransferLayer", "ogr")
        if not vlayer.isValid():
            return False, "Could not load GeoPackage layer."

        conn = None
        try:
            conn = psycopg2.connect(self.conn_details)
            cur = conn.cursor()
            
            if mode == 'overwrite':
                cur.execute(f"TRUNCATE TABLE architect_staging.{table_name} RESTART IDENTITY;")

            features = list(vlayer.getFeatures())
            duplicates = 0
            new_records = 0

            for feat in features:
                wkt = feat.geometry().asWkt()
                name_val = feat['name'] if 'name' in feat.fields().names() else "Unnamed"

                # Duplication Check using ST_Equals
                cur.execute(f"""
                    SELECT id FROM architect_staging.{table_name} 
                    WHERE name = %s AND ST_Equals(geom, ST_GeomFromText(%s, 4326));
                """, (name_val, wkt))
                
                if cur.fetchone():
                    duplicates += 1
                    continue 

                cur.execute(f"""
                    INSERT INTO architect_staging.{table_name} (name, geom) 
                    VALUES (%s, ST_GeomFromText(%s, 4326));
                """, (name_val, wkt))
                new_records += 1

            # Decision Point
            if duplicates > 0:
                msg = f"Found {duplicates} duplicates. {new_records} new features ready. Commit changes?"
                res = QMessageBox.question(self.iface.mainWindow(), "Duplicate Check", msg, 
                                         QMessageBox.Yes | QMessageBox.No)
                if res == QMessageBox.No:
                    conn.rollback()
                    return False, "Transaction rolled back by user."

            conn.commit()
            return True, f"Success: {new_records} features added, {duplicates} skipped."

        except Exception as e:
            if conn: conn.rollback()
            return False, str(e)
        finally:
            if conn: conn.close()

    def download_to_geopackage(self, schema, table, output_path, mode='overwrite'):
        """Exports PostGIS to GPKG with file-existence checks."""
        uri = f"postgres://{self.conn_details} table=\"{schema}\".\"{table}\" (geom) sql="
        pg_layer = QgsVectorLayer(uri, f"Export_{table}", "postgres")

        if not pg_layer.isValid():
            return False, "Could not connect to PostGIS table."

        # If appending to an existing file, check for duplication visually/count-wise
        if mode == 'append' and os.path.exists(output_path):
            existing = QgsVectorLayer(output_path, "Existing", "ogr")
            if existing.isValid():
                res = QMessageBox.question(self.iface.mainWindow(), "Append to File?", 
                                         f"Target GPKG exists with {existing.featureCount()} records. Append?",
                                         QMessageBox.Yes | QMessageBox.No)
                if res == QMessageBox.No: return False, "Export cancelled."

        options = QgsVectorFileWriter.SaveVectorOptions()
        options.driverName = "GPKG"
        options.actionOnExistingFile = (QgsVectorFileWriter.ActionAppendToLayerNoNewFields 
                                        if mode == 'append' else QgsVectorFileWriter.CreateOrOverwriteFile)

        error = QgsVectorFileWriter.writeAsVectorLayer(pg_layer, output_path, options)
        return (True, "Export successful") if error[0] == QgsVectorFileWriter.NoError else (False, f"Error: {error[0]}")
