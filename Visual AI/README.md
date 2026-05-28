# Drone Emergency Landing — Visual AI Module

**Owner:** Your Name  
**Role:** Visual AI — semantic segmentation for safe landing zone detection  
**Team:** Arjun (failure trigger) · Sijadh (HUD/AirSim) · You (this module)

---

## What This Does

When a drone component failure is detected, this module:
1. Takes a camera frame from below the drone
2. Runs semantic segmentation (SegFormer B5 — Cityscapes)
3. Identifies safe landing zones (road, terrain, vegetation)
4. Avoids hazards (people, vehicles, water)
5. Returns best landing target coordinates

---

## Setup (Any Computer)

### Step 1 — Install Python 3.11
Download from https://python.org

### Step 2 — Install dependencies
```bash
pip install -r requirements.txt
```

### Step 3 — Download model (first time only, ~340MB)
```bash
python -c "
from transformers import SegformerImageProcessor, SegformerForSemanticSegmentation
p = SegformerImageProcessor.from_pretrained('nvidia/segformer-b5-finetuned-cityscapes-1024-1024')
m = SegformerForSemanticSegmentation.from_pretrained('nvidia/segformer-b5-finetuned-cityscapes-1024-1024')
p.save_pretrained('visual_ai/model')
m.save_pretrained('visual_ai/model')
print('Model saved.')
"
```

> **Skip Step 3** if `visual_ai/model/` folder already exists in the project.

---

## Project Structure

```
project/
├── requirements.txt         ← install this first
├── README.md                ← you are here
├── vision_app.py            ← main Streamlit app
└── visual_ai/
    ├── __init__.py
    ├── segmenter.py         ← core segmentation module
    ├── detector.py          ← YOLO object detector (coming soon)
    └── model/               ← saved model weights (after Step 3)
```

---

## Test It

```bash
python visual_ai/segmenter.py your_image.jpg
```

Output:
- Prints safe zone coordinates + inference time
- Saves `overlay_output.png` — color coded overlay:
  - 🟢 Green = SAFE to land
  - 🟠 Orange = OBSTACLE (building, wall, tree)
  - 🔴 Red = HAZARD (person, car, vehicle)

---

## Output Format (for Sijadh's HUD)

```python
{
  "landing_target":  {"x": 0.48, "y": 0.61},   # normalized 0-1
  "safe_zones": [
    {"x": 0.4, "y": 0.5, "w": 0.15, "h": 0.1, "score": 87.0}
  ],
  "safe_confirmed":  True,
  "frame_ms":        3500,
  "overlay":         <PIL Image>,   # for display
  "seg_map":         <numpy array>  # raw class indices
}
```

---

## Integration with Arjun's Failure Trigger

When Arjun's button fires a failure event, call:

```python
from visual_ai.segmenter import get_landing_target
from PIL import Image

image = Image.open("drone_camera_frame.jpg")
result = get_landing_target(image)

if result["safe_confirmed"]:
    target = result["landing_target"]
    print(f"Land at: x={target['x']}, y={target['y']}")
else:
    print("No safe zone found — hovering")
```

---

## Model Info

| Property | Value |
|----------|-------|
| Model | nvidia/segformer-b5-finetuned-cityscapes-1024-1024 |
| Size | ~340MB |
| Classes | 19 (Cityscapes) |
| Input size | 512x512 (resized internally) |
| CPU inference | ~3500ms per frame |
| GPU inference | ~80ms per frame |

---

## Known Limitations

- CPU only on current machine — ~3.5 sec per frame (not real-time)
- Cityscapes trained on ground-level urban data — aerial accuracy ~70-80%
- For production: retrain on aerial drone dataset (Option A — ask team lead)

---

## Next Steps (Your TODO)

- [ ] Build `visual_ai/detector.py` (YOLO object detector)
- [ ] Connect to Arjun's failure trigger signal
- [ ] Output JSON to Sijadh's HUD socket
- [ ] Add to `vision_app.py` as new Streamlit tab
