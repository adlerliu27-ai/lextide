# Third-party materials for the 0.11.0 candidate

The source tree contains references and selected upstream notices. Installing packages and distributing a frozen app are separate cases. The development build records wheel metadata in `licenses/components.json` and includes additional material under `licenses/supplemental`. A wheel's file list only reflects the files that its distribution registers.

| Distributions with no automatically collected notice | Matching material and scope |
| --- | --- |
| [pyobjc-core](https://pypi.org/project/pyobjc-core/13.1/), [pyobjc-framework-CoreML](https://pypi.org/project/pyobjc-framework-CoreML/13.1/), [pyobjc-framework-Vision](https://pypi.org/project/pyobjc-framework-Vision/13.1/) 13.1 | The MIT notice in each locked source archive matches the PyObjC text under both the Cocoa and Quartz wheel notice directories. The shared text is 1,249 bytes, SHA-256 `0ca04b07928d4872b9d9bb22187ca0426dd8bfab08f26eada0999a71dc81aaff`. Review any separate libffi material against the binary. The Apple frameworks are system components. |
| PySide6-Essentials, PySide6-Addons, shiboken6 6.12.0 | See the PySide license texts and copyright reference under `supplemental/pyside6-6.12.0`. Metadata lists LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only. Evaluate each actual Qt module, plugin and bundled codec separately. |

Before distributing binaries, reconcile the packaged components and notices, applicable corresponding source, replacement or relinking instructions and [Qt license conditions](https://www.qt.io/development/open-source-lgpl-obligations). External FFmpeg and ffprobe tools, Tesseract and its language data, and the optional Kokoro runtime and model files are installed separately. Qt Multimedia can still carry FFmpeg libraries inside the bundle. This mapping does not clear a binary for redistribution.
