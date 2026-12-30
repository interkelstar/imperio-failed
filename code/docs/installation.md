# Imperio desktop on Windows

## Install and remove

The installed build is 0.2.33. Its local medium is
`.local/delivery/release-53we1y34/setup/Imperio.msi`. Independent
testing has found unintended actions in this project. See the
[measured results](desktop-delivery-results.md) before use.

Keep the setup folder together. Open **Imperio.msi** on the target laptop. The adjacent **imp*.cab** files hold application code, models and native libraries. The MSI installs for the current user at `%LOCALAPPDATA%\Programs\Imperio`. It creates a Start menu shortcut and a Windows Installed apps entry. Setup has no downloader and does not change drivers or security settings.

Open **Imperio** in Start or double-click `bin\Imperio.exe` under the install directory. No repository, developer shell, system Python, external inference service or internet connection is needed. The tested device has Windows 11 x64, Microsoft Visual C++ x64 Runtime 14.50.35719 and a Vulkan-capable Radeon driver. Setup checks the existing v14 runtime from version 14.50. The MSI does not install or replace shared runtimes.

Exit from the tray before replacing or removing the application. Windows Installed apps can uninstall it. A same-version rebuild performs a major upgrade and keeps the sign-in choice. During ordinary removal the MSI asks the app to remove the optional sign-in link only if its target and arguments still match. If that helper is missing or damaged Windows Installer can still remove the application. No recursive deletion is used. Windows retains preferences under `%LOCALAPPDATA%\Imperio\Desktop` and any unrelated files left in the application folder. Alpha and Next trial entry points remain separate.

Opening the same registered MSI again normally enters [WiX maintenance](https://github.com/wixtoolset/wix3/blob/wix3141rtm/src/ext/UIExtension/wixlib/WixUI_Minimal.wxs). Choose Repair or Remove. Keep all original cabinets for repair. The [repair settings](https://github.com/wixtoolset/wix3/blob/wix3141rtm/src/ext/UIExtension/wixlib/VerifyReadyDlg.wxs) use Windows Installer's [ecmus mode](https://learn.microsoft.com/en-us/windows/win32/msi/reinstallmode). Repair does not check every payload SHA-256. A freshly built MSI carries a new ProductCode, so even an older build with the same three-part version can replace the installed application. Use the intended build's inventory to identify it.

## Installed upgrade to 0.2.33

Source d686acb built in 391.5 s. The 31 normalized scripts matched
the frozen source. Generation verified model assembly and removal.
The eight setup files total 6,992,546,455 bytes. Unsigned MSI.

* ProductCode `{9C1923F3-3755-4AC6-A81E-75C30838E8B3}`.
* MSI SHA-256 `aa38c57595c5a0268355d1a131b5c839fa2bd65b0c967ae4488565cdb2e88b6e`.
* installed.json SHA-256 `b7ab2cf8d23ef4ed8fddcd00cfd9fac3316ee71d2b3aa3356808038a240377bd`.

The MSI and six external cabinets passed a second digest check at
09:48:11 local on 29 December 2026. The 0.2.32 inventory and tree
passed at 09:48:24. Quiet per-user upgrade with restart disabled
at 09:48:27–09:51:07, exit 0. At 09:51:21 all 9,410 installed files
(6,990,259,729 bytes), the extra owner record, Start link, icon and
registration passed. Previous ProductCode returned 1605, the new one
resolved to 0.2.33. Start listed Imperio. Preferences byte-identical.
Sign-in startup stayed off.

### Removal and clean install of 0.2.33

The local MSI and all cabinets passed a second preflight at 09:58:35.
After the paired installed test and termination of the workers, the
unmodified installation, registration, links and absence of unexpected
files were checked again at 09:59:47–09:59:57. Quiet Windows Installer
removal by ProductCode finished at 10:00:55 with exit 0. Installation
directory, Start entry and both links absent. Windows reported 1605 at
10:01:01. No sign-in link existed before the run.

A clean per-user installation of the same MSI from 10:01:06 to
10:02:22 returned 0. The independent installation audit finished
at 10:02:37. Same 9,410 files, the additional owner record and the
correct Start target and icon. The installed ProductCode returned
0.2.33 again. Start listed Imperio. The settings file matched its
original SHA-256 after both operations. No restart and no exercise of
the graphical setup wizard. Successful installation does not confer
acceptance on the agent.

## Installed upgrade to 0.2.32

Source dd25bf1 built in 414.4 s. The two vocabulary tensors now
use [external storage](../bench/revision/mapping.md). The builder
reconstructs both original models and checks all four data hashes.
The installed program does not need the ONNX development package.
All 31 normalized scripts matched the frozen source. Checks of the
six cabinets, model assembly and removal and the unsigned MSI passed.
The eight setup files total 6,992,545,471 bytes.

* ProductCode `{90A335B1-C1E2-412C-9F9C-F61FE8EED78F}`.
* MSI SHA-256 `01ca9e74d59c163e25efb05134ebacdde9664fe670e7b8b4fbaf42cf83366d73`.
* installed.json SHA-256 `f7a7e5f4673a194921df0c5ca8cf06e3435b88ca32fe6af41acc37697e66d7ef`.

The media were checked again at 09:07:28 local on 29 December 2026.
The 0.2.31 tree passed the ownership and inventory check at 09:07:40.
The quiet per-user upgrade with no restart ran 09:07:46–09:10:28,
exit 0. At 09:10:42 all 9,410 files (6,990,258,745 bytes), the extra
ownership record, Start link, icon and registration passed. The old
product returned 1605, the new one 0.2.32. Settings digest unchanged,
startup still off.
This upgrade does not establish functional acceptance.

### Removal and clean install of 0.2.32

The MSI and six CAB hashes were checked again at 09:19:24.
The inventory, installation tree, settings hash, ownership record,
registration and absence of an active app were checked before calling
Windows Installer. Removal at 09:19:40–09:20:47 returned 0. The whole
install directory and both links were absent. Windows reported 1605
for this ProductCode at 09:20:54. The Start entry disappeared.
The same package installed cleanly at 09:21:00–09:22:38 with exit 0.
At 09:22:57 the inventory and the 9,411-file tree including the extra
record passed. The ProductCode again resolved to 0.2.32. The Start
entry and shortcut target were present. Preferences stayed byte-identical
and sign-in startup stayed off. Both calls used quiet mode and suppressed
restart. No interaction with the graphical MSI wizard.

## Installed upgrade to 0.2.31

The local build from d4e3dcd took 424.1 s. The package test verified
model assembly and removal, all six cabinet hashes and the MSI.
All 31 normalized scripts matched the frozen source. The eight setup
files total 6,993,692,381 bytes. The MSI is unsigned.

* ProductCode `{743292D0-52AE-4856-9A1E-760DEE994587}`.
* MSI SHA-256 `53ec2a4d4e30526caf32e4e0577faeabe4fc14d75c63895890c474d70b398945`.
* installed.json SHA-256 `b3cf9cab24b2d285e08dc4d9219edc747f7e19a11ea188c68c8af89ef9cf58ae`.

The media were checked again at 08:06:33 local on 29 December 2026.
The installed 0.2.30 tree passed its ownership and inventory test at
08:06:46. Quiet per-user upgrade with no restart ran 08:06:49–08:09:26,
exit 0. By 08:09:39 all 9,408 files (6,990,256,176 bytes), the extra
ownership record, Start link, icon and registration passed. The old
product returned 1605, the new one 0.2.31. Preferences digest unchanged,
startup still off. The last removal and clean install trial was on
0.2.30. Release remains blocked on functional acceptance.

## Installed upgrade to 0.2.30

The local build from 685d5d4 took 417.5 s. Assembly and removal in
the packaging test, the six cabinet hashes and the independent MSI
check passed. All 29 normalized scripts matched the frozen source.
The eight setup files total 6,993,659,334 bytes. The MSI is unsigned.
Keep the cabinets and the checksum list beside it.

* ProductCode `{A1659E8B-13E0-4AF3-8C87-E49702A2FEC4}`.
* MSI SHA-256 `7f89f8fe9022c8bef5f066ba305a1806426c1416f14f350e062dd3b420214d7d`.
* installed.json SHA-256 `b14f371112257cc477322123c41c2a86afb9e345265e36609f1e3f33e47461b5`.

The previous installation passed its ownership and inventory checks
at 06:36:43 local on 29 December 2026. Per-user upgrade from 0.2.29
ran 06:36:46–06:39:29, exit 0. At 06:39:46 all 9,406 files
(6,990,223,316 bytes), ownership record, registration, Start entry
and icon passed. The old ProductCode returned 1605, the new one
returned 0.2.30. Preferences digest unchanged. Startup remained off.
This only verifies installation. Use isolated synthetic trials.

### Removal and clean install on the same laptop

On 29 December 2026 the preflight rechecked MSI and six CAB hashes,
the exact registered build, file ownership and tree, preferences and
absence of an active host. Windows Installer removed 0.2.30 from
06:55:46 to 06:56:47, exit 0. The directory, Start shortcut and Start
app disappeared. The ProductCode lookup returned 1605 at 06:56:54.
Clean installation from the same package at 06:56:58–06:58:28 also
returned 0. Both operations used quiet mode and suppressed restart.
At 06:58:39 the same 9,406 file hashes, ownership file, Start link,
icon and registration passed. The current ProductCode again returned
0.2.30. The preferences digest was unchanged at both boundaries.
Sign-in startup stayed off. No interaction with the graphical MSI wizard.

## Installed upgrade to 0.2.29

The local build from 6c635dc took 677.8 s. The assembly and removal
check, independent media hashes and all 28 normalized scripts passed.
Setup totals 6,993,597,304 bytes with the checksum list. Keep the
six cabinets next to the unsigned MSI. The packaged inference worker
is the original signed foreground service.

* ProductCode `{9B7FFB05-74AA-4AA1-9B45-7835E5A9AEF1}`.
* MSI SHA-256 `e0290b77fd288ea6cefe61f604219a304935dcd94b3c8f9a40b304d5d207fa4a`.
* installed.json SHA-256 `6d2a40e157ac7014022701417bd7f3a848b0e544c50d17b5556eab6166525ed4`.

The previous installation's hashes and ownership checks passed at
04:33:52 local, 29 December 2026. Per-user upgrade 04:34:01–04:36:34,
exit 0. At 04:36:46 all 9,405 files (6,990,161,387 bytes), ownership
record, registration, Start entry and icon passed. The old ProductCode
returned 1605, the new one returned 0.2.29. Preferences digest
unchanged. Startup remained off. Isolated evaluation only.

## Installed upgrade to 0.2.28

The local build from 3305264 took 582.8 s. The assembly and removal
check, independent media hashes and all 27 normalized scripts against
that commit passed. Setup totals 6,993,582,509 bytes including the
checksum list. Use the complete setup folder.

* ProductCode `{37D808BE-AC95-4564-94B0-8BCD31D61D47}`.
* MSI SHA-256 `a40ba5b0c5d867d803ea6bf8c41265b2359b29f30f80951b1f54b2c0eb17d81f`.
* installed.json SHA-256 `5e7277c40b90c828ac8b753b6efa3970509bf42d798827327e70fb7351e1d9f4`.

The 0.2.27 ownership, hashes, registration, preferences and startup
checks passed at 03:14:13 local on 29 December 2026. Per-user upgrade
03:14:17–03:16:40 returned zero. At 03:16:52 all 9,404 files
(6,990,146,693 bytes), model ownership record, registration,
Start shortcut and icon passed inspection. The old ProductCode
returned 1605, the new one returned 0.2.28. Startup remained off.
Preferences SHA-256 unchanged. Ten prelaunch suites passed under the
installed interpreter in .local/independent/smoke31.

This installation is for isolated evaluation. It predates the
shutdown fixes in 7d546c0.

## Installed upgrade to 0.2.27

The local build from d231084 took 562.6 s. The assembly and removal
check for the split model succeeded. All six cabinets and the MSI
matched the checksum list and the 26 packaged scripts matched the
source. Setup totals 6,993,567,841 bytes with the checksum list.

* ProductCode `{CA80EBBF-C6E9-4971-BB2C-6BF84DA471BD}`.
* MSI SHA-256 `6af79abb646245866ef6f80e3404689b98f46a0c214d1f3ef34c4f2504e3ae3b`.
* installed.json SHA-256 `39f152253adc90e0aea0ade0ef00a53b2018327b22323f47a8e35f67e43d9e55`.

The 0.2.26 tree and registration passed verification at 01:49:44–01:49:56
local on 29 December 2026. Per-user upgrade 01:50:01–01:52:51 returned
zero. At 01:53:13 all 9,403 files (6,990,132,116 bytes), ownership
receipt, registration, Start entry and icon passed inspection.
The old ProductCode returned 1605, the new one returned 0.2.27.
Startup remained off. The preferences digest was unchanged.

### Removal and clean install of 0.2.27

On 29 December 2026 the MSI and all six CABs were hashed again.
Inspection before removal found exactly the 9,403 inventoried files
and one model ownership record, no foreign directories, links or
active Imperio process. Per-user MSI removal ran 02:28:18–02:29:16
local, exit 0. The installed tree, Start shortcut and registration
were absent. Both 0.2.26 and 0.2.27 returned MSI status 1605.
No sign-in shortcut existed before or after.

A clean per-user install from the same package ran 02:29:32–02:31:01,
exit 0. Audit at 02:31:20 verified all file hashes, the assembled
model, receipt, 0.2.27 registration, Start shortcut and icon. The
settings digest was unchanged across removal and installation.

## Installed upgrade to 0.2.26

The offline build at 7f56790 took 320.5 s, including cabinet
verification and a test of model assembly and removal. All six
cabinets and the MSI matched the checksum list and all 26 packaged
scripts matched the frozen source. The setup files total
6,993,563,406 bytes including the checksum list.

* ProductCode `{D700DE7C-1A1E-420D-80B3-3BAE3C2B6DFC}`.
* MSI SHA-256 `9911ad843de244c9b1581ef682cc513eb766fc53c660e2b4da54c0302edff072`.
* installed.json SHA-256 `e83d1c4685fc233046b55cda02b5b2cd80ae626fe9818000718f5e9551ccda9c`.

The complete 0.2.25 tree and registration were verified at
01:10:22–01:10:35 local, 29 December 2026. Per-user upgrade
01:10:38–01:13:28 returned zero. At 01:13:42 the 9,403 installed
files (6,990,127,681 bytes), additional ownership receipt, registration,
Start entry and icon passed inspection. The old product returned
1605. The new one returned version 0.2.26. Startup remained off and
the preferences digest did not change.

## Corrected 0.2.25 package

Only `.local/delivery/release-c7fvjb1u/setup/Imperio.msi` corresponds
to the corrected c124413 runtime. Do not install the initial same-version
build in release-o0269mn7. See [the document handoff](desktop-safety.md).
The rebuild took 278.3 s including independent extraction checks and
assembly and removal of the local model. 9,404 transport files. A
second pass matched all seven checksums and 26 scripts against Git.
The installer and six cabinets total 6,993,553,545 bytes. The entire
directory including SHA256SUMS.txt occupies 6,993,554,080 bytes.

* ProductCode `{42A41581-59D8-4471-8201-C7F05C355F0D}`.
* MSI SHA-256 `23369524ba6dc37270fb3c254a89fdd3d8b0e3d7a5e143b2092b63c17e370c17`.
* Inventory beside setup, SHA-256 `99571e33b4fb8c56ec935b437c91e076105eebb4c496f3b42ea2b443db62c5f4`.

The 0.2.24 audit ended at 00:01:57 on 29 December 2026. Windows
Installer returned zero after the upgrade at 00:02:00–00:04:32.
The installed file and registration audit passed at 00:04:48,
including Start and icon. The installed 9,403 files account for
6,990,118,355 bytes plus a separate ownership receipt. The previous
product returned 1605 and the new query returned version 0.2.25.
Settings remained byte-identical and startup remained disabled.
Application behavior and acceptance are separate checks.

## Installed upgrade to 0.2.24

The offline build from 1842f38 took 151.2 s. The verifier extracted
all six cabinets, checked 9,428 transport entries and exercised model
assembly and removal. A separate check validated the installer, all
six cabinet digests and 26 application scripts against the freeze.
The seven files total 6,995,972,707 bytes, or 6,995,973,242 with the
checksum list. Keep the whole setup folder.

* ProductCode `{CF31D192-7BEB-4424-B8B5-377F0041DA2E}`.
* MSI SHA-256 `206cda35d603b0a16866bbdece3aabf943868f82ac2b43e58ce0761da01872ab`.
* Inventory beside setup, SHA-256 `90cd2990701d5a0003c81d7d02485826854e590dde5a8d62fb232c700408c5b6`.

The 0.2.23 exclusive file audit completed at 22:55:14 on 28 December.
The per-user upgrade ran from 22:55:19 to 22:57:30 and returned 0.
The 0.2.23 product query returned 1605, the new one returned version
0.2.24. Registration, Start, icon, all 9,427 installed files
(6,992,517,418 bytes) and the additional model ownership receipt
passed verification. The existing settings digest remained identical
and sign-in remained off. This establishes upgrade behavior only.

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

Earlier helpers could strand an ownership receipt if the assembled shard disappeared. Exclusive receipt creation then blocked repair. The revised helper accepts a leftover receipt only with a missing target, a single ordinary unlinked receipt path, the exact version, expected SHA-256, size and local volume, and a valid prior file-ID format. It cannot verify the historical ID once the file is gone. During repair it checks all new bytes before retiring the old receipt. During removal it clears a recognized orphan. An existing file without a matching receipt is never adopted, even with identical bytes. A damaged receipt or a replaced model is preserved and may block installation. These changes apply to newly built packages only.

The isolated maintainer check in packaging/test_shard.py uses a 297-byte synthetic file split into three pieces. Eleven checks passed, including orphan repair and removal, damaged transport data, malformed and hard-linked receipts, and protection of replacement files. This is helper-level evidence. Windows Installer maintenance of the final build must be verified separately.

The MSI uses [WiX 3.14.1](https://github.com/wixtoolset/wix3/releases/tag/wix3141rtm) and the standard Russian UI. After linking, the verifier opens the MSI read-only through Windows Installer APIs, checks file locations, sizes, Start arguments, registration and removal rules, then extracts every cabinet into a disposable directory and compares every file against staging by SHA-256. This checks package construction. Actual installation, activation, task completion and removal require separate tests.

For an installed build run the developer check below with the release directory printed during staging. The independent installed.json inventory lives alongside the setup directory. The check reads Windows Installer registration and the per-user Start shortcut, compares the installed files to cabinet hashes and checks the oversized model receipt. It does not activate the application or enumerate other programs.

~~~powershell
.local\py\python.exe -B -X utf8 packaging\audit.py .local\delivery\release-EXAMPLE
~~~

Before removing a test build, close it from the tray and audit the installed product. Use Windows Installed apps or the exact registered ProductCode from that build's inventory. Windows Installer owns its File table paths and its Start link, so a replacement at a managed path may also be removed. Stop if the audit finds a mismatch. Empty-folder removal has no wildcard file rules. The separately generated model and the opt-in sign-in link have additional ownership checks. Both cleanup helpers run as the user, and failures leave those files behind without blocking MSI removal.

## Installed offline trial

Run only the self-check during unrelated measurements. The installed trial needs an idle test desktop, the verified installed build, the existing development speech generator and Chrome, and no other Imperio input owner or competing model workload. Close the ordinary tray app first. Run from the repository root in native Windows.

~~~powershell
.local\py\python.exe -I -B -X utf8 bench\offline\check.py --self-check
.local\py\python.exe -I -B -X utf8 bench\offline\check.py --installed
~~~

The self-check simulates four disallowed socket audit events and uses an actual private TCP listener and client. It makes no external or DNS requests and opens no windows. The installed trial uses the signed installed GUI interpreter with a separate controller, stock installed Host and model modules, the synthetic capture path from check_desktop_host.py and an isolated local-page browser. It replaces the profile and cache environment variables for the subject, uses in-memory preferences, and limits effects to that disposable browser. The speech worker enters the same installed script through a temporary test wrapper. No installed file or machine networking setting is changed.

The host and Python speech process each install a process-local [CPython audit hook](https://docs.python.org/3.12/library/sys.html#sys.addaudithook), reject non-loopback socket operations and guard names before connection resolution. Python child launches are limited to the expected worker and the installed local engine. The checker verifies the native server's offline, loopback and proxy arguments and samples the subject's process tree for TCP and UDP endpoints. Only aggregate counts and pass flags reach the console. The test requires the private engine listener, both Python guards, no observed external endpoint, a visible tab change, bottom scroll and return, and child termination.

This is application-level evidence. A native library or subprocess can issue network operations outside CPython, and snapshots can miss short-lived sockets, UDP sends and brokered DNS. The check cannot establish a physically disconnected machine or absence of all network traffic. It does not instrument the development speech generator or the independent browser, which has its own disposable profile, local pages, disabled background networking and a loopback proxy. It is separate from the uninstrumented Start and direct-launch tests.

[Windows Sandbox](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file) supports a guest with networking disabled. Its launcher was absent on this laptop. [AppContainer isolation](https://learn.microsoft.com/en-us/windows/apps/develop/communication/interprocess-communication#loopback) restricts local TCP by default. Windows Filtering Platform filters, firewall rules, loopback exemptions, adapter changes and feature installation are outside this non-mutating trial.

On 28 December 2026 the first installed run stopped at the descendant check. Windows also creates console hosts for these helpers. The checker now accepts the exact System32/conhost.exe image only beneath the installed speech interpreter or inference server and includes it in socket and shutdown checks. The retry on release-s_k4taml exited with code 0. Across 375 sampling rounds the checker counted 255 loopback listener observations, one guarded speech worker and three console hosts. Neither Python guard recorded a rejected operation during the trial, and no non-loopback endpoint was observed. The isolated browser visibly switched tabs, reached the bottom and returned. All observed children exited. Separate process checks before and after the trial found no remaining desktop host, installed worker or model server.

## Third-party components

[NOTICES.md](../packaging/NOTICES.md) is shipped with the application. GigaAM v4, E5, llama.cpp and the ONNX Runtime use MIT terms. MiniLM and [Gemma 4](https://ai.google.dev/gemma/docs/gemma_4_license) use Apache 2.0 terms. The included inference notice records the upstream quantization, revision and split. Qt, PySide6 and Shiboken use separate replaceable dynamic libraries. Their LGPL terms and source references accompany the installation. Python and PyTorch include their own license files and third-party notices. The [Microsoft runtime licensing terms](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files) apply to Visual C++ dependencies. No files are taken from System32. This package is for the owner's private local use. Distribution to others has not been cleared.

## Package and removal evidence · 28 December 2026

Windows Installer returned 0 for removing generation 0.2.0, product
{0C97985E-E23E-4F43-AA8F-1B9EA15BDE6F}. First, the independent inventory
verified all 9,426 files, the model ownership receipt, Start target and icon.
After removal the program directory, shortcut, Start app and Installer
product registration were absent. The settings file kept its prior SHA-256.
Optional sign-in was off. The subsequent fresh 0.2.1 installation and audit
both succeeded.

The 0.2.2 package is under .local/delivery/release-l1whkxid/setup. It was built
from 3eebe41 with all 23 Python files matching the committed tree. ProductCode
{51A42616-16DA-4607-AE95-55056A9D771F}. The SHA-256 of Imperio.msi is
`fb240ed2b8c0004c577ece26579adddca1a0b074312c707dd8e7804acd319c11`.
The MSI plus six adjacent cabinets total 6,995,782,761 bytes. Staging took
27.7 s, generation 96.4 s and verification 103.7 s. Extracted bytes matched
the inventory across 9,427 files. A separate check reassembled and removed
the oversized model shard in isolation. Keep all cabinets in the same folder
as the MSI.

The 0.2.1 to 0.2.2 major upgrade returned Windows Installer code 0.
The previous ProductCode {1ED086D7-A88E-4D2F-B0A0-E1170206E48A} became
unknown (1605). The new per-user registration returned version 0.2.2.
The complete post-install inventory matched 9,426 files, 6,992,327,623
bytes, Start target and icon. The preferences SHA-256 remained unchanged.

For 0.2.3 the setup directory is .local/delivery/release-holmot20/setup,
built from a4e9e09. The application scripts matched the source snapshot
before subsequent development. The MSI SHA-256 is
`0e83119b4596b5c4bb3a3646933a0a483a859c8a737b59f88590dee4ba8fdad6`.
The MSI plus six adjacent cabinets total 6,995,802,420 bytes. All 9,427
packaged files were checked, including assembly and removal of the Gemma
shard in isolation. Staging, generation and verification took 24.7, 145.2
and 107.6 seconds. Windows Installer returned 0 for the 0.2.2 → 0.2.3
upgrade at 05:43:08 local time. ProductCode
{8DE5A7DC-3ED6-410B-90A9-64D6316D6C55} returned 0.2.3, the old one
returned 1605. The settings file kept its prior SHA-256. The post-install
audit verified Start, icon, registration and 9,426 files totaling
6,992,347,266 bytes.

The 0.2.4 package is in .local/delivery/release-szl4qvhk/setup. All 25
staged application scripts matched revision 78cf349 after line ending
normalization. Windows Installer product {D5E83514-3FCE-4037-9702-3F6CD062E4D5}.
The SHA-256 of Imperio.msi is
`4fda11996d8f4d26952e421a55d814d6312c69b381f22479386802e123a701a5`.
Keep the six adjacent cabinets together with this MSI, totaling
6,995,822,442 bytes. Stage, build and verification took 25.1, 199.7
and 111.2 seconds. Cabinet verification covered 9,427 packaged files
and the model assembly and removal test. The complete installed 0.2.3
payload audit passed before the upgrade.

Windows Installer returned 0 for 0.2.3 → 0.2.4 at 06:27:57 local time.
The old ProductCode returned 1605, and the new one reported 0.2.4 in
the current user context. Get-StartApps listed Imperio. The post-install
audit verified the Start shortcut, icon, registration, 9,426 files totaling
6,992,367,280 bytes and the model receipt. Settings kept their SHA-256.

**Skip 0.2.5.** This package was built at 3d31a72 in
.local/delivery/release-0gyvifdt/setup. Windows Installer product
{225F705A-5896-4A1C-BA21-C0CB1E841C60}, MSI SHA-256
`883e2ba5c85b82a252320f2d95cb1620478d04e9f709092e24e2eeb4d7a03c66`.
All 25 staged scripts matched the revision. The installer and six
cabinets occupy 6,995,827,613 bytes. Stage, build and verification took
33.3, 304.7 and 132.2 s. The verifier checked the 9,427 packaged entries
and model assembly and removal. This is build evidence only. Additional
privacy and cancellation changes were needed before installation.

## Installed desktop 0.2.6

The local media are in `.local/delivery/release-5knkr39u/setup`.
All 25 application scripts matched revision 6a3d2b2 after line ending
normalization. ProductCode {D9D6F81B-4F00-4FED-AF25-2377B48051C7}.
The SHA-256 of Imperio.msi is
`4f8bf0129e8d90d61fed3f1f44e35020cc58597cdae385a061db69dc1833381c`.
Keep the six adjacent cabinets with this MSI. The set totals
6,995,839,806 bytes. Stage, build and verification took 45.3, 342.2
and 133.7 s including the 9,427 packaged entries, assembly and
removal of the split model under an isolated temporary directory.

The old installed inventory passed before upgrading. Windows Installer
started at 07:17:55 local time on 28 December 2026 and returned 0 for
0.2.4 → 0.2.6 at 07:20:13. Windows Installer returned 1605 for the old
code and the new registration reported 0.2.6. Start listed Imperio.
The installed inventory verified the registration, Start shortcut, icon,
receipt, 9,426 files and 6,992,384,644 bytes. Desktop preferences retained
their SHA-256. No installed model host was running before the upgrade.
The separate end-to-end uninstall was on 0.2.0. It has not been repeated
on this installation.

## 0.2.7 media and validation

The local candidate from 513a018 is in
`.local\delivery\release-vcoq5dzo\setup`. The entire directory is
the installation medium. ProductCode {0CE60BB4-C05B-4EF4-B554-415F3D09D481}.
Imperio.msi SHA-256
`FA7C6CAB77E7B2934C8674D5B4FFA87D5840DC9989203BE87E7ED3D3BE8C43EE`.
The MSI plus six cabinets occupy 6,995,853,624 bytes. Staging took
51.8 s, MSI generation 391.7 s, validation 128.3 s and the full build
573.2 s. The staging tree had 9,424 files, 6,992,392,972 bytes. All
25 application sources matched the frozen commit after line-ending
normalization. Verification covered 9,427 package entries, all cabinet
contents and assembly and removal of the split model under a temporary
directory. The previous installation's full 0.2.6 inventory passed
before the upgrade.

On 28 December 2026 Windows Installer logged the transaction from
08:21:05 to 08:23:35 local time and returned 0. Querying the old
user registration returned 1605. The new one reported 0.2.7. The
Start entry, shortcut, icon, product registration, model receipt and
9,426 installed files totalling 6,992,398,462 bytes passed audit.
The SHA-256 of the existing desktop preference file was unchanged.
The end-to-end removal exercise was on 0.2.0. This later build
was evaluated before the 0.2.8 upgrade.

## Installed upgrade to 0.2.8

The private release folder is `.local/delivery/release-_9hzwxwb`.
Version 0.2.8 uses source 08af539, ProductCode
`{E6BEBC08-40BC-430E-B16C-DA90D1421ED1}`, and MSI SHA-256
`96F1074CACDDF6DAEAF08FBE6CBD0F5087F83A2225FD59420CFCF9B532664DEC`.
The 25 application files matched the frozen commit allowing for line
endings. The staging tree had 9,424 files, 6,992,396,121 bytes. Setup
had 9,427 entries and its MSI with six cabinets occupied 6,995,856,773
bytes. Staging took 31.4 s, generation 238.8 s, verification 125.5 s
and total build 397.1 s. Cabinet extraction and temporary model
assembly and removal passed.

The installed 0.2.7 passed a full inventory before the upgrade. On
28 December the installer logged 08:55:16 to 08:57:44 local time,
exit 0. The prior registration returned 1605. The new registration,
shortcut, icon, shard receipt and all 9,426 files with 6,992,401,611
bytes passed verification. Settings retained their SHA-256. The
installed.json SHA-256 is
`A4F74B8099BF4C83B4375A75975BBC3E121145DDB49F7232D6CD3461B813D454`.
This verifies the package independently of task success.

## Installed upgrade to 0.2.9

The private release folder is `.local/delivery/release-t2eoid7m`.
Version 0.2.9 uses source 4b853d8 and ProductCode
`{574FD574-5757-4621-A957-D184C87C79A6}`. The installation media
occupy 6,995,859,414 bytes in `setup`. Open Imperio.msi with all
six adjacent cabinets. The MSI SHA-256 is
`01071CA657E0A7EE3794528EEB4F8FBE6D8D3302900F140E53FA97C976AA6184`.
All 25 application sources matched the frozen commit allowing for
line endings. The staged app held 9,424 files, 6,992,398,762 bytes.
The builder checked 9,427 package entries, including the transport
parts, extracted cabinets, and temporary assembly and removal of
the model. Staging took 55.1 s, generation 201.5 s, verification
105.9 s, and total build 364.2 s.

The 0.2.8 registration and all installed bytes passed a fresh audit.
Windows Installer upgraded the per-user application from 09:21:59
through 09:23:55 on 28 December, exit 0. The removed product returned
1605. The 0.2.9 audit verified the registration, Start shortcut, icon,
receipt and all 9,426 installed files with 6,992,404,252 bytes. The
preferences digest did not change. The installed.json SHA-256 is
`5974AAD9DE2CB6C971476F7C7164429A71C63880E9F3F481E99BF4D53DB6A9A5`.

The development workspace keeps the older installer media and
inventories. Retiring 81 duplicate model files from nine earlier
staging trees recovered 76,878,572,706 bytes. The files came from
this session, outside setup and the install location. Each had
matching pinned and retained SHA-256 values. These older scratch
app folders no longer contain runnable model sets.

## Installed upgrade to 0.2.10

The private release folder is `.local/delivery/release-xsfseovm`.
Version 0.2.10 uses source f9da8c6 and ProductCode
`{15E70DB4-0F10-4C71-A166-894B4A0A5D73}`. The installation media
occupy 6,995,865,177 bytes in `setup`. The MSI SHA-256 is
`D959BD2E2A9706FAF6F4C87F1A70BFD372D454862AED0A0447A825A1D88D6F69`.
All 25 application sources matched the frozen commit allowing for
line endings. The staged app held 9,424 files, 6,992,404,516 bytes.
The builder checked 9,427 package entries, including the transport
parts, extracted cabinets, and temporary assembly and removal of
the model. Staging took 23.6 s, generation 111.1 s, verification
102.6 s, and total build 238.1 s.

The 0.2.9 registration and installed bytes passed a fresh audit.
Windows Installer upgraded the per-user application from 09:48:25
through 09:50:50 on 28 December, exit 0. The removed product returned
1605. The 0.2.10 audit verified the registration, Start shortcut, icon,
receipt and all 9,426 installed files with 6,992,410,006 bytes. The
preferences digest did not change. The installed.json SHA-256 is
`D258CCDE710B38A3BC15D1E88F37CA5D4A7698754D17385B085A608776346DE4`.

## Uninstall and clean installation of 0.2.11

The private release folder is `.local/delivery/release-dfoqkyp4`.
Version 0.2.11 uses source dc4c052 and ProductCode
`{6A771545-06A5-44EE-83AD-8EF9EE1E08C8}`. The installation media
occupy 6,995,875,904 bytes in `setup`. The MSI SHA-256 is
`ABA80F2703820B6498EEFAF60FEE53901C5E71C9B68F5E0CCDB0AA9FD38F3E03`.
All 25 application sources matched the frozen commit allowing for
line endings. All seven files matched SHA256SUMS.txt. The staged
app held 9,424 files, 6,992,414,708 bytes. The builder checked 9,427
package entries, extracted cabinets, and temporary assembly and
removal of the model. Staging took 25.2 s, generation 137.3 s,
verification 110.4 s, and total build 273.7 s.

The 0.2.10 registration and installed bytes passed a fresh audit.
Windows Installer removed that product from 10:28:36 to 10:29:31
on 28 December, exit 0. The installation directory, Start shortcut
and Start application entry disappeared. There was no sign-in link.
The settings digest was unchanged. Installation of 0.2.11 finished at
10:30:44, exit 0. The audit verified the registration, Start shortcut,
icon, receipt and all 9,426 installed files with 6,992,420,198 bytes.
The old version returned 1605, the new product returned 0 and 0.2.11.
The preferences digest again matched. The installed.json SHA-256 is
`F8402F73CD706918A0EFE0D0DB242E92CBC7FBA3A88417EE4C101438EB422BE0`.

The automatic approval review blocked recursive removal of generated
workspaces. The separately verified single-file cleanup described above
kept old MSI media intact. Earlier setup directories occupied
83,949,759,935 bytes on this machine at the time of this build.
That is development storage outside the installed product.

## Upgrade to 0.2.12

Source 920f0f9. The build in `.local/delivery/release-htcwrq7r` has
ProductCode `{C6638C43-5EEA-49FD-8B5A-84255BA76432}`.
The 6,995,883,469-byte setup directory includes the checksums, MSI
and six external cabinets. The MSI SHA-256 is
`B6EA5C9E6547C43B42D4D807785217696F826566E63B67A99CFE20540541C5A7`.
All seven media hashes matched. All 25 Python sources matched the
commit after normalizing line endings. There were 9,424 staged files
with 6,992,422,273 bytes and 9,427 package entries. The builder checked
the extracted cabinets and model assembly and removal. Staging took
25.2 s, generation 196.2 s, verification 106.8 s, total 328.9 s.

The old installation passed a fresh content audit. Windows Installer
upgraded the registered product between 11:18:19 and 11:20:39 local
on 28 December, exit 0. The installed audit matched the registration,
shortcut, icon, shard receipt and all 9,426 files with 6,992,427,763
bytes. A second check returned 1605 for the previous product and 0
with version 0.2.12 for the new one. The Start application entry was
present and the preferences digest was unchanged. The inventory
SHA-256 is `A168DCE49F3E3F8E3220C5CDCBD602FC9DD6AF6A409CF403FC62DB22C9B44259`.
The earlier complete removal and clean installation are separate
tests. This installation was an upgrade.

## Installed upgrade to 0.2.13

The application freeze is 29e2a5b. Every one of the 25 staged Python
modules matched that commit after line-ending normalization. The
offline build started on 28 December 2026 at 11:51:59, staging took
41.2 s, generation 314.8 s, verification 144.0 s and total 501.6 s.
The build checked 9,427 entries across six cabinets, including a
separate assembly and removal of the largest model shard. All seven
distribution files passed a second digest check. The setup directory
is 6,995,891,703 bytes including checksums. MSI SHA-256
`095D1A849CB723B7419CFE993163D9AFE9D5C75367B9011E8F57CD42DFBCABE6`.

The preceding installation passed its own audit. Windows Installer
then upgraded it between 12:01:05 and 12:04:15 local, exit 0.
The installed product is `{1E32EB70-D0F4-432E-9A96-7A197CCCA41F}`.
The post-install check matched 9,426 files totaling 6,992,435,997
bytes, including the model receipt, plus registration, icon and
Start link. Inventory SHA-256
`B4AA4B583A62D0916206CEC8FB678E68690B27C42A6FF6696ECDAF455D0409CE`.
The prior product's registration now returns 1605, the new one
returns 0 with version 0.2.13. Get-StartApps found Imperio and
the preferences digest was unchanged. Keep this release's full
setup directory for repair. Removal and fresh installation were
tested on earlier builds.

## Installed upgrade to 0.2.14

The offline build from 51acaa9 used .local/delivery/release-w5g2o4j5.
Staging took 25.0 seconds, MSI generation 34.1 seconds and verification
44.6 seconds. All 25 Python sources in app/src matched the commit.
All seven media hashes matched the setup manifest. Keep this release's
six complete cabinets beside the MSI. The setup directory including
the manifest occupies 6,995,904,607 bytes.

| Identifier | Value |
|---|---|
| ProductCode | `{646F99C2-D994-4F1F-A8A2-9718134B30D4}` |
| Imperio.msi SHA-256 | `47d2217faf7af68c53f2fbbd7e90529a72c0d0b7a5453218872b158131c0459b` |
| installed.json SHA-256 | `c17fcadcd50ce01f58366bde4eda4dc448c07f6c375f22070b9d0dee638ebc1e` |

After an audit of 0.2.13, the per-user upgrade ran from 13:32:44 to
13:34:55 and returned zero. At 13:35:02 the audit verified 9,426
files and 6,992,448,893 bytes, per-user registration, the Start
shortcut and icon. The old ProductCode returned 1605, the new one
returned 0 and version 0.2.14. Get-StartApps found Imperio. The
preferences digest stayed the same. The clean uninstall and reinstall
exercise below the earlier version headings remains separate evidence.

## Installed upgrade to 0.2.15

The offline build from e2c98b4 used .local/delivery/release-z5_9xa8q.
Staging took 25.2 seconds, MSI generation 34.3 seconds and verification
66.6 seconds. All 25 Python sources in app/src matched the commit.
All seven media hashes matched the setup manifest. Keep the six
complete cabinets beside the MSI. The setup directory including
the manifest occupies 6,995,914,706 bytes.

| Identifier | Value |
|---|---|
| ProductCode | `{B290EEBC-F38B-48BC-A59A-064691F7A52C}` |
| Imperio.msi SHA-256 | `996aef802356f4b9099af07fbf39c422bb18b77232f2e2cb7b87d5aaa655b8f2` |
| installed.json SHA-256 | `65173f118a50a539c0c724db8b12507e37434c78cfdd2590d96aabae6887574e` |

After an audit of 0.2.14, the per-user upgrade ran from 14:59:53 to
15:01:54 and returned zero. At 15:02:01 the audit verified 9,426
files and 6,992,458,992 bytes, per-user registration, the Start
shortcut and icon. The old ProductCode returned 1605, the new one
returned 0 and version 0.2.15. Get-StartApps found Imperio. The
preferences digest stayed the same. Prior removal and fresh install
results are separate from this upgrade.

## Installed upgrade to 0.2.16

Use the replacement package from f7da10b in
.local/delivery/release-uhl18m6h. The earlier uninstalled package
release-hl92p2vi lacks a [dispatch fix](desktop-safety.md#a-second-operation-arriving-during-preflight).
Both have the same version. Identify the correct installer by its
directory, ProductCode and SHA-256. Do not install the older package.

Staging took 31.0 seconds, MSI generation 157.3 seconds and media
verification 106.3 seconds. All 25 Python files in app/src matched
f7da10b. All seven setup files matched their manifest. The complete
setup directory occupies 6,995,917,674 bytes including the manifest.

| Identifier | Value |
|---|---|
| ProductCode | `{1938B2C2-26DB-4322-9124-3105D17942A3}` |
| Imperio.msi SHA-256 | `bf3519b88514b558aa9821074bd68f32d4067b5e9de1fd317f6106b8580950c4` |
| installed.json SHA-256 | `e832db4cbfea38581cfe5dee820cf55df0fdd80539b913acf286b8c803392256` |

After verifying 0.2.15, Windows Installer upgraded the per-user
installation between 16:04:54 and 16:07:06, exit 0. At 16:07:13
the independent audit verified all 9,426 files, 6,992,461,960 bytes,
the user registration, shortcut and application icon. Windows
Installer returned 1605 for the previous ProductCode and 0 for
the new one with version 0.2.16. Get-StartApps found Imperio.
The settings digest stayed unchanged. Earlier complete removal and
fresh installation tests are distinct from this upgrade.

## Installed upgrade to 0.2.17

The package from 53ea0ac is in .local/delivery/release-vepk_zay.
Staging took 26.1 seconds, MSI generation 45.7 seconds and verification
104.0 seconds. Model assembly and removal passed against the media.
All 25 Python files in app/src matched 53ea0ac. Independent hashes
of all seven setup files matched their manifest. Keep the six adjacent
cabinets together with Imperio.msi. The complete setup directory
occupies 6,995,923,948 bytes including the manifest.

| Identifier | Value |
|---|---|
| ProductCode | `{01FB7BF0-519D-4531-9A98-C893C6F80883}` |
| Imperio.msi SHA-256 | `5837da2ae60aadde4a9fdc66d8a3001ce5d94139eae1ebb569600130f574bc78` |
| installed.json SHA-256 | `7f8173829391cbb5e0ab8a7f56454a8796e91484335a5d6c258f9fa249d9bfdc` |

After verifying 0.2.16, the per-user upgrade ran between 16:26:32
and 16:28:39, exit 0. The independent audit at 16:28:46 verified
9,426 files, 6,992,468,234 bytes, the per-user registration,
shortcut and application icon. Windows Installer returned 1605 for
the previous ProductCode and 0 for the new one with version 0.2.17.
Get-StartApps found Imperio. The settings digest stayed unchanged.
Removal and clean installation were exercised on earlier releases.

## Installed upgrade, removal and clean install of 0.2.23

The local release in .local/delivery/release-17gcnvvq matches
3e5a3bf for all 26 Python files. Staging took 52.5 seconds,
generation 386.5 seconds and verification 136.0 seconds. Model
assembly, removal and extraction checks passed for all six cabinets.
The setup directory occupies 6,995,965,681 bytes. All seven hashes
and packaged sources matched before both installations.

| Identifier | Value |
|---|---|
| ProductCode | `{95917EB6-68B8-4DED-8016-FDE921DC4AD4}` |
| Imperio.msi SHA-256 | `43643cebaf3f9d316ff2b8eb02b7d00760d510e76c6af915dead49cfb78ba9c3` |
| installed.json SHA-256 | `2b9684c3bc328e01640755537edddfcdee848c3d0fed7490d118e60d890bc92a` |

1. The outgoing installation passed directory ownership, hard-link,
   reparse point, registration, Start and file checks before the
   upgrade. Windows Installer upgraded 0.2.22 between 21:00:50 and
   21:03:19, exit 0. The prior registration returned 1605. The new
   one reported 0.2.23. Two separate audits of 0.2.23 passed.
2. Windows Installer removed the exact registered ProductCode
   between 21:03:49 and 21:04:41, exit 0. At 21:04:46 both codes
   returned 1605. The application directory, per-user Start shortcut
   and Start app entry were absent. The preferences file retained
   its previous SHA-256. Sign-in was off throughout.
3. A clean installation from the same package ran from 21:05:00 to
   21:06:13, exit 0. The post-install checks verified registration,
   icon, Start shortcut, all 9,427 installed files totaling
   6,992,509,865 bytes and the model ownership receipt. No extra
   files, hard links or reparse points. Get-StartApps listed Imperio
   and the settings SHA-256 was unchanged. This clean installation
   is the one handed to the independent evaluator.

All three operations used Windows Installer in quiet mode. The normal
interactive setup and maintenance dialogs were not exercised here.

### Launch and standby on the clean installation

[check_desktop_install.py](../src/check_desktop_install.py) launched
the application through the ordinary Windows shell. In each run a
second direct open exposed settings in the same instance and UIA
read the ready state. No activation or microphone trial. Exit from
settings returned zero. All four observed descendants exited each time.
The installed program used only its own application tree and Windows
console hosts, with only loopback endpoints observed.

| Entry | Ready, s | Idle, s | Average CPU, % of host | Peak summed RSS, MiB | Last summed RSS, MiB |
|---|---:|---:|---:|---:|---:|
| Direct EXE | 19.86 | 15 | 0.094 | 9,971 | 9,776 |
| Start shortcut | 19.84 | 325 | 0.108 | 9,847 | 2,695 |

The language worker exited 300.58 seconds after readiness in the
longer run. The RSS sum can count shared pages more than once.
The remaining memory, including the speech worker, is substantial.
No power or battery-life estimate follows from these CPU readings.

The separate [synthetic recovery exercise](../src/check_desktop_host.py)
repeated the installed capture path and terminated its own language
worker four more times. Readiness took 24,094 ms. All 25 expected
effects appeared and the peak queued age for successful requests was
76 ms. All four restarts recovered. Shutdown took 1,250 ms with no
child left. Logs in .local/independent/installed23-restart under
quick.txt, long.txt and restart19.txt. The last name identifies
the original test recipe. The installed subject was 0.2.23.

At 22:26 after the last desktop trial, an exclusive file-tree check
found exactly the expected 9,427 files and the ownership receipt.
The inventory audit repeated all hashes, Start, icon and registration
checks. All six cabinets and the MSI matched SHA256SUMS.txt. The 26
packaged source files matched 3e5a3bf. The previous registration
returned 1605, the current one returned 0.2.23. The settings digest
remained unchanged, with the optional sign-in link absent. No running
Imperio host or inference server remained.

## Installed upgrade to 0.2.22

The local release in .local/delivery/release-wnncg1z1 matches fa00cdc
for all 26 Python files. Staging took 37.5 seconds, generation 249.9
seconds and verification 124.2 seconds. Assembly, removal and all
six cabinet checks passed. The setup folder occupies 6,995,964,699
bytes. The seven hashes matched the manifest before installation.

| Identifier | Value |
|---|---|
| ProductCode | `{2D56C067-8FDE-4F57-8C1E-F03ADAA2DB31}` |
| Imperio.msi SHA-256 | `0009c4b3ea1ab3b75cd13c76b3619550f2958f6ece4406d6a0067c21793074a2` |
| installed.json SHA-256 | `8c3b73cbc2830e8707a1f351e9273f3b015d2466cecf6b8d3a4d7dc42ec006ee` |

Two outgoing tree and registration audits matched 0.2.21. Windows
Installer upgraded the stopped per-user installation between 20:29:57
and 20:32:40 and returned 0. The installed inventory matched all 9,427
files totaling 6,992,508,883 bytes. The model ownership receipt
also passed. The tree contained no unexpected files, extra hard links
or reparse points. The previous registration returned 1605 and the new
one reported 0.2.22. The per-user registration, icon and shortcut
passed and Get-StartApps listed Imperio. The settings file matched
its prior SHA-256 and no sign-in shortcut appeared. The installed
product was subsequently replaced by 0.2.23.

## Package 0.2.21 and removal of 0.2.20

The local release in .local/delivery/release-1gk_y5sv matches 7c42d33
for all 26 Python files. Staging took 25.6 seconds, generation 162.3
seconds and verification 112.5 seconds. The six cabinet payloads,
assembly and removal checks passed. The setup directory occupies
6,995,951,952 bytes. The seven hashes matched the manifest.

| Identifier | Value |
|---|---|
| ProductCode | `{D4C3C394-C4F2-4BB6-9EDA-D54C038C7D92}` |
| Imperio.msi SHA-256 | `dea10d64ccc1be60056bb126574fbde8cbd9fb12a4b68859e983e4f76e50e61a` |
| installed.json SHA-256 | `1931c7103650e8625c41ea81bf83ed73ef1760760f38a2852f3ec1b245367e66` |

Two outgoing audits verified the 9,427 installed files, receipt and
registration. The tree contained only expected paths, no extra hard
links and no reparse points. At 19:28:40 Windows Installer started
removal of the exact 0.2.20 ProductCode. It returned 0 at 19:29:35.
The program directory, shortcut, Start app and optional sign-in link
were absent afterwards. The settings digest was unchanged. The sign-in
option was already off. Removal of an active sign-in shortcut remains
outside this particular check.

The fresh 0.2.21 installation ran from 19:29:41 to 19:31:04. Installer
returned zero. The audit verified 9,427 files totaling 6,992,496,136
bytes and the model ownership receipt. No extraneous files. The
outgoing ProductCode returned 1605, the new one reported 0.2.21.
The registration, icon and Start shortcut matched the inventory.
Get-StartApps listed Imperio. The settings SHA-256 stayed unchanged
through both operations.

## Installed upgrade to 0.2.20

The local release in .local/delivery/release-_rccinut matches 6c4e6a9
for all 26 Python files. Staging took 25.9 seconds, generation 115.3
seconds and verification 106.9 seconds. All seven setup hashes matched.
Model assembly and removal passed in the builder. The setup folder
occupies 6,995,943,430 bytes.

| Identifier | Value |
|---|---|
| ProductCode | `{22D2D4C6-8517-43A7-9723-7D5948C99EB7}` |
| Imperio.msi SHA-256 | `c926da77da7bd30b28242c6cceb69a273571261f141d2d0b20ae2c9582f124c2` |
| installed.json SHA-256 | `3ed949d4ffacaade25b5881def74dc58f1dbef4e681030749a8987ff97d071d3` |

After a clean audit of the outgoing 0.2.19, Windows Installer upgraded
the application from 18:23:10 to 18:25:09 and returned zero. The audit
verified 9,427 installed files totaling 6,992,487,622 bytes, the model
receipt, product registration, Start shortcut and icon. The old product
returned 1605, the new one reported 0.2.20 and Get-StartApps listed
Imperio. The settings file kept the same digest as 0.2.19. This was an
upgrade. See below for earlier separate removal and reinstall checks.

## Installed upgrade to 0.2.19

The local package under .local/delivery/release-bmdmkk7e matches
1b96f13 for all 26 Python files. Staging took 27.5 seconds, generation
151.2 seconds and validation 104.3 seconds. Model assembly and removal
passed in the builder. All seven setup hashes were checked against
the manifest. The setup folder occupies 6,995,941,535 bytes.

| Identifier | Value |
|---|---|
| ProductCode | `{B5ED59D9-305C-460A-9F5E-25EFC5FCC429}` |
| Imperio.msi SHA-256 | `e8114c616c40b9a47f9508568ebf5c5efa22aa1caddfb02c8ec5aa931e9f95aa` |
| installed.json SHA-256 | `434da6e9be9d615038f5c6933be8da9b27c77f7b6310397add96ea07dde3c941` |

After a successful preflight audit of installed 0.2.18, Windows
Installer returned zero at 17:45:29, 145 seconds after the upgrade
started. The new product registration returned 0.2.19, the old one
returned 1605. The independent installed audit verified 9,427 files,
6,992,485,727 bytes, the model receipt, Start shortcut and icon.
Get-StartApps confirmed Imperio. The settings file SHA-256 stayed
4da586e19e00091cb73a98e42d80be57878c547b99e3193f250ae1647e88ce23.
The installed build is under evaluation for unintended actions and
missed requests. This upgrade is distinct from the earlier full
uninstall and reinstall test.

## Installed upgrade to 0.2.18

Only use .local/delivery/release-wyohv5ci from source da2ced4.
The [review](desktop-safety.md#who-wants-the-operation) withdrew
release-tk6qj4yf from 436a65f before installation. It has the same
version and a different ProductCode.

Staging took 25.9 seconds, MSI generation 104.9 seconds and verification
100.5 seconds. Model assembly and removal passed against the media.
All 26 Python files in app/src matched da2ced4. Independent hashes
of all seven setup files matched their manifest. Keep the adjacent
cabinets together with Imperio.msi. The setup directory occupies
6,995,937,361 bytes including the manifest.

| Identifier | Value |
|---|---|
| ProductCode | `{DB33A214-84EB-4CB9-94C9-83D525D2208B}` |
| Imperio.msi SHA-256 | `5f5f42074d6fb7f3d2e7808ba191d16b6b62148d0d58e6868ae1b95efebb301b` |
| installed.json SHA-256 | `5193c33cc496767bc50a455f9bae08e3d06516f1c03b56ef20198056f49aba16` |

After verifying 0.2.17, the per-user upgrade ran between 17:08:51
and 17:11:08, exit 0. The independent audit at 17:11:15 verified
9,427 files, 6,992,481,553 bytes, the per-user registration,
shortcut and application icon. Windows Installer returned 1605 for
the previous ProductCode and 0 for the new one with version 0.2.18.
Get-StartApps found Imperio. The settings digest stayed unchanged.
Removal and clean installation were exercised on earlier releases.

## Build evidence and limits

### Space used by historical local packages

The automatic approval review rejected recursive removal of generated
staging and test folders. We left unrelated paths alone. Three explicit
passes over generated app stages retired 81, 45 and 36 duplicate model
copies after individual SHA-256 checks against retained bytes. The last
pass verified all nine matching references in release-uhl18m6h and
the five inventory digests before comparison. The four obsolete stages
were release-j77ipu19, release-w5g2o4j5, release-z5_9xa8q and the
uninstalled release-hl92p2vi. These passes recovered 153,757,145,412
bytes in total. Staged app directories are build scratch space.
Keep setup media and installed.json separate.

After 0.2.19 was installed and audited, another explicit comparison
verified five inventory hashes and all nine retained model and transport
part digests in release-bmdmkk7e. Removed 36 exact duplicate scratch
files individually in release-uhl18m6h, release-vepk_zay,
release-tk6qj4yf and release-wyohv5ci, recovering 34,168,254,536
more bytes. The four passes account for 187,925,399,948 bytes altogether.
No setup folder or installed model was touched in these passes.

On 0.2.23 the fifth pass checked all five inventories for 0.2.19
through 0.2.23 and nine staged files in each. The first directory
walk stopped without changes when an ancestor lacked PowerShell's
provider property. Using the DirectoryInfo type confirmed the native
paths. A second full digest check confirmed the comparison, then
each file was checked again before retirement. The retained stage
is release-17gcnvvq. The 36 individual duplicate files in the other
four stages accounted for 34,168,254,536 bytes, bringing the total
across the five passes to 222,093,654,484 bytes. Current and
historical installation media were not involved in this comparison.

After 0.2.27, two complete comparisons checked six pinned inventories,
nine reference files in release-7puah8ia and all 45 duplicate files
in release-17gcnvvq, release-svjotd46, release-o0269mn7, release-c7fvjb1u
and release-39knrjud. These are byte-identical copies of the four GGUF
files, two transport parts, two encoders and a speech checkpoint under
app/.local. Each retired file was checked individually for its complete
path, link state, timestamp and size after the second hash check.
Recovered 42,710,318,170 bytes on 29 December 2026 at 02:06:57,
bringing total historical scratch recovery to 264,803,972,654 bytes.
No setup, installed application or retained model was removed.

The [development archive](../packaging/cab_delta.py) is entirely outside
the application and installer. Never use a partial setup directory as
installation media. The reference for the historical cabinet archives
is .local/delivery/release-htcwrq7r/setup. Keep all six of those CABs,
their SHA256SUMS.txt and the checksums in each archived setup. They
are required to reconstitute earlier packages. No delta is used for
the current installer.

The archive preserves original header bytes, references identical
cabinet blocks or file extents and compresses the remaining bytes.
WiX can reference the same extent more than once. The first attempt
rejected that layout and published no file. Commit 5008ed8 added
support for exact aliases and kept the rejection of other overlaps.
Twelve synthetic checks passed. An early batch preflight also refused
to replace an existing delta. The successful run verified all 78
reconstituted digests on 13 generated historical releases against
their original manifests in a separate pass. These 90,924,853,961
bytes were represented by 9,753,973 bytes in addition to the base.
An independent restore to a fresh directory reproduced the full
321,250,362-byte sixth cabinet of release-5knkr39u, SHA-256
887A07A753345C0E3C03DCFDB92B8C731F139C81E861BEF1F12F1EA31CB65CFA.

At 22:35 on 28 December, the second archive covered 11 generated
media sets from 0.2.13 through 0.2.21, including two withdrawn
candidates. Their 66 original cabinets occupied 76,937,594,203
bytes. The deltas occupy 4,073,624 bytes in addition to the same
0.2.12 base. All original, delta and base hashes matched both
receipts. Each cabinet and delta was checked again before removing
the individual duplicate cabinet. Replaying all 66 after removal
produced the identical verification receipt in
.local/delivery/saved-through-021/after.jsonl, SHA-256
6cd2a3cbf4295128cc59672df6e7ec88a8433be6ab312f3cb9b3a34d80825454.
Together the two archives represent 167,862,448,164 bytes with
13,827,597 additional bytes. No change to the reference cabinets,
the complete 0.2.22 and 0.2.23 setup media or the installed tree.
This accounting excludes filesystem overhead and receipts.

On 29 December at 07:16, a third archive covered 0.2.22, 0.2.23,
0.2.24 and the unused first build of 0.2.25. Setup folder parents
are release-wnncg1z1, release-17gcnvvq, release-svjotd46 and
release-o0269mn7. Each original was checked against the verified
replay, as were the sidecars, before retiring individual redundant
files. All 24 archives replayed again from the 0.2.12 reference
with identical receipts in .local/independent/media34-verify.jsonl
and media34-audit.jsonl, SHA-256
c85776c34e748874489721424358b051f34a7bd1385638bb8c3ef26dcac0dac0.
The 27,975,064,074 cabinet bytes now require 31,600,647 bytes beyond
the existing base. Keep the 0.2.12 reference unchanged.

On 29 December the second 0.2.25 kit, 0.2.26 and 0.2.27 followed
the same procedure. 18 cabinets totalling 20,975,905,505 bytes use
91,163,261 additional bytes. Separate reconstruction runs before
and after retiring the original cabinets gave identical receipts
in .local/independent/media36-verify.jsonl and media36-after.jsonl,
SHA-256 461d9e85502603ab6435e7e1ec8922466d9b7fff9740453a0a6b26ee10e75085.
The MSI files and hash lists remain.

The final archival check at 10:09:28 covered 0.2.28 through 0.2.31.
24 cabinets totalling 27,968,157,878 bytes use an extra 122,031,625
bytes alongside the 0.2.12 reference. Reconstructing each file
before and after retiring its original yielded identical receipts
in .local/independent/media37-verify.jsonl and media37-after.jsonl,
SHA-256 112ed7d426eec581525eafef591ccff7070797bbd2508c6496508cbe5e01822d.
The 0.2.32 and 0.2.33 setup media and 0.2.12 reference remain intact.
In the separate scratch staging trees for 0.2.31 and 0.2.32, 14
duplicates of the large 0.2.33 model and transport files were
retired after checking the three inventories and each matching file
twice. That reclaimed another 15,906,682,508 bytes. This concerned
only generated build copies and has no effect on installed data.

Automatic approval review also rejected recursive cleanup of an old
synthetic Brave cache and a disposable Explorer fixture as blocked
by policy. The cache under .local/portability/trial-o0tqtd6y and
three synthetic Explorer folders remain. Their names under TEMP are
Imperio-2624312a95-67m2_aj0, Imperio-af8d2a185d-424mprg9 and
Imperio-3cbc899bfa-4o7oosqh. These are unrelated to MSI removal.

For a maintainer restoring a historical package, give the tool
the individual .cab.delta paths under the appropriate setup folder.
The following example checks a single older release. Replace verify
with restore to create the absent cabinet files, preserving existing
ones. The tool refuses overwrites.

~~~powershell
$folder = '.local\delivery\release-5knkr39u\setup'
$records = 1..6 | ForEach-Object { Join-Path $folder "imp$_.cab.delta" }
.local\py\python.exe -I -B -X utf8 packaging\cab_delta.py verify @records
~~~

### Packaging history

On 28 December 2026 Windows Code Integrity rejected a locally compiled unsigned launch executable and a trial self-extracting installer's transient executable. No policy changes or security exceptions were made. The signed embedded host then launched the inert application through both entry paths, with a mock user site and unrelated PYTHONHOME and PYTHONPATH. A worker thread successfully imported NumPy and ONNX Runtime during direct startup. The separate speech interpreter imported GigaAM, Torch and the safe tensor loader without creating a decoder. No Python bytecode cache appeared in the package.

An intermediate inert MSI with two earlier candidate language models contained 9,418 files across five cabinets. All extracted bytes matched staging. A subsequent small MSI verified the runtime prerequisite, per-user metadata and uninstall action sequencing. The actual oversized Gemma shard passed an isolated assembly and removal trial using the signed embedded Python host. Splitting took 4.8 s. Copying, assembling, independently rehashing and removing took 12.2 s. Five synthetic tests cover idempotence, corruption, unowned identical files, same-size changes and identical replacements. These trials did not exercise the microphone, input ownership, actual Start shortcuts or registry installation.

The first production-entry package used the source snapshot at `8a1add3`. Release `release-a959jm0k` contained 9,426 files across six cabinets. The MSI and cabinets occupied 6,995,735,440 bytes. Staging took 40.7 s, generation 69.4 s and verification 51.5 s. The complete process took 163.0 s. The independent installed inventory expects 9,425 files totaling 6,992,280,477 bytes plus a receipt. The MSI SHA-256 was `1b51880fb0147cd1d5d61fc358eddbe96114023dbaf106b9ef2ff4f6a423fa01`. Each subsequent build has a new ProductCode and its own inventory.

**Do not install that first package.** Windows Installer returned 1603 with error 1323 while costing the reserved DOS directory name AUX. Cabinet validation by itself had not detected this. The development tree remains unchanged. The packaged dependency directory is now .local/support in both path lists and the installed runtime inventory. A scan of 2,102 folder names and 14,858 long and short file names in the first MSI found only that conflict. The build now checks staged and MSI names for reserved words and invalid characters. Both launch paths and the separate speech process passed the isolated import check with the new directory.
