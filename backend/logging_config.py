import logging
from logging.handlers import RotatingFileHandler
import os


def configure_logging(app):
    level = logging.DEBUG if app.debug else logging.INFO
    fmt = logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s")
    
    stream = logging.StreamHandler()
    stream.setFormatter(fmt)
    
    root = logging.getLogger()
    root.setLevel(level)
    
    # Avoid duplicate handlers on reloads
    if not any(isinstance(h, logging.StreamHandler) and not isinstance(h, RotatingFileHandler) for h in root.handlers):
        root.addHandler(stream)
        
    if not app.debug:
        os.makedirs("logs", exist_ok=True)
        fh = RotatingFileHandler("logs/mediflow.log", maxBytes=2_000_000, backupCount=5)
        fh.setFormatter(fmt)
        root.addHandler(fh)
