
import Metashape

doc = Metashape.app.document
chunk = doc.chunk

print("═" * 50)
print("  STEP 11: Scale + Measure")
print("═" * 50)

# ═══════════════════════════════════════
# TRUE WIDTH/LENGTH 
# ═══════════════════════════════════════
true_width_cm = float(input("  TRUE width/length (cm): "))
true_width_m = true_width_cm / 100.0

# Check markers
markers = {m.label: m for m in chunk.markers}
print(f"\n  Markers found: {list(markers.keys())}")

needed = ["Length_Start", "Length_End", "Height_Bottom", "Height_Top"]
for n in needed:
    if n in markers:
        print(f"    ✓ {n}")
    else:
        print(f"    ✗ {n} —  marker place ")

if "Length_Start" not in markers or "Length_End" not in markers:
    print("\n  ❌ Length markers নেই!")
    print("  Model - Right-click → Place ")
    print("  Left edge = 'Length_Start'")
    print("  Right edge = 'Length_End'")
    print("  Bottom = 'Height_Bottom'")
    print("  Top rim = 'Height_Top'")
    exit()

# Scale bar
sb = chunk.addScalebar(markers["Length_Start"], markers["Length_End"])
sb.reference.distance = true_width_m
sb.label = f"WIDTH = {true_width_cm:.1f} cm"
chunk.updateTransform()
print(f"\n  ✓ Model scaled: WIDTH = {true_width_cm:.1f} cm")

# Measure height
if "Height_Bottom" in markers and "Height_Top" in markers:
    T = chunk.transform.matrix
    bottom = T.mulp(markers["Height_Bottom"].position)
    top = T.mulp(markers["Height_Top"].position)
    
    height_m = (top - bottom).norm()
    height_cm = height_m * 100
    
    sb_h = chunk.addScalebar(markers["Height_Bottom"], markers["Height_Top"])
    sb_h.reference.distance = height_m
    sb_h.label = f"HEIGHT = {height_cm:.1f} cm"
    
    print(f"  ✓ HEIGHT = {height_cm:.1f} cm")
    print(f"\n  ╔═══════════════════════════════╗")
    print(f"  ║  WIDTH  = {true_width_cm:5.1f} cm           ║")
    print(f"  ║  HEIGHT = {height_cm:5.1f} cm           ║")
    print(f"  ╚═══════════════════════════════╝")

doc.save()
print("\n  ✓ Saved")
print("\n   Export")

