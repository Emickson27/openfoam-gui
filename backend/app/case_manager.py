import json #to convert dictionary into json text when saving metadata.json files and parse the text back to dictionary
import shutil #for copying and deleting directories trees that are full of nested files
import uuid #generate randoms ID
from datetime import datetime, timezone # for creating readable timestamps
from pathlib import Path
from typing import Dict, List

from app.foam_scanner import get_installed_versions 
