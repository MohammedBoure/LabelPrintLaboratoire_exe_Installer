import os
import shutil
import subprocess
import sys
import time  # time library imported
import logging
from logging.handlers import RotatingFileHandler

# ---------------- Logging Setup ----------------
LOG_FILENAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "installer.log")
logger = logging.getLogger("installer")
logger.setLevel(logging.DEBUG)
fh = RotatingFileHandler(LOG_FILENAME, maxBytes=5*1024*1024, backupCount=3, encoding="utf-8")
fh.setLevel(logging.DEBUG)
formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
fh.setFormatter(formatter)
logger.addHandler(fh)
ch = logging.StreamHandler(sys.stdout)
ch.setLevel(logging.INFO)
ch.setFormatter(formatter)
logger.addHandler(ch)

# ====== Relaunch as admin on Windows (UAC) ======
def is_windows_admin():
    if os.name != "nt": return True
    try:
        import ctypes
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception as e:
        logger.debug(f"Admin check failed: {e}")
        return False

def relaunch_as_admin():
    if os.name != "nt": return False
    try:
        import ctypes
        params = " ".join([f'"{arg}"' for arg in sys.argv[1:]])
        script = sys.argv[0]
        cmd = f'"{script}" {params}' if params else f'"{script}"'
        logger.info("Requesting administrator privileges for relaunch...")
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, cmd, None, 1)
        return True
    except Exception as e:
        logger.error(f"Could not elevate to administrator privileges: {e}")
        return False

if __name__ == "__main__" and os.name == "nt" and not is_windows_admin():
    logger.info("This operation requires administrator privileges. Requesting elevation...")
    if relaunch_as_admin():
        logger.info("Elevation requested; exiting current process.")
        sys.exit(0)
    else:
        logger.error("Elevation failed or was cancelled. Please run this script as an administrator.")
        sys.exit(1)

# --- Core Variables ---
SERVICE_NAME = "LabelPrintService"
APP_FOLDER_NAME = "LabelPrintLaboratoire_exe"
EXECUTABLE_NAME = "LabelPrint_API.exe"
INSTALL_DIR = r"C:\LabelPrintService"
APP_PATH = os.path.join(INSTALL_DIR, EXECUTABLE_NAME)
NSSM_DIR = r"C:\nssm"
NSSM_PATH = os.path.join(NSSM_DIR, "nssm.exe")

def run_cmd(cmd, description=None):
    try:
        if description: logger.info(f"{description}...")
        result = subprocess.run(
            cmd, check=True, capture_output=True, text=True, shell=isinstance(cmd, str)
        )
        if result.stdout.strip(): logger.info(result.stdout.strip())
        if result.stderr.strip(): logger.warning(result.stderr.strip())
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"Command failed: {description or cmd}")
        logger.error(e.stderr or str(e))
        return False

def service_exists(name):
    try:
        result = subprocess.run(["sc", "query", name], capture_output=True, text=True)
        return "1060" not in result.stdout
    except Exception as e:
        logger.error(f"Error while checking for service existence: {e}")
        return False

def copy_folder(src, dst):
    if os.path.exists(dst):
        logger.warning(f"Folder {dst} already exists. It will be deleted and recreated.")
        try:
            shutil.rmtree(dst)
        except OSError as e:
            logger.error(f"Could not delete folder {dst}: {e}")
            return False
    logger.info(f"Copying {src} to {dst}...")
    try:
        shutil.copytree(src, dst)
        return True
    except Exception as e:
        logger.error(f"Failed to copy folder: {e}")
        return False

# ----------------- Main Functions -----------------
def install_service():
    logger.info(f"=== Installing Service: {SERVICE_NAME} ===")
    if not os.path.isdir(APP_FOLDER_NAME) or not os.path.isdir("nssm"):
        logger.error(f"Source folder '{APP_FOLDER_NAME}' or 'nssm' not found. Make sure they are next to the script.")
        return
    if not copy_folder(APP_FOLDER_NAME, INSTALL_DIR) or not copy_folder("nssm", NSSM_DIR):
        return
    if not os.path.isfile(APP_PATH) or not os.path.isfile(NSSM_PATH):
        logger.error(f"Executable or nssm tool not found at the expected path.")
        return
    if service_exists(SERVICE_NAME):
        logger.info("An old version of the service was found. It will be removed first.")
        remove_service()
    
    logger.info("=== Starting Installation Process ===")
    if not run_cmd([NSSM_PATH, "install", SERVICE_NAME, APP_PATH], f"Installing service {SERVICE_NAME}"):
        return
    if not run_cmd([NSSM_PATH, "set", SERVICE_NAME, "AppDirectory", INSTALL_DIR], "Setting the working directory for the service"):
        return
    if not run_cmd(["net", "start", SERVICE_NAME], f"Starting service {SERVICE_NAME}"):
        logger.error("Failed to start the service. Try starting it manually or reinstalling.")
        return

    logger.info("✅ Service installed and started successfully!")

def remove_service():
    logger.info(f"=== Removing Service: {SERVICE_NAME} ===")
    service_was_present = False
    if service_exists(SERVICE_NAME):
        service_was_present = True
        run_cmd(["net", "stop", SERVICE_NAME], f"Stopping service {SERVICE_NAME}")
        run_cmd([NSSM_PATH, "remove", SERVICE_NAME, "confirm"], f"Removing service {SERVICE_NAME}")
    else:
        logger.warning(f"Service {SERVICE_NAME} is not already installed.")

    if service_was_present:
        logger.info("...Waiting for 2 seconds to release file locks before deletion")
        time.sleep(2)

    removal_successful = True
    for folder in [INSTALL_DIR, NSSM_DIR]:
        if os.path.isdir(folder):
            try:
                logger.info(f"Deleting folder {folder}...")
                shutil.rmtree(folder)
            except OSError as e:
                logger.error(f"Failed to delete folder {folder}: {e}")
                removal_successful = False

    if removal_successful:
        logger.info("🗑️ Service and files removed successfully!")
    else:
        logger.error("❌ Removal process failed completely. Some files may still exist.")

def main():
    logger.info(f"=== Service Manager: {SERVICE_NAME} ===")
    print("1) Install and run the service")
    print("2) Remove the service and files")
    choice = input("Select the desired action (1 or 2): ").strip()
    
    if choice == "1": install_service()
    elif choice == "2": remove_service()
    else: logger.error("Invalid choice. Exiting the program.")
    
    input("\nPress Enter to exit...")

if __name__ == "__main__":
    main()