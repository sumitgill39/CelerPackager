# MSI Factory MVP

This is a minimal, standalone web application for generating MSI installers from JFrog artifacts using WiX Toolset v4.

## Features
- Web form for JFrog artifact URL, credentials, and MSI info
- Downloads and extracts artifact zip
- Generates WiX variables file
- Runs WiX build commands to create MSI
- Provides download link for generated MSI

## Folder Structure
```
MVP/
├── app.py                  # Flask web app
├── requirements.txt        # Python dependencies
├── generate_files.py       # WiX Files.wxs generator
├── Product_App.wxs         # WiX template
├── Variables4-App.wxi      # Generated from user input
├── templates/
│   └── index.html          # Main web page
├── static/                 # Static assets (optional)
├── Agent/
│   ├── Artifactfile.zip    # Downloaded artifact
│   └── Source/             # Extracted files
├── output/
│   └── MyAPP.msi           # Generated MSI
```

## How to Run
1. Install Python 3.8+
2. Install WiX Toolset v4 (add `wix` to PATH)
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Start the web app:
   ```bash
   python app.py
   ```
5. Open [http://localhost:5001](http://localhost:5001) in your browser
6. Fill out the form and generate your MSI!

## Notes
- MSI is built in `output/` folder
- Download link appears after successful build
- All WiX commands run locally (requires WiX v4)
- JFrog credentials are optional for public artifacts

---
**MVP created by GitHub Copilot, October 2025**
