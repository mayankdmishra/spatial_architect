# [[file:main.py]]
import os
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import QAction, QMessageBox, QInputDialog, QFileDialog
from .db_manager import DatabaseManager
from .data_transporter import DataTransporter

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
        # Configuration - In a real app, this would come from a settings file
        conn_info = "dbname='test_db' user='postgres' password='admin1234' host='127.0.0.1' port='5432'"
        target_schema = "public" 
        
        # 1. Select Main Task
        tasks = ("1. Initialize Schema", "2. Import GPKG to PostGIS", "3. Export PostGIS to GPKG")
        task, ok = QInputDialog.getItem(self.iface.mainWindow(), "Architect Actions", "Select Task:", tasks, 0, False)
        if not ok: return

        # 2. Setup Transporter
        transporter = DataTransporter(self.iface, conn_info)

        # --- TASK 1: INITIALIZE ---
        if "1" in task:
            db = DatabaseManager(conn_info)
            success, msg = db.run_spatial_setup()
            self._show_result(success, msg)
            return

        # --- TASK 2: IMPORT (GPKG -> POSTGIS) ---
        elif "2" in task:
            file_path, _ = QFileDialog.getOpenFileName(None, "Select Source GeoPackage", "", "GeoPackage (*.gpkg)")
            if not file_path: return

            # Get source layers from GPKG and existing tables from PostGIS
            source_layers = transporter.get_layers_from_gpkg(file_path)
            existing_tables = transporter.get_existing_postgis_tables(target_schema)
            
            # Prepare Destination Options
            dest_options = ["<Create New Table>", "<Skip Layer>"] + existing_tables
            
            # Select Global Mode (Append/Overwrite)
            modes = ("Append (Add to existing)", "Overwrite (Clear existing)")
            mode_choice, ok_m = QInputDialog.getItem(self.iface.mainWindow(), "Select Mode", "How should data be handled?", modes, 0, False)
            if not ok_m: return
            mode = "append" if "Append" in mode_choice else "overwrite"

            mappings = [] # List of (src_layer, dest_table)
            
            # Manually map each layer
            for src in source_layers:
                choice, ok_map = QInputDialog.getItem(
                    self.iface.mainWindow(), 
                    f"Map Layer: {src}", 
                    f"Select Destination for '{src}':", 
                    dest_options, 0, False
                )
                
                if not ok_map: continue # Skip this layer if user cancels individual mapping
                if choice == "<Skip Layer>": continue
                
                mappings.append((src, choice))

            # Execute Mappings
            results = []
            for src, dest in mappings:
                if dest == "<Create New Table>":
                    # Create table with same name as source layer
                    create_success, create_msg = transporter.create_table_from_layer(file_path, src, target_schema)
                    if not create_success:
                        results.append(f"FAILED to create {src}: {create_msg}")
                        continue
                    dest = src # Point to the newly created table

                success, msg = transporter.upload_geopackage_layer(file_path, src, dest, mode)
                results.append(f"{src} -> {dest}: {'SUCCESS' if success else 'FAILED (' + msg + ')'}")

            self._show_result(True, "\n".join(results) if results else "No layers were processed.")

        # --- TASK 3: EXPORT (POSTGIS -> GPKG) ---
        elif "3" in task:
            save_path, _ = QFileDialog.getSaveFileName(None, "Save GeoPackage As", "", "GeoPackage (*.gpkg)")
            if not save_path: return
            
            # Logic for manual table selection from PostGIS would go here
            # (Similar to Task 2 but reversed)
            pass

    def _show_result(self, success, msg):
        if success:
            QMessageBox.information(self.iface.mainWindow(), "Success", msg)
        else:
            QMessageBox.critical(self.iface.mainWindow(), "Error", msg)
