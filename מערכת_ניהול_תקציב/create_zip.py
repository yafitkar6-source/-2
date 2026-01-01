# -*- coding: utf-8 -*-
"""
יצירת קובץ ZIP של הפרויקט
"""

import zipfile
import os
from pathlib import Path

# נתיב הפרויקט
project_dir = Path(__file__).parent
output_zip = project_dir.parent / "מערכת_ניהול_תקציב.zip"

print(f"יוצר קובץ ZIP...")
print(f"מקור: {project_dir}")
print(f"יעד: {output_zip}")

# יצירת ZIP
with zipfile.ZipFile(output_zip, 'w', zipfile.ZIP_DEFLATED) as zipf:
    for root, dirs, files in os.walk(project_dir):
        # דילוג על תיקיות מסוימות
        dirs[:] = [d for d in dirs if d not in ['__pycache__', '.git', 'venv']]
        
        for file in files:
            if file.endswith(('.pyc', '.pyo', '.zip')):
                continue
                
            file_path = Path(root) / file
            arcname = file_path.relative_to(project_dir)
            
            print(f"  מוסיף: {arcname}")
            zipf.write(file_path, f"מערכת_ניהול_תקציב/{arcname}")

print(f"\n✅ קובץ ZIP נוצר בהצלחה!")
print(f"📁 מיקום: {output_zip}")

