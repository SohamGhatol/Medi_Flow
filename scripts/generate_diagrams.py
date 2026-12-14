import os
import sys
from playwright.sync_api import sync_playwright

output_dir = os.path.abspath("project_documentation")
os.makedirs(output_dir, exist_ok=True)

print(f"Output directory: {output_dir}")
