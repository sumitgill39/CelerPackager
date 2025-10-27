"""
MSI Factory MVP - Standalone MSI Generator
Simple Flask application for generating MSI packages from JFrog artifacts
"""

from flask import Flask, render_template, request, jsonify, send_file, url_for
import os
import sys
import subprocess
import zipfile
import requests
from pathlib import Path
import uuid
import shutil
from datetime import datetime
import logging

app = Flask(__name__)
app.config['SECRET_KEY'] = 'mvp-msi-factory-2025'
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Paths
BASE_DIR = Path(__file__).parent
AGENT_DIR = BASE_DIR / "Agent"
TOOLS_DIR = BASE_DIR / "TOOLS"
SOURCE_DIR = TOOLS_DIR / "Source"
OUTPUT_DIR = BASE_DIR / "output"
ARTIFACT_ZIP = AGENT_DIR / "Artifactfil"

# Global variables set by download_jfrog_artifact()
PACKAGE_NAME = None
COMPLETE_PATH = None

# Ensure directories exist
SOURCE_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Generate Docstring
def cleanup_folder(folder_path):
    """
    Delete any folder and all its contents (Windows/Linux/Mac compatible)
    
    Args:
        folder_path (str or Path): Path to the folder to delete
    
    Returns:
        tuple: (success: bool, message: str)
    
    Examples:
        cleanup_folder("TOOLS")
        cleanup_folder(BASE / "AGENT")
        cleanup_folder("C:\\Users\\username\\project\\TOOLS")
    """
    try:
        # Convert to Path object if it's a string
        path = Path(folder_path)
        
        if not path.exists():
            logger.warning(f"Folder not found: {path}")
            return False, f"Folder not found: {path}"
        
        if not path.is_dir():
            logger.warning(f"Path is not a directory: {path}")
            return False, f"Path is not a directory: {path}"
        
        # Delete folder and all contents
        shutil.rmtree(path)
        logger.info(f"Deleted folder: {path}")
        return True, f"Successfully deleted: {path}"
    
    except PermissionError:
        logger.error(f"Permission denied: {path}")
        return False, f"Permission denied: {path}"
    except Exception as e:
        logger.error(f"Cleanup failed: {str(e)}")
        return False, f"Cleanup failed: {str(e)}"

# Generate Docstring
# Generate Docstring
def download_jfrog_artifact(jfrog_url, username, password, folder_path=None):
    """..."""
    try:
        global PACKAGE_NAME, COMPLETE_PATH
        
        logger.info(f"Downloading artifact from: {jfrog_url}")
        
        # Use AGENT_DIR if no folder specified
        if folder_path is None:
            folder_path = AGENT_DIR

        else:
            folder_path = Path(folder_path)
        
        # Create folder if it doesn't exist
        folder_path.mkdir(parents=True, exist_ok=True)
        
        # Extract package name from URL
        PACKAGE_NAME = jfrog_url.split('/')[-1]
        
        # Build complete output path automatically
        output_path = folder_path / PACKAGE_NAME
        COMPLETE_PATH = str(output_path.absolute())
        
        logger.info(f"Package name: {PACKAGE_NAME}")
        logger.info(f"Saving to: {COMPLETE_PATH}")
        
        # Prepare authentication
        auth = (username, password) if username and password else None
        
        # Download entire file at once
        response = requests.get(jfrog_url, auth=auth, timeout=300)
        response.raise_for_status()
        
        # Save to file
        with open(output_path, 'wb') as f:
            f.write(response.content)
        
        file_size = os.path.getsize(output_path)
        logger.info(f"Downloaded successfully: {file_size} bytes")
        return True, f"Downloaded {file_size / (1024*1024):.2f} MB"
    
    except requests.exceptions.RequestException as e:
        logger.error(f"Download failed: {str(e)}")
        return False, f"Download failed: {str(e)}"
    except Exception as e:
        logger.error(f"Error: {str(e)}")
        return False, f"Error: {str(e)}"

def extract_package():
    """
    Extract MSDeploy package from Agent folder to TOOLS-Source folder
    Uses COMPLETE_PATH variable set by download_jfrog_artifact()

    Returns:
        tuple: (success: bool, message: str)
    """
    try:
        global COMPLETE_PATH, PACKAGE_NAME

        # Verify package exists using COMPLETE_PATH from download
        if not COMPLETE_PATH:
            error_msg = "COMPLETE_PATH not set. Download artifact first."
            logger.error(error_msg)
            return False, error_msg

        package_path = Path(COMPLETE_PATH)

        logger.info(f"Checking for package: {package_path}")
        logger.info(f"Package name: {PACKAGE_NAME}")

        if not package_path.exists():
            error_msg = f"Package not found: {package_path}"
            logger.error(error_msg)
            return False, error_msg

        logger.info(f"Package found: {package_path}")
        logger.info(f"Package size: {package_path.stat().st_size / (1024*1024):.2f} MB")

        # Verify/create destination directory
        if not SOURCE_DIR.exists():
            SOURCE_DIR.mkdir(parents=True, exist_ok=True)
            logger.info(f"Created destination directory: {SOURCE_DIR}")

        # Clean destination directory before extraction
        if SOURCE_DIR.exists():
            shutil.rmtree(SOURCE_DIR)
            SOURCE_DIR.mkdir(parents=True, exist_ok=True)
            logger.info(f"Cleaned destination directory: {SOURCE_DIR}")

        # MSDeploy path
        msdeploy_path = r"C:\\Program Files\\IIS\\Microsoft Web Deploy V3\\msdeploy.exe"

        # Build MSDeploy command using COMPLETE_PATH
        cmd = f'"{msdeploy_path}" -source:package="{COMPLETE_PATH}" -dest:contentPath="{SOURCE_DIR}" -verb:sync -allowUntrusted'

        logger.info(f"Executing MSDeploy command: {cmd}")

        # Execute MSDeploy command
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=300
        )

        # Check result
        if result.returncode == 0:
            success_msg = "MSDeploy extraction completed successfully!"
            logger.info(success_msg)
            logger.info(result.stdout)

            # Count extracted files
            file_count = len(list(SOURCE_DIR.rglob('*')))
            return True, f"{success_msg} ({file_count} files extracted)"
        else:
            error_msg = f"MSDeploy extraction failed with return code {result.returncode}"
            logger.error(error_msg)
            logger.error(result.stderr)
            return False, f"{error_msg}: {result.stderr}"

    except subprocess.TimeoutExpired:
        error_msg = "MSDeploy extraction timed out after 5 minutes"
        logger.error(error_msg)
        return False, error_msg
    except Exception as e:
        error_msg = f"Error during extraction: {str(e)}"
        logger.error(error_msg)
        return False, error_msg


def generate_variables_wxi(app_name, app_version, upgrade_code, install_path, company_name="Your Company"):
    """Generate Variables.wxi file from user inputs"""
    wxi_path = BASE_DIR / "Variables.wxi"

    wxi_content = f"""<?xml version="1.0" encoding="utf-8"?>
<Include xmlns="http://wixtoolset.org/schemas/v4/wxs">
  <!-- Application Information -->
  <?define AppName="{app_name}"?>
  <?define AppVersion="{app_version}"?>
  <?define CompanyName="{company_name}"?>
  <?define AppUpgradeCode="{upgrade_code}"?>

  <!-- Installation Path -->
  <?define InstallPath="{install_path}"?>
</Include>
"""

    with open(wxi_path, 'w', encoding='utf-8') as f:
        f.write(wxi_content)

    logger.info(f"Generated variables file: {wxi_path}")
    return wxi_path


def run_command(command, cwd=None):
    """Run shell command and return output"""
    try:
        logger.info(f"Running: {command}")
        result = subprocess.run(
            command,
            shell=True,
            cwd=cwd or BASE_DIR,
            capture_output=True,
            text=True,
            timeout=300
        )
        
        output = result.stdout + result.stderr
        logger.info(f"Command output: {output[:500]}")
        
        return result.returncode == 0, output
        
    except subprocess.TimeoutExpired:
        return False, "Command timed out after 5 minutes"
    except Exception as e:
        return False, f"Command failed: {str(e)}"


def generate_msi(app_name, msi_output_name=None):
    """Execute WiX commands to generate MSI"""
    logs = []
    
    try:
        # Determine source folder (look for Webfiles or use Source root)
        webfiles_dir = SOURCE_DIR / "Webfiles"
        source_for_harvest = webfiles_dir if webfiles_dir.exists() else SOURCE_DIR
        
        logs.append(f"Using source directory: {source_for_harvest}")
        if os.makedirs(TOOLS_DIR, exist_ok=True):
            logs.append(f"Created TOOLS directory: {TOOLS_DIR}")

        success, message = run_command(f'copy "{BASE_DIR}\\Files.wxs" "{TOOLS_DIR}\\" /Y', cwd=BASE_DIR)    
        logs.append(message)
        if not success:
            return False, logs, "Failed to copy Files.wxs to TOOLS directory"
        elif success:
            logs.append(f"Copied Files.wxs to TOOLS directory: {TOOLS_DIR}")

        success, message = run_command(f'copy "{BASE_DIR}\\Product.wxs" "{TOOLS_DIR}\\" /Y', cwd=BASE_DIR)
        logs.append(message)
        if not success:
            return False, logs, "Failed to copy Product.wxs to TOOLS directory"
        elif success:
            logs.append(f"Copied Product.wxs to TOOLS directory: {TOOLS_DIR}")

        success, message = run_command(f'copy "{BASE_DIR}\\Variables.wxi" "{TOOLS_DIR}\\" /Y', cwd=BASE_DIR)
        logs.append(message)
        if not success:
            return False, logs, "Failed to copy Variables.wxi to TOOLS directory"
        elif success:
            logs.append(f"Copied Variables.wxi to TOOLS directory: {TOOLS_DIR}")

        # Step 1: Add WiX UI extension
        logs.append("\n=== Step 1: Adding WiX UI Extension ===")
        success, output = run_command("wix extension add WixToolset.UI.wixext", cwd=TOOLS_DIR)
        logs.append(output)
        if not success and "already exists" not in output.lower():
            return False, logs, "Failed to add WiX extension"

        success, output = run_command(f'copy "{BASE_DIR}\\WixToolset.UI.wixext.dll" "{TOOLS_DIR}\\" /Y', cwd=TOOLS_DIR)
        logs.append(output)
        if not success:
            return False, logs, "Failed to copy WixToolset.UI.wixext.dll"
        else:
            logs.append(f"Copied WixToolset.UI.wixext.dll to TOOLS directory: {TOOLS_DIR}")
        # Step 2: Generate Files.wxs
        logs.append("\n=== Step 2: Generating Files.wxs ===")
        generate_files_script = BASE_DIR / "generate_files.py"
        success, output = run_command(
            f'py "{generate_files_script}" "{source_for_harvest}" Files.wxs',
            cwd=BASE_DIR
        )
        logs.append(output)
        if not success:
            return False, logs, "Failed to generate Files.wxs"
        
        # Step 3: Build MSI
        logs.append("\n=== Step 3: Building MSI ===")
        msi_name = msi_output_name or f"{app_name.replace(' ', '_')}.msi"
        msi_path = OUTPUT_DIR / msi_name
        
        build_command = f'wix build Product.wxs Files.wxs -ext WixToolset.UI.wixext -out "{msi_path}"'
        success, output = run_command(build_command, cwd=TOOLS_DIR)
        logs.append(output)
        if "error" in output.lower():
            return False, logs, "Errors encountered during MSI build"
        if not success:
            return False, logs, "Failed to build MSI"
        
        if msi_path.exists():
            logs.append(f"\n✅ MSI generated successfully: {msi_path}")
            return True, logs, str(msi_path)
        else:
            return False, logs, "MSI file not found after build"
            
    except Exception as e:
        logs.append(f"\n❌ Error: {str(e)}")
        return False, logs, str(e)


@app.route('/')
def index():
    """Main page with form"""
    return render_template('index.html')


@app.route('/generate', methods=['POST'])
def generate():
    """Handle MSI generation request"""
    try:
        # Get form data
        jfrog_url = request.form.get('jfrog_url', '').strip()
        jfrog_username = request.form.get('jfrog_username', '').strip()
        jfrog_password = request.form.get('jfrog_password', '').strip()
        
        app_name = request.form.get('app_name', '').strip()
        app_version = request.form.get('app_version', '').strip()
        upgrade_code = request.form.get('upgrade_code', '').strip()
        install_path = request.form.get('install_path', '').strip()
        company_name = request.form.get('company_name', 'Your Company').strip()
        
        # Validate inputs
        if not all([jfrog_url, app_name, app_version, upgrade_code, install_path]):
            return jsonify({
                'success': False,
                'message': 'All required fields must be filled'
            })
        
        # Validate GUID format
        try:
            uuid.UUID(upgrade_code)
        except ValueError:
            return jsonify({
                'success': False,
                'message': 'Invalid GUID format for Upgrade Code'
            })
        
        logs = []
        
        # Step 1: Download artifact
        logs.append("=== Downloading JFrog Artifact ===")
        success, message = download_jfrog_artifact(
            jfrog_url, jfrog_username, jfrog_password, AGENT_DIR
        )
        logs.append(message)
        if not success:
            return jsonify({'success': False, 'message': message, 'logs': logs})
        
        # Step 2: Extract artifact
        logs.append("\n=== Extracting Artifact ===")
        extract_package()
        if not success:
            return jsonify({'success': False, 'message': message, 'logs': logs})
        
        # Step 3: Generate variables.wxi
        logs.append("\n=== Generating Variables File ===")
        wxi_path = generate_variables_wxi(
            app_name, app_version, upgrade_code, install_path, company_name
        )
        logs.append(f"Generated: {wxi_path}")
        
        # Step 4: Generate MSI
        logs.append("\n=== Generating MSI Package ===")
        success, build_logs, result = generate_msi(app_name)
        logs.extend(build_logs)
        
        if success:
            msi_filename = Path(result).name
            download_url = url_for('download_msi', filename=msi_path, _external=True)
            
            return jsonify({
                'success': True,
                'message': 'MSI generated successfully!',
                'msi_path': result,
                'download_url': download_url,
                'filename': msi_filename,
                'logs': logs
            })
        else:
            return jsonify({
                'success': False,
                'message': result,
                'logs': logs
            })
            
    except Exception as e:
        logger.exception("Generation failed")
        return jsonify({
            'success': False,
            'message': f'Unexpected error: {str(e)}',
            'logs': logs if 'logs' in locals() else []
        })


@app.route('/download/<filename>')
def download_msi(filename):
    """Download generated MSI file"""
    try:
        file_path = OUTPUT_DIR / filename
        if file_path.exists():
            return send_file(
                file_path,
                as_attachment=True,
                download_name=filename,
                mimetype='application/octet-stream'
            )
        else:
            return "File not found", 404
    except Exception as e:
        logger.exception("Download failed")
        return f"Download failed: {str(e)}", 500


@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'base_dir': str(BASE_DIR),
        'output_dir': str(OUTPUT_DIR)
    })


if __name__ == '__main__':
    print("=" * 60)
    print("MSI Factory MVP - Starting...")
    print("=" * 60)
    print(f"Base Directory: {BASE_DIR}")
    print(f"Source Directory: {SOURCE_DIR}")
    print(f"Output Directory: {OUTPUT_DIR}")
    print("=" * 60)
    
    app.run(debug=True, host='0.0.0.0', port=5001)
