# [[file:__init__.py]]

def classFactory(iface):
    """
    This function is called by QGIS to load the plugin.
    It returns a reference to the main plugin class.
    """
    from .main import SpatialSchemaArchitect
    return SpatialSchemaArchitect(iface)
