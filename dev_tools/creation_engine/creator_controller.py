# dev_tools/creation_engine/creator_controller.py

from dev_tools.creation_engine.creator_structure import build_structure
from dev_tools.creation_engine.creator_template import copy_template  # <-- NEW ENGINE IMPORT
from pathlib import Path

def get_folder_name():
    return input("\nEnter folder name or type 'done': ").strip()

def get_file_names():
    files = []
    while True:
        file_name = input("\nEnter file name or type 'done': ").strip()
        
        if file_name.lower() == "done":
            break
            
        if not file_name:
            print("\nFile name cannot be empty.")
            continue
            
        files.append({
            "name": file_name
        })
        
    return files

def run_folder_mode():
    structure = {}
    while True:
        folder_name = get_folder_name()
        
        if folder_name.lower() == "done":
            break
            
        if not folder_name:
            print("\nFolder name cannot be empty.")
            continue
            
        # Add folder with empty list (no files)
        structure[folder_name] = []
        
    if not structure:
        print("\nNo folders provided.")
        return
        
    build_structure(structure)
    print("\nFolders created successfully.")

def run_structure_mode():
    structure = {}
    while True:
        folder_name = get_folder_name()
        
        if folder_name.lower() == "done":
            break
            
        if not folder_name:
            print("\nFolder name cannot be empty.")
            continue
            
        # Collect files for the specified folder
        files = get_file_names()
        structure[folder_name] = files
        
    if not structure:
        print("\nNo structure provided.")
        return
        
    build_structure(structure)
    print("\nStructure created successfully.")

def run_template_mode():
    print("\n=== Template Creation Mode ===")
    
    # Check both the project root (Current Working Directory) and the internal dev_tools folder
    cwd_templates = Path.cwd() / "templates"
    local_templates = Path(__file__).resolve().parent.parent / "templates"
    
    # Use the root templates directory if it exists and has content, otherwise use fallback
    if cwd_templates.exists() and any(cwd_templates.iterdir()):
        templates_dir = cwd_templates
    else:
        templates_dir = local_templates
        
    # Auto-create the directory if neither exists
    if not templates_dir.exists():
        templates_dir.mkdir(parents=True, exist_ok=True)
        print(f"Created templates directory at: {templates_dir}")
        print("Please place your template folders inside it.")
        return

    # Scan the selected directory for folders
    templates = [f for f in templates_dir.iterdir() if f.is_dir()]
    
    if not templates:
        # If no templates are found, print BOTH search paths so you can see where Python looked
        print(f"\nNo templates found. We searched in:")
        print(f"  1. Project Root: {cwd_templates}")
        print(f"  2. DevTool Folder: {local_templates}")
        print("\nPlease make sure your boilerplate folder is pasted inside one of those directories.")
        return

    # Print the available templates to choose from
    print("\nAvailable templates:")
    for index, template_path in enumerate(templates, start=1):
        print(f"{index}. {template_path.name}")
    print("Type 'exit' to cancel.")

    choice_input = input("\nSelect template number: ").strip()
    if choice_input.lower() == "exit":
        return
        
    if not choice_input.isdigit() or not (1 <= int(choice_input) <= len(templates)):
        print("Invalid selection.")
        return

    selected_template = templates[int(choice_input) - 1]
    
    dest_input = input(f"\nEnter destination directory name for '{selected_template.name}': ").strip()
    if not dest_input:
        print("Destination directory cannot be empty.")
        return
        
    dest_path = Path(dest_input).resolve()

    print(f"\nGenerating template in '{dest_path}'...")
    try:
        # Hand off the file operations to your new creation engine
        copy_template(selected_template, dest_path)
        print(f"\nSuccessfully generated '{selected_template.name}' template inside '{dest_input}'!")
    except Exception as e:
        print(f"\nAn error occurred while copying the template: {e}")