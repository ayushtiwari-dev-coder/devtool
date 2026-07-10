# dev_tools/menus/template_menu.py

from dev_tools.creation_engine.creator_controller import run_template_mode

def template_menu():
    menu_map = {
        "1": run_template_mode
    }
    while True:
        print("\n=== Template Menu ===")
        print("1. Generate Template")
        print("2. Back")
        
        choice = input("\nSelect an option: ").strip()
        if choice == "2":
            break
            
        func = menu_map.get(choice)
        if func:
            func()
        else:
            print("\nInvalid choice.")