import os
from playwright.sync_api import sync_playwright

os.makedirs("project_documentation", exist_ok=True)

html = """
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  body { margin: 0; padding: 40px; background: #ffffff; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
  .box { padding: 30px; border: 2px solid #2563eb; border-radius: 12px; background: #eff6ff; color: #1e3a8a; }
</style>
</head>
<body>
  <div class="box">
    <h1>Playwright Render Test</h1>
    <p>High resolution rendering test successful.</p>
  </div>
</body>
</html>
"""

with open("project_documentation/test.html", "w", encoding="utf-8") as f:
    f.write(html)

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1200, "height": 800}, device_scale_factor=2)
    page.goto(f"file:///{os.path.abspath('project_documentation/test.html').replace(os.sep, '/')}")
    page.screenshot(path="project_documentation/test_render.png")
    browser.close()

print("Generated test_render.png:", os.path.exists("project_documentation/test_render.png"))
