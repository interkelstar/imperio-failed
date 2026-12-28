# Imperio desktop on Windows

## Install and remove

Keep the setup folder together. Open **Imperio.msi** on the target laptop. The adjacent **imp*.cab** files hold application code, models and native libraries. The MSI installs for the current user at `%LOCALAPPDATA%\Programs\Imperio`. It creates a Start menu shortcut and a Windows Installed apps entry. Setup has no downloader and does not change drivers or security settings.

Open **Imperio** in Start or double-click `bin\Imperio.exe` under the install directory. No repository, developer shell, system Python, external inference service or internet connection is needed. The tested device has Windows 11 x64, Microsoft Visual C++ x64 Runtime 14.50.35719 and a Vulkan-capable Radeon driver. Setup checks the existing v14 runtime from version 14.50. The MSI does not install or replace shared runtimes.

Exit from the tray before replacing or removing the application. Windows Installed apps can uninstall it. A same-version rebuild performs a major upgrade and keeps the sign-in choice. During ordinary removal the MSI asks the app to remove the optional sign-in link only if its target and arguments still match. If that helper is missing or damaged Windows Installer can still remove the application. No recursive deletion is used. Windows retains preferences under `%LOCALAPPDATA%\Imperio\Desktop` and any unrelated files left in the application folder. Alpha and Next trial entry points remain separate.

## How the application starts

The windowed host is the signed x64 [CPython 3.12.10 embedded GUI executable](https://docs.python.org/3.12/using/windows.html#the-embeddable-package) under a private filename. Imperio uses its own icon for Start, Installed apps and the desktop UI. The signed executable retains the Python Software Foundation's PE icon and file metadata. This is a private local MSI without a publisher signature. The host signature covers the original interpreter only.

The Start menu and optional sign-in shortcuts select the installed entry script explicitly. A bare Explorer launch uses [sitecustomize](https://docs.python.org/3.12/library/site.html#sitecustomize) from the private startup archive. Both use the same desktop entry, settings, process mutex and event. A private path list and disabled user site keep external Python environments out. The speech worker uses its own interpreter path without desktop startup hooks. The model service and speech decoder live under the installed application's directory. No user site packages or developer caches are copied at runtime.

## Maintainer build

Use native Windows on the configured development machine. The following commands are for building and checking releases only.

~~~powershell
.local\py\python.exe -B -X utf8 packaging\build.py --fetch --probe
.local\py\python.exe -B -X utf8 packaging\build.py
~~~

The first command can fetch missing build tools and notices from the pinned HTTPS sources in [build-assets.json](../packaging/build-assets.json). It runs a disposable inert entry in a path containing Cyrillic characters and a space. The second runs entirely offline. Each invocation uses a fresh directory under the ignored `.local\delivery` tree. Only a successful build's `release-*\setup` directory is needed for installation. Keep its recorded SHA-256 sums with the media. A staging-only developer run accepts `--stage`.

The build requires the existing .local/py.zip archive, package trees py, aux, next-giga/packages and lab, generated UI Automation type wrappers, and the prepared local model directories. [runtime.json](../packaging/runtime.json) names the exact distributions. The packer checks packaged files against wheel RECORD hashes. Add new runtime distributions there and review the file filters and licenses when dependencies change. [weights.json](../packaging/weights.json) and [engine.json](../packaging/engine.json) pin the speech, retrieval and generation assets. The build neither downloads weights nor invokes live inference.

Gemma 4 E4B loads four GGUF shards in place. One 2,312,110,272-byte tensor shard exceeds the Windows Installer File table limit. Setup ships it as two parts and uses the installed private interpreter to check their hashes, reassemble the shard, verify its full SHA-256, publish under an exclusive filename and discard the transport parts. Allow 2.4 GB of additional temporary space during setup. A file-ID receipt and a full content check prevent the helper from replacing or deleting an unrecognized file. A same-model upgrade reuses a verified shard. A foreign file at the destination prevents installation. A modified file is preserved at removal. Keep other assets under the 1,600 MiB cabinet bound.

The MSI uses [WiX 3.14.1](https://github.com/wixtoolset/wix3/releases/tag/wix3141rtm) and the standard Russian UI. After linking, the verifier opens the MSI read-only through Windows Installer APIs, checks file locations, sizes, Start arguments, registration and removal rules, then extracts every cabinet into a disposable directory and compares every file against staging by SHA-256. This checks package construction. Actual installation, activation, task completion and removal require separate tests.

For an installed build run the developer check below with the release directory printed during staging. The independent installed.json inventory lives alongside the setup directory. The check reads Windows Installer registration and the per-user Start shortcut, compares the installed files to cabinet hashes and checks the oversized model receipt. It does not activate the application or enumerate other programs.

~~~powershell
.local\py\python.exe -B -X utf8 packaging\audit.py .local\delivery\release-EXAMPLE
~~~

## Third-party components

[NOTICES.md](../packaging/NOTICES.md) is shipped with the application. GigaAM v4, E5, llama.cpp and the ONNX Runtime use MIT terms. MiniLM and [Gemma 4](https://ai.google.dev/gemma/docs/gemma_4_license) use Apache 2.0 terms. The included inference notice records the upstream quantization, revision and split. Qt, PySide6 and Shiboken use separate replaceable dynamic libraries. Their LGPL terms and source references accompany the installation. Python and PyTorch include their own license files and third-party notices. The [Microsoft runtime licensing terms](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files) apply to Visual C++ dependencies. No files are taken from System32. This package is for the owner's private local use. Distribution to others has not been cleared.

## Build evidence and limits

On 28 December 2026 Windows Code Integrity rejected a locally compiled unsigned launch executable and a trial self-extracting installer's transient executable. No policy changes or security exceptions were made. The signed embedded host then launched the inert application through both entry paths, with a mock user site and unrelated PYTHONHOME and PYTHONPATH. A worker thread successfully imported NumPy and ONNX Runtime during direct startup. The separate speech interpreter imported GigaAM, Torch and the safe tensor loader without creating a decoder. No Python bytecode cache appeared in the package.

An intermediate inert MSI with two earlier candidate language models contained 9,418 files across five cabinets. All extracted bytes matched staging. A subsequent small MSI verified the runtime prerequisite, per-user metadata and uninstall action sequencing. The actual oversized Gemma shard passed an isolated assembly and removal trial using the signed embedded Python host. Splitting took 4.8 s. Copying, assembling, independently rehashing and removing took 12.2 s. Five synthetic tests cover idempotence, corruption, unowned identical files, same-size changes and identical replacements. These trials did not exercise the microphone, input ownership, actual Start shortcuts or registry installation.

The first production-entry package used the source snapshot at `8a1add3`. Release `release-a959jm0k` contained 9,426 files across six cabinets. The MSI and cabinets occupied 6,995,735,440 bytes. Staging took 40.7 s, generation 69.4 s and verification 51.5 s. The complete process took 163.0 s. The independent installed inventory expects 9,425 files totaling 6,992,280,477 bytes plus a receipt. The MSI SHA-256 was `1b51880fb0147cd1d5d61fc358eddbe96114023dbaf106b9ef2ff4f6a423fa01`. Each subsequent build has a new ProductCode and its own inventory.

**Do not install that first package.** Windows Installer returned 1603 with error 1323 while costing the reserved DOS directory name AUX. Cabinet validation by itself had not detected this. The development tree remains unchanged. The packaged dependency directory is now .local/support in both path lists and the installed runtime inventory. A scan of 2,102 folder names and 14,858 long and short file names in the first MSI found only that conflict. The build now checks staged and MSI names for reserved words and invalid characters. Both launch paths and the separate speech process passed the isolated import check with the new directory.
