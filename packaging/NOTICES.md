# Imperio desktop · private Windows installation

The local build includes the following third-party works. The listed upstream licenses apply to their respective components. Keep the notices with the binaries. The installation is intended for this device. No permission to publish the complete distribution is asserted.

* The windowed Windows host is the unmodified Python Software Foundation CPython 3.12.10 embedded GUI binary, locally named Imperio.exe. Its signature identifies the interpreter publisher. Imperio is independent of the PSF. See .local/py/LICENSE.txt and [CPython source](https://github.com/python/cpython/tree/v3.12.10).
* Qt, PySide6 Essentials and Shiboken 6.8.3 are unmodified dynamically linked libraries under LGPL 3.0. See LGPL-3.0.txt and GPL-3.0.txt. [Qt source](https://download.qt.io/archive/qt/6.8/6.8.3/submodules/) and [PySide source](https://code.qt.io/cgit/pyside/pyside-setup.git/tree/?h=v6.8.3). Replacement of these libraries and reverse engineering for debugging such changes are permitted.
* [GigaAM v4](https://huggingface.co/ai-sage/GigaAM-v4/tree/180301a192bb45bc2b2ca122e0d4aab24ffe7a96) includes the upstream modeling code, weights and tokenizers, under GigaAM.txt.
* [Multilingual E5 small](https://huggingface.co/intfloat/multilingual-e5-small/tree/614241f622f53c4eeff9890bdc4f31cfecc418b3) uses the MIT license. E5.txt is the [Microsoft UniLM project license](https://github.com/microsoft/unilm/tree/master/e5).
* [Multilingual MiniLM](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/tree/e8f8c211226b894fcb81acc59f3b34ba3efd5f42), SentencePiece and Hugging Face Tokenizers use Apache-2.0.txt. Engine and language model notices are in .local/desk-engine/LICENSES.
* PortAudio and ANTLR notices are in PortAudio.txt and ANTLR.txt. SoundFile's dynamic audio libraries include LGPL components. See LGPL-2.1.txt and .local/next-giga/packages/licensing/license_notes.md.
* runtime.json identifies the exact Python package releases. Distribution metadata and included notices accompany the packages under .local. The [pywin32](https://github.com/mhammond/pywin32/tree/b310) license is under .local/py/win32. [ONNX Runtime](https://github.com/microsoft/onnxruntime) notices are under .local/py/onnxruntime. PyTorch notices accompany the torch distribution under .local/lab.
* Windows and the [installed Microsoft Visual C++ x64 Runtime](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files) keep their own licensing terms. The installer does not copy files from Windows or change shared runtimes.

The MSI was built with [WiX Toolset](https://github.com/wixtoolset/wix3/releases/tag/wix3141rtm). The build tool itself is not installed.
