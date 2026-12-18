import json #to convert dictionary into json text when saving metadata.json files and parse the text back to dictionary
import shutil #for copying and deleting directories trees that are full of nested files
import uuid #generate randoms ID
from datetime import datetime, timezone # for creating readable timestamps
from pathlib import Path
from typing import Dict, List

from app.foam_scanner import get_installed_versions 

"""
Resolve 'backend/workspace_runs' dynamically relative to this file's location
__file__ -> backend/app/case_manager.py
.parent -> backend/app
.parent.parent -> backend

"""
WORKSPACE_ROOT = Path(__file__).resolve().parent.parent / "workspace_runs"
METADATA_FILENAME = "metadata.json"

def _ensure_workspace_root() -> Path:
    """
    Create the 'workspace_runs/' directory if it does not exist yet
    """
    WORKSPACE_ROOT.mkdir(parents=True, exist_ok=True)
    return WORKSPACE_ROOT

