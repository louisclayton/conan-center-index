# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository Overview

Conan Center Index (CCI) is the official source repository for ConanCenter — the central package repository for the Conan C/C++ package manager. It contains ~1900+ recipes for building and packaging open-source C/C++ libraries. Recipes are contributed via PRs, validated by CI, and published to ConanCenter upon merge.

## Recipe Structure

Each package lives under `recipes/<package_name>/` with this layout:
```
recipes/<package_name>/
  config.yml              # Maps versions to recipe folders
  all/                    # Default recipe folder (preferred)
    conanfile.py          # Main recipe (ConanFile subclass)
    conandata.yml         # Source URLs, SHA256 checksums, patch references
    patches/              # Patch files for upstream sources
    test_package/         # Minimal test to verify headers/libs link correctly
      conanfile.py
      CMakeLists.txt
      test_package.cpp
```

When a single `conanfile.py` can't handle all versions, recipes split into version-specific folders (e.g., `1.x.x/`, `3.x.x/`), each referenced in `config.yml`.

## Key Commands

Work from the `recipes/<package_name>/` directory:

```bash
# Build and test a package (full workflow)
conan create all/conanfile.py --version=<VERSION>

# Build with specific options/settings
conan create all/conanfile.py --version=<VERSION> -o "&:header_only=True"
conan create all/conanfile.py --version=<VERSION> -s build_type=Debug -o "*/*:shared=True"

# Test a previously exported package
conan test all/test_package/conanfile.py <package_name>/<VERSION>
```

There is no repo-wide build, lint, or test command. Each recipe is independent and self-contained.

## Contribution Rules

- **One recipe per PR.** Each PR may only modify files within a single `recipes/<name>/` folder.
- **Version bumps** that only touch `config.yml` and `conandata.yml` get a faster review process.
- New versions go at the **top** of `config.yml` and `conandata.yml`.
- Recipes require `required_conan_version = ">=2.1"` (Conan 2.x only, no Conan 1.x support).
- Use tools from `conan.tools.*` (CMake, Meson, AutotoolsToolchain, etc.), not legacy helpers.
- `test_package/` must be minimal (<15 lines) — verify headers and linkage only, no networking/GUI/servers.
- Patches undergo strict review. Prefer submitting fixes upstream first.

## Code Style

Defined in `.editorconfig`:
- Python: 4-space indent, max 200 char lines
- YAML: 2-space indent
- UTF-8, LF line endings, trim trailing whitespace
- Patch/diff files: do not trim trailing whitespace

## Recipe Conventions

- Versions in YAML files must be quoted strings: `"1.2.3"`
- Source URLs should include mirrors as a list when available
- `conandata.yml` patches need `patch_file`, `patch_description`, and `patch_type` fields
- Package names are lowercase, matching upstream naming when possible
- Standard options: `shared=False` (default), `fPIC=True`, `header_only=False`
- Do NOT package CMake find modules or pkg-config files — use Conan generators instead
- License must be specified in SPDX format

## CI/CD

CI builds 30+ binary configurations per library (Windows MSVC, Linux GCC, macOS Apple-Clang across architectures and build types). Linter checks and hooks run automatically on PRs. There are no local CI simulation tools in the repo.

## Useful Documentation

- `docs/adding_packages/` — comprehensive guide for recipe authoring
- `docs/package_templates/` — starter templates for CMake, Autotools, Meson, header-only, MSBuild
- `docs/developing_recipes_locally.md` — local development commands
- `docs/bump_version.md` — how to add new versions to existing recipes
- `docs/faqs.md` — 40+ common questions answered
- `docs/review_process.md` — PR review and merge workflow
