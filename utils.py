import subprocess
import sys
import logging

log = logging.getLogger(__name__)

def install_required_packages():
    """Установка необходимых пакетов"""
    packages = ["gmsh", "pyvista", "gempy", "gempy_viewer"]
    
    for package in packages:
        try:
            __import__(package)
            log.info(f"✓ {package} уже установлен")
        except ImportError:
            log.info(f"Установка {package}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])