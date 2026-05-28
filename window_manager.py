import os
import sys
import logging
import platform

WINDOWS = False
if platform.system() == "Windows":
    try:
        import ctypes
        from ctypes import wintypes
        WINDOWS = True
    except (ImportError, AttributeError):
        WINDOWS = False
else:
    WINDOWS = False

# Win32 Constants
GWL_STYLE = -16
WS_CHILD = 0x40000000
WS_POPUP = 0x80000000
WS_CAPTION = 0x00C00000
WS_THICKFRAME = 0x00040000
WS_MINIMIZEBOX = 0x00020000
WS_MAXIMIZEBOX = 0x00010000
WS_SYSMENU = 0x00080000

SWP_NOZORDER = 0x0004
SWP_FRAMECHANGED = 0x0020
SWP_SHOWWINDOW = 0x0040

def find_windows_by_title(substring):
    """Finds all visible window handles whose titles contain the substring (case-insensitive)."""
    if not WINDOWS:
        logging.warning("Window docking only supported on Windows")
        return []
    
    EnumWindows = ctypes.windll.user32.EnumWindows
    EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)
    GetWindowText = ctypes.windll.user32.GetWindowTextW
    GetWindowTextLength = ctypes.windll.user32.GetWindowTextLengthW
    IsWindowVisible = ctypes.windll.user32.IsWindowVisible

    result = []
    def foreach_window(hwnd, lParam):
        if IsWindowVisible(hwnd):
            length = GetWindowTextLength(hwnd)
            if length > 0:
                buff = ctypes.create_unicode_buffer(length + 1)
                GetWindowText(hwnd, buff, length + 1)
                title = buff.value
                if substring.lower() in title.lower():
                    result.append((hwnd, title))
        return True

    EnumWindows(EnumWindowsProc(foreach_window), 0)
    return result

def get_window_style(hwnd):
    """Gets the window style DWORD."""
    if not WINDOWS:
        return 0
    return ctypes.windll.user32.GetWindowLongW(hwnd, GWL_STYLE)

def set_window_style(hwnd, style):
    """Sets the window style DWORD."""
    if not WINDOWS:
        return
    ctypes.windll.user32.SetWindowLongW(hwnd, GWL_STYLE, style)
    # Force style refresh
    ctypes.windll.user32.SetWindowPos(
        hwnd, 0, 0, 0, 0, 0,
        SWP_NOZORDER | SWP_FRAMECHANGED | 0x0001 | 0x0002 # SWP_NOSIZE | SWP_NOMOVE
    )

def get_parent(hwnd):
    """Returns the parent window handle of a window."""
    if not WINDOWS:
        return None
    return ctypes.windll.user32.GetParent(hwnd)

def set_parent(hwnd_child, hwnd_parent):
    """Sets a new parent window for the child window."""
    if not WINDOWS:
        return None
    return ctypes.windll.user32.SetParent(hwnd_child, hwnd_parent)

def position_window(hwnd, x, y, width, height):
    """Resizes and moves a window."""
    if not WINDOWS:
        return
    ctypes.windll.user32.SetWindowPos(
        hwnd, 0, x, y, width, height,
        SWP_NOZORDER | SWP_FRAMECHANGED | SWP_SHOWWINDOW
    )

def dock_blocks_window(hwnd_blocks, hwnd_browser, x, y, width, height):
    """
    Docks the Blocks window under the browser window.
    Converts style to child, removes borders/titlebar, reparents, and positions.
    Returns the original style if docking is successful, else None.
    """
    if not WINDOWS:
        logging.warning("Window docking only supported on Windows")
        return None
    try:
        current_parent = get_parent(hwnd_blocks)
        original_style = None
        
        # If it is not already a child of the browser, perform docking operations
        if current_parent != hwnd_browser:
            original_style = get_window_style(hwnd_blocks)
            
            # Form borderless child window style
            new_style = (original_style & ~WS_POPUP & ~WS_CAPTION & ~WS_THICKFRAME & 
                         ~WS_MINIMIZEBOX & ~WS_MAXIMIZEBOX & ~WS_SYSMENU) | WS_CHILD
            
            set_window_style(hwnd_blocks, new_style)
            set_parent(hwnd_blocks, hwnd_browser)
            logging.info(f"Blocks window (HWND {hwnd_blocks}) parented to Browser (HWND {hwnd_browser})")
        
        # Always update position to keep it in sync
        position_window(hwnd_blocks, x, y, width, height)
        return original_style
    except Exception as e:
        logging.error(f"Failed to dock window: {e}")
        return None

def undock_blocks_window(hwnd_blocks, original_style):
    """
    Restores the Blocks window back to a normal top-level window.
    """
    if not WINDOWS:
        logging.warning("Window docking only supported on Windows")
        return False
    try:
        # Reparent back to desktop (parent = 0)
        set_parent(hwnd_blocks, 0)
        
        # Restore style
        if original_style:
            set_window_style(hwnd_blocks, original_style)
        else:
            # Fallback to standard top-level styles if original is missing
            fallback_style = WS_POPUP | WS_CAPTION | WS_THICKFRAME | WS_MINIMIZEBOX | WS_MAXIMIZEBOX | WS_SYSMENU
            set_window_style(hwnd_blocks, fallback_style)
            
        # Reposition to a clean default on the screen (centered or left side)
        position_window(hwnd_blocks, 100, 100, 1024, 768)
        logging.info(f"Blocks window (HWND {hwnd_blocks}) undocked successfully.")
        return True
    except Exception as e:
        logging.error(f"Failed to undock window: {e}")
        return False

def log_change(filename, change_title, what_changed, why, status="DONE"):
    import datetime, os
    entry = f"""
## [{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] — {change_title}
**File:** {filename}
**What changed:** {what_changed}
**Why:** {why}
**Status:** {status}
"""
    log_path = os.path.join(os.path.dirname(__file__), "FALCON_devlog.md")
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(entry)
    print(f"[DEVLOG] {change_title} logged.")

if __name__ == "__main__":
    log_change(
        filename="window_manager.py",
        change_title="Window manager helper updated",
        what_changed="Added platform checking try/except guards for non-Windows operating systems",
        why="Ensure portability of the window manager so that the code imports cleanly on all OS platforms"
    )

    # Auto-update FALCON project report
    try:
        from report_updater import update_report_timestamp
        update_report_timestamp()
    except ImportError:
        import sys
        import os
        current = os.path.abspath(__file__)
        while current and current != os.path.dirname(current):
            current = os.path.dirname(current)
            if os.path.exists(os.path.join(current, "report_updater.py")):
                sys.path.append(current)
                try:
                    from report_updater import update_report_timestamp
                    update_report_timestamp()
                except ImportError:
                    pass
                break
