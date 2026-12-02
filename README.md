<img src="assets/logo.svg" alt="DPL logo" width="128" height="128" />

# DPL — Daniel Publishing Language

**DPL** (`dpl`) is a zero-dependency Python declarative DSL for authoring and publishing structured legal, licence, and policy documents (`.dpl`).

> **The Twist:** One clean, human-readable `.dpl` source file compiles into **both** a publication-ready legal/policy document draft (**Markdown**, **HTML**, and real **PDF 1.4** via a pure-Python writer) **and** a machine-readable **JSON** representation of its permissions, obligations, and prohibitions — while catching logical contradictions before publication.

---

## Features

- **Zero runtime dependencies** — pure Python 3.10+ standard library (including a built-in PDF 1.4 generator).
- **Dual output** — human-readable drafts (`markdown`, `html`, `pdf`) and structured machine-readable `json` from a single source of truth.
- **Static validation (`dpl validate`)** — catches contradictions (e.g., permitting and forbidding the same right), missing required metadata, duplicate entries, and empty clauses.
- **Document comparison (`dpl compare`)** — diffs permissions, requirements, and prohibitions across two `.dpl` documents and flags direct compatibility conflicts.
- **Offline Explain Mode (`--explain`)** — walks through any `.dpl` file line-by-line in plain English without network access.

---

## Syntax

```dpl
# The Daniel Public License v6.7 written in DPL
license "Daniel Public License" {
    version 6.7
    author "Achilles"
    effective "2026-12-01"
    jurisdiction "International"
    spdx "DPL-6.7"

    permit {
        use
        modify
        distribute
    }

    require {
        attribution
        source_disclosure
    }

    forbid {
        proprietary_derivatives
    }

    clause "Scope" {
        "This license applies to all software and documentation distributed under these terms."
    }
}
```

Top-level blocks support `license`, `policy`, and `document`, optional metadata (`effective`, `jurisdiction`, `spdx`, `summary`, etc.), `clause` / `section` blocks, and `#` or `//` comments.

---

## Quick Install

```sh
curl -fsSL https://hub.mandrusia.tech/AchillesOrg/DPL/raw/main/install.sh | sh
```

## Installation

```bash
pip install -e .
```

Or run directly from source without installing:

```bash
PYTHONPATH=. python3 -m dpl.cli --help
```

---

## CLI Usage

```bash
# Validate a .dpl file (exits 0 if valid, non-zero with diagnostics if invalid)
dpl validate examples/dpl-6.7.dpl

# Compile to Markdown, JSON, HTML, or PDF
dpl compile examples/dpl-6.7.dpl --format markdown -o out/dpl-6.7.md
dpl compile examples/dpl-6.7.dpl --format json     -o out/dpl-6.7.json
dpl compile examples/dpl-6.7.dpl --format html     -o out/dpl-6.7.html
dpl compile examples/dpl-6.7.dpl --format pdf      -o out/dpl-6.7.pdf

# Compare two documents and detect compatibility conflicts
dpl compare examples/dpl-6.7.dpl examples/gpl3.dpl
dpl compare examples/dpl-6.7.dpl examples/mit.dpl

# Offline Explain Mode (line-by-line plain-English walkthrough)
dpl examples/dpl-6.7.dpl --explain
dpl explain examples/corporate_policy.dpl
```

---

## Examples

- [`examples/dpl-6.7.dpl`](examples/dpl-6.7.dpl) — The **Daniel Public License v6.7**, written in the Daniel Publishing Language.
- [`examples/gpl3.dpl`](examples/gpl3.dpl) — GNU GPL-3.0 modelled in DPL.
- [`examples/mit.dpl`](examples/mit.dpl) — MIT Licence modelled in DPL.
- [`examples/corporate_policy.dpl`](examples/corporate_policy.dpl) — Corporate data handling & acceptable use policy.

---

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

---

## Legal Disclaimer

Generated drafts are structured outputs created automatically from `.dpl` source files. They do **not** constitute legal advice and must be reviewed by qualified legal counsel before adoption or publication.
