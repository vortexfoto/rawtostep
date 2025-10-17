# Windows 11 Distribution Guide

This guide outlines the steps required to package and distribute the RawToSTEP application for Windows 11.

## 1. Build Environment

1. Install **Python 3.11** from the Microsoft Store or python.org.
2. Install [Visual Studio Build Tools](https://visualstudio.microsoft.com/downloads/) with the *Desktop development with C++* workload for compiling optional dependencies.
3. Install required Python packages:
   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements-dev.txt PyQt6 trimesh numpy pythonocc-core pymeshfix rawpy
   ```
4. Install external CLI tools:
   - [OpenMVG](https://github.com/openMVG/openMVG)
   - [OpenMVS](https://github.com/cdcseacave/openMVS)
   - [Meshroom](https://alicevision.org/#meshroom)
   - [MeshLab](https://www.meshlab.net/)

Ensure the binaries for these tools are on the ``PATH``.

### Working with GitHub Desktop

If you prefer a graphical Git workflow on Windows 11:

1. Install [GitHub Desktop](https://desktop.github.com/).
2. Clone the repository via *File → Clone Repository…* and choose the local path where you want the project files.
3. GitHub Desktop bundles Git for Windows and Git Bash, so you can open a shell directly with *Repository → Open in Git Bash* when you need to run commands such as `pip install -r requirements-dev.txt` or `pytest`.
4. When following the packaging steps below, run the listed commands inside that Git Bash window so the paths match your cloned repository.

## 2. Bundle the Application

1. Collect application assets:
   ```powershell
   git clone https://github.com/<org>/rawtostep.git
   cd rawtostep
   ```
2. Freeze the application using [PyInstaller](https://pyinstaller.org/):
   ```powershell
   pip install pyinstaller
   pyinstaller --noconfirm --windowed --name RawToSTEP src/app/main.py
   ```
   The generated executable will be located in ``dist/RawToSTEP``.

## 3. Create an Installer

1. Use [Inno Setup](https://jrsoftware.org/isinfo.php) to produce a Windows installer:
   - Launch *Inno Setup Compiler* and create a new script.
   - Set the application files to the ``dist/RawToSTEP`` directory.
   - Add post-install steps to install Microsoft Visual C++ Redistributable if not already present.
   - Include shortcuts for the desktop and start menu.

2. Compile the installer to produce ``RawToSTEP-Setup.exe``.

## 4. Dependency Notes

- **OpenMVG/OpenMVS**: Provide configuration UI in the application to select installation directories.
- **Meshroom**: Meshroom batch executable must match the CUDA driver installed on the target machine.
- **MeshLab**: Ensure ``meshlabserver.exe`` is bundled or instruct users to install MeshLab separately.
- **GPU Drivers**: Photogrammetry reconstruction benefits from up-to-date NVIDIA drivers.

## 5. Quality Assurance Checklist

- [ ] Import a sample NEF/TIFF sequence.
- [ ] Run the reconstruction pipeline end-to-end.
- [ ] Inspect the mesh in the 3D viewer and validate measurements.
- [ ] Export STL and STEP outputs and verify in downstream CAD software.
- [ ] Confirm the installer registers the application in *Apps & Features* and uninstalls cleanly.

## 6. Distribution

- Sign the installer with a code-signing certificate.
- Host downloads on a secure server with HTTPS.
- Provide checksums (SHA-256) for end-user verification.

For automated nightly builds, integrate the installer creation into the CI pipeline using GitHub Actions self-hosted runners with GPU capabilities.
