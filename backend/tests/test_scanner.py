from app.foam_scanner import (
    get_installed_versions,
    get_tutorial_categories,
    get_solvers_in_category,
    get_cases_in_solver,
    get_case_details,
    read_tutorial_file,
)

# 1. Test version detection
versions = get_installed_versions()
print("1. Detected versions:", versions)
assert len(versions) > 0, "No OpenFOAM versions found!"
version = versions[0]["name"]

# 2. Test tutorial categories
categories = get_tutorial_categories(version)
print(f"2. Categories ({len(categories)} total):", categories[:5])
assert "incompressible" in categories, "'incompressible' category missing!"

# 3. Test solvers inside 'incompressible'
solvers = get_solvers_in_category(version, "incompressible")
print(f"3. Incompressible solvers ({len(solvers)} total):", solvers[:5])
assert "pisoFoam" in solvers, "'pisoFoam' solver missing!"

# 4. Test cases inside 'pisoFoam' (including nested LES/pitzDaily)
cases = get_cases_in_solver(version, "incompressible", "pisoFoam")
case_names = [c["case_name"] for c in cases]
print("4. pisoFoam cases:", case_names)
assert "LES/pitzDaily" in case_names, "'LES/pitzDaily' not found!"

# 5. Test case details (README + editable config files)
pitz_path = "incompressible/pisoFoam/LES/pitzDaily"
details = get_case_details(version, pitz_path)
print("5. pitzDaily config folders:", list(details["config_files"].keys()))
assert "0" in details["config_files"], "Missing '0/' folder!"
assert "system" in details["config_files"], "Missing 'system/' folder!"

# Make sure polyMesh files were excluded
constant_files = [f["name"] for f in details["config_files"].get("constant", [])]
assert not any("polyMesh" in name for name in constant_files), "polyMesh should be excluded!"

# 6. Test reading a specific config file (controlDict)
control_dict = read_tutorial_file(version, pitz_path, "system/controlDict")
print("6. controlDict preview (first 120 chars):")
print(control_dict[:120].strip())
assert "application" in control_dict, "controlDict content looks wrong!"

# 7. Test security & error handling (negative tests)
try:
    get_solvers_in_category(version, "../../../../etc")
    assert False, "SECURITY FAIL: Path traversal was not blocked!"
except ValueError as e:
    print("7a. Path traversal blocked as expected:", e)

try:
    get_tutorial_categories("openfoam9999")
    assert False, "FAIL: Invalid version did not raise ValueError!"
except ValueError as e:
    print("7b. Invalid version blocked as expected:", e)

print("\nALL TESTS PASSED!")
