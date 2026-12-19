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

def _resolve_workspace_dir(run_id: str) -> Path:
    """
    Internal helper that validates a run_id and returns its resolved Path
    MUST be inside WORKSPACE.ROOT. To prevent path traversal
    """
    root = _ensure_workspace_root().resolve()
    run_dir = (root / run_id ).resolve()

    #security check: ensure run_dir is a child inside WORKSPACE_ROOT
    if run_dir == root or not str(run_dir).startswith(str(root)) or not run_dir.is_dir():
        raise ValueError(f"Workspace '{run_id}' not found")

    return run_dir

def create_case_workspace(version_name: str, relative_case_path: str) -> Dict:
    """
    Clone an official OpenFoam tutorial into an isolated folder inside workspace_runs/
    and save a metadata.json file tracking its OpenFoam version and bashrc path

    """
    # STEP 1: look up the requested OpenFoam version using foam_scanner
    version_info = None
    for v in get_installed_versions():
        if v["name"] == version_name:
            version_info = v
            break

    if version_info is None:
        raise ValueError(f"OpenFoam version '{version_name}' not found on system")

    tutorials_dir = Path(version_info["tutorials_path"]).resolve()
    source_case_dir = (tutorials_dir / relative_case_path).resolve()

    # STEP 2: ensure that source_case_dir stays inside tutorials_dir and is a real OpenFoam case
    if not str(source_case_dir).startswith(str(tutorials_dir)) or not source_case_dir.is_dir():
        raise ValueError(f"Invalid tutorial case path '{relative_case_path}'.")

    if not (source_case_dir / "system" / "control_Dict").exists():
        raise ValueError(f"'{relative_case_path}' is not valid OpenFoam case (missing system/controlDict).")

    """
    STEP 3: build a readable collision-proof run_id
    (e.g., pitzDaily_20261216_194800_a4f2c1)

    """
    case_label = source_case_dir.name
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    short_uid = uuid.uuid4().hex[:6]
    run_id = f"{case_label}_{timestamp}_{short_uid}"

    dest_dir = _ensure_workspace_root() / run_id

    """
    STEP 4: copy the entire tutorial directory tree into workspace_runs/<run_id>/

    """
    shutil.copytree(source_case_dir, dest_dir) #copy everything inside 0 / constant/ system into dest_dir

    """
    STEP 5: write metadata.json for foam_runner; know which OpenFoam version to source

    """
    metadata = {
        "run_id": run_id,
        "case_name": case_label,
        "source_case_path": relative_case_path,
        "version_name": version_info["name"],
        "bashrc_path": version_info["bashrc_path"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    metadata_file = dest_dir / METADATA_FILENAME # full pathto the new JSON file inside cloned workspace
    metadata_file.write_text(json.dumps(metadata, indent=2)), encoding="utf-8"

    return metadata

def list_workspaces()-> List[Dict]:
    """
    Return a list of all created workspaces inside workspace_runs/,
    sorted from newest to oldest based on 'created_at'

    """
    root = _ensure_workspace_root() # ensures exist
    workspaces = []

    for entry in root.iterdir(): # loop each item inside workspace_runs/
        if not entry.is_dir():
            continue

        metadata_file = entry / METADATA_FILENAME # contructs the expected path
        if metadata_file.is_file():
            try:
                # read the JSON file into Python string then parses Json string back to Python Dict
                data = json.loads(metadata_file.read_text(encoding="utf-8"))
                workspaces.append(data) #adds the dictionary to the results list
            except json.JSONDecodeError:
                #skip corrupted metadata files instead of crashing whole listing
                continue

    # sort workspace from newest to oldest by creation timestamp
    return sorted(workspaces, key=lambda x: x.get("created_at", ""), reverse=TRUE) 





