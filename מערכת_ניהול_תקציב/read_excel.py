# -*- coding: utf-8 -*-
import pandas as pd
import os
import sys

# הגדרת encoding
sys.stdout.reconfigure(encoding='utf-8')

# נתיב לתיקיית האב
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
print(f"מחפש בתיקייה: {parent_dir}")

# חיפוש קבצי אקסל
for filename in os.listdir(parent_dir):
    if filename.endswith('.xlsx'):
        print(f"\nמצאתי קובץ: {filename}")
        file_path = os.path.join(parent_dir, filename)
        
        try:
            # קריאת כל הגיליונות
            xl = pd.ExcelFile(file_path)
            print(f"גיליונות: {xl.sheet_names}")
            
            all_data = []
            
            for sheet_name in xl.sheet_names:
                df = pd.read_excel(xl, sheet_name=sheet_name)
                print(f"\n--- גיליון: {sheet_name} ---")
                print(f"מספר שורות: {len(df)}")
                print(f"עמודות: {list(df.columns)}")
                
                if len(df) > 0:
                    print("\nדוגמת נתונים:")
                    print(df.head(3).to_string())
                    all_data.append({
                        'sheet': sheet_name,
                        'data': df
                    })
            
            # שמירת סיכום לקובץ
            with open('data_summary.txt', 'w', encoding='utf-8') as f:
                f.write(f"קובץ מקור: {filename}\n")
                f.write(f"מספר גיליונות: {len(xl.sheet_names)}\n\n")
                
                for sheet_name in xl.sheet_names:
                    df = pd.read_excel(xl, sheet_name=sheet_name)
                    f.write(f"=== {sheet_name} ===\n")
                    f.write(f"שורות: {len(df)}, עמודות: {len(df.columns)}\n")
                    f.write(f"עמודות: {list(df.columns)}\n")
                    f.write(df.head(10).to_string())
                    f.write("\n\n")
            
            print("\n\nסיכום נשמר ל-data_summary.txt")
                    
        except Exception as e:
            print(f"שגיאה: {e}")

