# dev_tools/creation_engine/creator_template.py

import shutil
from pathlib import Path

def copy_template(template_path: Path, dest_path: Path):
    """
    Recursively copies the entire template folder to the destination path.
    Uses dirs_exist_ok=True to allow merging if the folder already exists.
    """
    shutil.copytree(template_path, dest_path, dirs_exist_ok=True)