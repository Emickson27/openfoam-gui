import os #connection for the OS (Linux and Ubuntu) 
from pathlib import Path #for iterating, manipulating, reading routes as objects in a clear form
from typing import List, Dict, Optional # adding type hints for inputs and outputs

#Standard base directories where OpenFoam distributions are installed on Linux
SEARCH_PATHS = [Path("/usr/lib/openfoam"), Path("/opt")] #giving the openfoam route object methods

def get_installed_versions() -> List[Dict[str, str]]:
    """
    Scan standard Linux installation directories for available OpenFoam versions.
    Returns a list of directories containing the version name,root path,
    bashrc (used to source environment variables), and tutorials path.
    """
    versions = [] #created a list for storing openfoam versions

    for base_path in SEARCH_PATHS:
        #skip if the base directory does not exist on the user machine
        if not base_path.exists() or not base_path.is_dir(): #if exist on the driver, and if a folder exist
            continue

        #iterate over subdirectories sorted alphabetically
        for entry in sorted(base_path.iterdir()): #extracts what is inside base_path (sorted)
            #check if folder name starts with 'openfoam' (case insensitive)
            if entry.is_dir() and entry.name.lower().startswith("openfoam"):
                bashrc_path = entry / "etc" / "bashrc"
                tutorials_path = entry / "tutorials"

                #a valid OpenFoam installation must have both etc/bashrc and tutorials/
                if bashrc_path.exists() and tutorials_path.exists():
                    versions.append({
                        "name": entry.name,
                        "root_path": str(entry),
                        "bashrc_path": str(bashrc_path),
                        "tutorials_path": str(tutorials_path),
                    })
    return versions

def _resolve_tutorials_dir(version_name: str) -> Path:
    """
    Internal helper(prefixed with '_') that validates the requested version name
    and returns its tutorials Path object. Raises ValueError if not found.
    """

    for v in get_installed_versions():
        if v["name"] == version_name:
            return Path(v["tutorials_path"])

    raise ValueError(f"OpenFoam version '{version_name}' not found on system")

def get_tutorial_categories(version_name: str) -> List[str]:
    """
    Return a top-level tutorial categories inside TUTORIALS$
    (e.g., 'basic', 'discreteMethods', 'finiteArea', 'combustion', 'electromagnetism', etc)

    """
    tutorials_dir = _resolve_tutorials_dir(version_name)

    #Filter only visible directories (ignore hidden folders starting with '.')
    categories = [
        entry.name
        for entry in sorted(tutorials_dir.iterdir())
        if entry.is_dir() and not entry.name.startswith(".")
    ]

    return categories

def get_solvers_in_category(version_name: str, category: str) -> List[str]:
    """
    Return solver folder names inside a specific tutorial category
    (e.g., 'PDRFoam', 'XiDyFoam', 'XiFoam' inside 'combustion')

    """
    tutorials_dir = _resolve_tutorials_dir(version_name) #assigned tutorials root path

    #.resolve() converts the path to its canonical absolute path(resolving '..')
    category_dir = (tutorials_dir / category).resolve()

    #security check: prevent path traversal attacks outside tutorials_dir
    if not str(category_dir).startswith(str(tutorials_dir.resolve())) or not category_dir.is_dir():
        raise ValueError(f"Invalid category '{category}'.")

    solvers = [
        entry.name
        for entry in sorted(category_dir.iterdir())
        if entry.is_dir() and not entry.name.startswith(".")
    ]

    return solvers

def get_cases_in_solver(version_name: str, category: str, solver: str) -> List[Dict[str,str]]:
    """
    Recursively search inside a solver directory to find concrete runnable cases.
    In OpenFoam, a valid case root is identified by the presence of 'system/controlDict'.

    """

    tutorials_dir = _resolve_tutorials_dir(version_name)
    solver_dir = (tutorials_dir / category / solver).resolve()

    #security check: ensure solver_dir stays strictly inside tuorials_dir
    if not str(solver_dir).startswith(str(tutorials_dir.resolve())) or not solver_dir.is_dir():
        raise ValueError(f"Invalid solver path '{category}/{solver}'.")

    cases = []

    # os.walk traverses the directory tree top-down:(current_folder, subfolders, files)
    for root, dirs, _ in os.walk(solver_dir): #folder, subfolder, files
        root_path = Path(root) #the rooth path as an Object Path

        #check if this directory contains the mandatory OpenFoam control file
        if (root_path / "system" / "controlDict").exists():
            #calculate case name relative to the solver folder (e.g., 'cavity/cavity')
            rel_path = root_path.relative_to(solver_dir) # cuts everythig before the solver cases (just for user view)

            cases.append({
                "case_name": str(rel_path) if str(rel_path) != "." else solver, # if the system is found in the first subfolder chop just the case name
                "relative_path": str(root_path.relative_to(tutorials_dir)), # cuts up to tutorials (for frontend send string back to API)
            })

            #clear 'dirs' in-place so os.walk does not descend into '0/', 'constant/', or 'system/'
            dirs.clear()

    return sorted(cases, key=lambda x: x["case_name"])

def get_case_details(version_name: str, relative_case_path: str) -> Dict:
    """
    Inspect a specific tutorial case and return
    1. Its ReadMe filetext content (if present in the case or solver folder)
    2. A grouped dictionary of editable configuration files inside '0', 'constant', and 'system'

    """

    tutorials_dir = _resolve_tutorials_dir(version_name)
    case_dir = (tutorials_dir / relative_case_path).resolve()

    #security check: validate that case_dir is inside tutorials_dir
    if not str(case_dir).startswith(str(tutorials_dir.resolve())) or not case_dir.is_dir():
        raise ValueError(f"Invalid case path '{relative_case_path}'.")

    # STEP 1: search for ReadMe in the case folder or its parent solver folder
    readme_content: Optional[str] = None
    readme_filename: Optional[str] = None

    for search_dir in [case_dir, case_dir.parent, case_dir.parent.parent]:
        #checking that parent does not escape the tutorial_dir
        if not str(search_dir).startswith(str(tutorials_dir.resolve())):
            continue

        for item in search_dir.iterdir():
            if item.is_file() and item.name.upper.startswith("README"):
                readme_filename = item.name
                #errors = 'replace' prevents crashes if a README contains non-UTF8 symbols
                readme_content = item.read_text(encoding= "utf-8", errors="replace")
                break

        #stop searching if already found a README in the inner case directory
        if readme_content is not None:
            break

    # STEP 2: collect configuration files from standard OpenFoam subdirectories
    config_files: Dict[str, List[Dict[str, str]]] = {}

    # '0.orig' is used un tutorials as a backup of initial conditions before 'Allrun' executes
    for folder_name in ["0", "0.orig", "constant", "system"]:
        sub_dir = case_dir / folder_name

        if sub_dir.exists() and sub_dir.is_dir():
            files_list = []

            #.rglob("*") recursively finds all the files inside the sub_dir and any nested subfolder
            for f in sorted(sub_dir.rglob("*")):
                #exclude binary/heavy mesh geometry files inside 'polyMesh'so the editor stays fast
                if f.is_file() and "polyMesh" not in f.parts:
                    files_list.append({
                        "name": str(f.relative_to(sub_dir)),
                        "relative_path": str(f.relative_to(case_dir)),
                    })

            if files_list:
                config_files[folder_name] = files_list

    return {
        "case_path": relative_case_path,
        "readme": {
            "filename": readme_filename,
            "content": readme_content,
        },
        "config_files": config_files,
    }

def read_tutorial_file(version_name: str, relative_case_path: str, file_rel_path: str)-> str:
    """
    Read and return the plain-text content of a specific configuration file
    (e.g., 'system/controlDict' or '0/U') from a tutorial case.

    """
    tutorials_dir = _resolve_tutorials_dir(version_name)
    target_file = (tutorials_dir / relative_case_path / file_rel_path).resolve()

    #security check: ensure target_file is strictly inside tutorials_dir
    if not str(target_file).startswith(str(tutorials_dir.resolve())) or not target_file.is_file():
        raise ValueError(f"File not found: '{file_rel_path}'.")

    return target_file.read_text(encoding="utf-8", errors="replace")


    