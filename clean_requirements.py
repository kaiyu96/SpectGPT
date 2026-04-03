import pkg_resources
import subprocess
import sys
from pathlib import Path

def get_imports_from_dir(directory):
    """Get all imports from Python files in directory"""
    import_lines = set()
    directory = Path(directory)
    
    # Run grep to find all import statements
    try:
        grep_command = f'grep -r "^import\|^from" {directory} | grep ".py:"'
        output = subprocess.check_output(grep_command, shell=True).decode()
        import_lines.update(output.splitlines())
    except subprocess.CalledProcessError:
        pass

    imports = set()
    for line in import_lines:
        try:
            # Extract package name from import statement
            if 'import' in line:
                package = line.split('import')[1].strip().split('.')[0].split()[0]
                imports.add(package)
            if 'from' in line:
                package = line.split('from')[1].strip().split('.')[0].split()[0]
                if package:
                    imports.add(package)
        except IndexError:
            continue
    
    return imports

def get_installed_packages():
    """Get all installed packages and their dependencies"""
    package_deps = {}
    for dist in pkg_resources.working_set:
        package_deps[dist.key] = {
            'version': dist.version,
            'dependencies': [dep.key for dep in dist.requires()]
        }
    return package_deps

def main():
    project_dir = '.'  # or specify your project directory
    
    # Get all imports from the project
    print("Analyzing project imports...")
    project_imports = get_imports_from_dir(project_dir)
    
    # Get installed packages and their dependencies
    print("Getting installed packages...")
    installed_packages = get_installed_packages()
    
    # Read current requirements
    with open('requirements_full.txt', 'r') as f:
        current_requirements = f.read().splitlines()
    
    # Process requirements
    needed_packages = set()
    for imp in project_imports:
        if imp in installed_packages:
            needed_packages.add(imp)
            # Add dependencies
            deps = installed_packages[imp]['dependencies']
            needed_packages.update(deps)
    
    # Write cleaned requirements
    with open('requirements.txt', 'w') as f:
        for req in current_requirements:
            package_name = req.split('==')[0].lower()
            if package_name in needed_packages:
                f.write(f"{req}\n")

if __name__ == "__main__":
    main()