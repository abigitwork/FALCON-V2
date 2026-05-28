import os, zipfile, datetime

EXCLUDE = {
    ".env", "__pycache__", ".pyc", ".pyo",
    "FALCON_session_log.txt", "models_cache",
    "crash_test_report.csv", ".git", "scratch",
    "Falcon V1", "model.safetensors"
}

def should_exclude(path):
    for ex in EXCLUDE:
        if ex in path:
            return True
    return False

def create_falcon_zip():
    zip_name = "Falcon V1.zip"
    
    root = os.path.dirname(os.path.abspath(__file__))
    # Avoid zipping the newly created zip file itself
    zip_basename = os.path.basename(zip_name)
    
    files_added = 0
    
    with zipfile.ZipFile(zip_name, 'w', 
                         zipfile.ZIP_DEFLATED) as zf:
        for dirpath, dirnames, filenames in os.walk(root):
            # Skip excluded directories
            dirnames[:] = [d for d in dirnames 
                          if not should_exclude(d)]
            for filename in filenames:
                if filename == zip_basename or filename.endswith(".zip"):
                    continue
                filepath = os.path.join(dirpath, filename)
                if should_exclude(filepath):
                    continue
                arcname = os.path.relpath(filepath, root)
                zf.write(filepath, arcname)
                files_added += 1
                print(f"  + {arcname}")
    
    size_mb = os.path.getsize(zip_name) / (1024*1024)
    print(f"\n[OK] Created: {zip_name}")
    print(f"[OK] Files: {files_added}")
    print(f"[OK] Size: {size_mb:.1f} MB")
    print(f"\nSend this file to teammate.")
    print(f"They extract + double-click run_falcon.bat")

if __name__ == "__main__":
    create_falcon_zip()
