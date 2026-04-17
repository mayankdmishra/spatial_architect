# [[file:main.py]]
import os
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import QAction, QMessageBox
from .db_manager import DatabaseManager
from .data_transporter import DataTransporter
import os

class SpatialSchemaArchitect:
    def __init__(self, iface):
        self.iface = iface
        self.plugin_dir = os.path.dirname(__file__)
        self.action = None

    def initGui(self):
        """Creates the button in the QGIS Toolbar."""
        icon_path = os.path.join(self.plugin_dir, 'icon.png')
        
        # Create the Action
        self.action = QAction(
            QIcon(icon_path),
            "Run Spatial Schema Architect",
            self.iface.mainWindow()
        )
        
        # Connect the button click to our 'run' method
        self.action.triggered.connect(self.run)
        
        # Add to the 'Database' toolbar and menu
        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToDatabaseMenu("Spatial Schema Architect", self.action)

    def unload(self):
        """Removes the plugin from the QGIS UI when disabled."""
        self.iface.removeToolBarIcon(self.action)
        self.iface.removePluginDatabaseMenu("Spatial Schema Architect", self.action)

    def run(self):
        conn_info = "dbname='test_db' user='postgres' password='admin1234' host='127.0.0.1' port='5432'"

            # 1. Select Main Task
            tasks = ("1. Initialize Schema", "2. Import GPKG to PostGIS", "3. Export PostGIS to GPKG")
            task, ok = QInputDialog.getItem(self.iface.mainWindow(), "Architect Actions", "Select Task:", tasks, 0, False)
            if not ok: return

            # 2. Select Mode (Append vs Overwrite)
            mode = "append"
            if "2" in task or "3" in task:
                modes = ("Append (Add to existing)", "Overwrite (Clear existing)")
                mode_choice, ok_m = QInputDialog.getItem(self.iface.mainWindow(), "Select Mode", "How should data be handled?", modes, 0, False)
                if not ok_m: return
                mode = "append" if "Append" in mode_choice else "overwrite"

            # 3. Execution
            transporter = DataTransporter(self.iface, conn_info)

            if "1" in task:
                db = DatabaseManager(conn_info)
                success, msg = db.run_spatial_setup()

            elif "2" in task:
                file_path, _ = QFileDialog.getOpenFileName(None, "Select GeoPackage", "", "GeoPackage (*.gpkg)")
                if file_path:
                    success, msg = transporter.upload_geopackage_layer(file_path, "test_points", mode)

            elif "3" in task:
                save_path, _ = QFileDialog.getSaveFileName(None, "Save GeoPackage As", "", "GeoPackage (*.gpkg)")
                if save_path:
                    success, msg = transporter.download_to_geopackage("architect_staging", "test_points", save_path, mode)

            if success:
                QMessageBox.information(self.iface.mainWindow(), "Success", msg)
            else:
                QMessageBox.critical(self.iface.mainWindow(), "Error", msg)

