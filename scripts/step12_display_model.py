"""
 3D model + dimensions screen 

pip install pyvista 
"""

import pyvista as pv
import json

print("═" * 50)
print("  STEP 12: 3D Model Display ☕")
print("═" * 50)

# Model path
OBJ_PATH = 'metashape/mug_model.obj'

# Measurements
try:
    with open('output/mug_ground_truth.json', 'r') as f:
        truth = json.load(f)
    width_cm = truth['width_cm']
except:
    width_cm = float(input("  WIDTH (cm): "))

height_cm = float(input("  HEIGHT from Metashape model (cm): "))

# Load model
print(f"\n  Loading: {OBJ_PATH}")
mesh = pv.read(OBJ_PATH)
b = mesh.bounds
off = max(b[1]-b[0], b[5]-b[4]) * 0.2

# Display
p = pv.Plotter(
    title=f"MUG MODEL | WIDTH={width_cm}cm | HEIGHT={height_cm}cm",
    window_size=[1200, 800]
)
p.set_background('slategray', top='darkslategray')
p.add_mesh(mesh, smooth_shading=True)

# WIDTH (red)
p.add_mesh(pv.Line([b[0],b[2]-off,b[4]], [b[1],b[2]-off,b[4]]),
           color='red', line_width=5)
p.add_mesh(pv.Line([b[0],b[2],b[4]], [b[0],b[2]-off,b[4]]),
           color='red', line_width=2)
p.add_mesh(pv.Line([b[1],b[2],b[4]], [b[1],b[2]-off,b[4]]),
           color='red', line_width=2)
p.add_point_labels(
    [[(b[0]+b[1])/2, b[2]-off*1.5, b[4]]],
    [f"WIDTH = {width_cm:.1f} cm"],
    font_size=24, text_color='red', bold=True, shadow=True,
    shape_color='black', shape_opacity=0.8,
    show_points=False, always_visible=True
)

# HEIGHT (green)
p.add_mesh(pv.Line([b[1]+off,b[2],b[4]], [b[1]+off,b[2],b[5]]),
           color='lime', line_width=5)
p.add_mesh(pv.Line([b[1],b[2],b[4]], [b[1]+off,b[2],b[4]]),
           color='lime', line_width=2)
p.add_mesh(pv.Line([b[1],b[2],b[5]], [b[1]+off,b[2],b[5]]),
           color='lime', line_width=2)
p.add_point_labels(
    [[b[1]+off*1.5, b[2], (b[4]+b[5])/2]],
    [f"HEIGHT = {height_cm:.1f} cm"],
    font_size=24, text_color='lime', bold=True, shadow=True,
    shape_color='black', shape_opacity=0.8,
    show_points=False, always_visible=True
)

# Info
p.add_text("MUG = CORAL GARDEN TEST\nStereo + Photogrammetry",
           position='upper_left', font_size=12, color='white')
p.add_text(f"WIDTH = {width_cm:.1f} cm\nHEIGHT = {height_cm:.1f} cm",
           position='upper_right', font_size=14, color='white')

p.add_axes()

print("\n  ★ 3D Model showing!")
print("  Mouse drag = rotate")
print("  Scroll = zoom")
print("  Q = close")

p.show()
print("\n✓ STEP 12 DONE! ALL COMPLETE! 🎉")