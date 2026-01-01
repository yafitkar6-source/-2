# -*- coding: utf-8 -*-
import pandas as pd
from pathlib import Path

# מציאת קובץ האקסל
parent_dir = Path(__file__).parent.parent
excel_files = list(parent_dir.glob("*.xlsx"))

print("קבצי אקסל שנמצאו:")
for f in excel_files:
    print(f"  - {f.name}")

if excel_files:
    file_path = excel_files[0]
    print(f"\nקורא קובץ: {file_path.name}")
    
    # קריאת כל הגיליונות
    xl = pd.ExcelFile(file_path)
    print(f"\nגיליונות בקובץ: {xl.sheet_names}")
    
    for sheet_name in xl.sheet_names:
        df = pd.read_excel(xl, sheet_name=sheet_name)
        print(f"\n{'='*50}")
        print(f"גיליון: {sheet_name}")
        print(f"שורות: {len(df)}, עמודות: {len(df.columns)}")
        print(f"עמודות: {list(df.columns)}")
        print(f"\nדוגמה (5 שורות ראשונות):")
        print(df.head().to_string())

