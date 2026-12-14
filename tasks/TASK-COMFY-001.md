# TASK-COMFY-001: Set Up ComfyUI for Face-Swapping

---
id: TASK-COMFY-001
status: pending
priority: high
---

## What to do

Set up ComfyUI with ReActor face-swap nodes and create a test workflow for the user.

## Prerequisites

- ComfyUI is already installed on the user's PC
- User has RTX 5070 GPU
- User has a sample video clip and reference photos ready

## Steps

### 1. Install ComfyUI Manager (if not installed)
```powershell
cd $env:USERPROFILE\ComfyUI\custom_nodes
if (-not (Test-Path "ComfyUI-Manager")) {
    git clone https://github.com/ltdrdata/ComfyUI-Manager.git
}
```

### 2. Install Required Nodes via ComfyUI Manager
From within ComfyUI, install these nodes:
- **ReActor** — Face-swap node (primary)
- **ComfyUI-VideoHelperSuite** — Video loading/saving
- **ComfyUI-Impact-Pack** — Face detection (ReActor dependency)
- **ComfyUI-FaceAnalysis** — Face analysis for ReActor

Alternative: Install directly via git:
```powershell
cd $env:USERPROFILE\ComfyUI\custom_nodes

# ReActor
if (-not (Test-Path "ComfyUI-ReActor")) {
    git clone https://github.com/Gourieff/ComfyUI-ReActor.git
}

# VideoHelperSuite
if (-not (Test-Path "ComfyUI-VideoHelperSuite")) {
    git clone https://github.com/Kosinkajink/ComfyUI-VideoHelperSuite.git
}

# Impact Pack
if (-not (Test-Path "ComfyUI-Impact-Pack")) {
    git clone https://github.com/fofr/ComfyUI-Impact-Pack.git
}
```

### 3. Install Model Dependencies
Download these models to the correct ComfyUI folders:

**ReActor models** (to `ComfyUI/models/ReActor/`):
- `inswapper_128.onnx` — Face swap model (primary)
- `buffalo_l` — Face analysis model (put folder in `ComfyUI/models/faceanalysis/`)

**Face restoration models** (to `ComfyUI/models/face_restoration/`):
- `CodeFormer` — CodeForimer model
- `GFPGAN` — GFPGAN model

### 4. Locate User's Media
Search for the user's sample clip and reference photos:
- Look in: `C:\Users\spark\Downloads\`, `C:\Users\spark\Pictures\`, `C:\Users\spark\Videos\`
- Look for recently modified video files (.mp4, .avi, .mov)
- Look for recently modified image files (.png, .jpg, .jpeg)
- Check ComfyUI's `input/` folder for any files placed there

### 5. Create Test Workflow
Generate a simple JSON workflow file that:
- Loads the user's video clip
- Swaps faces using ReActor with one reference photo
- Restores faces with CodeFormer/GFPGAN
- Saves the output video

Save the workflow to: `C:\Users\spark\ComfyUI\workflows\face_swap_test.json`

### 6. Run Quick Test (Optional)
If possible, run a short test (3-5 seconds of the video) to verify everything works.

### 7. Report Results
Save a report to: `C:\Users\spark\ComfyUI\results\TASK-COMFY-001_report.txt`

Include:
- Which nodes were installed
- Any errors encountered
- Path to the generated workflow file
- Instructions for the user to run it

## Important Notes

- The user wants to process a 30-second clip, but start with a 3-5 second test first
- Processing time on RTX 5070: ~10-30 seconds per frame at 512x512
- Suggest processing at lower resolution first for testing
- User's ComfyUI path may vary — discover it automatically

## Example Workflow Structure (JSON)

```json
{
  "1": {
    "class_type": "ReActorFaceSwap",
    "inputs": {
      "image": ["2", 0],
      "source_faces": ["3", 0],
      "face_restoration": "CodeFormer",
      "face_restoration_weight": 0.9,
      "upscaler": "1x",
      "model": "inswapper_128.onnx",
      "device": "CUDA"
    }
  }
}
```

## Expected Output

When complete, the user should have:
1. All required nodes installed
2. A test workflow file they can open in ComfyUI
3. Clear instructions on how to run it
4. An understanding of processing times and resolution options
