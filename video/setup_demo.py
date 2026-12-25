"""Fresh demo data: no AI CUP project yet (it is created on screen), one blank project to show the tutor is general."""
import os, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
data = ROOT / "demo_data"
shutil.rmtree(data, ignore_errors=True)
os.environ["TUTOR_DATA_DIR"] = str(data / "data"); os.environ["TUTOR_LOG_DIR"] = str(data / "logs")
from tutor import templates
from tutor.store import Store
s = Store(data / "data")
for p in s.list_projects():
    s.delete_project(p["id"])
blank = next(t for t in templates.list_templates() if t.id == "blank")
s.create_project("Computer vision course", blank, "Course labs in PyTorch: image classification, detection and segmentation.")
print([p["name"] for p in s.list_projects()])
