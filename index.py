
import os

folders = [
    'scripts',
    'calib/left',
    'calib/right',
    'stereo_pair',
    'survey_photos',
    'output',
    'metashape'
]

print("Folder structure done\n")

for folder in folders:
    os.makedirs(folder, exist_ok=True)
    print(f"  ✓ {folder}/")

