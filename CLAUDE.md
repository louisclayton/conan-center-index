# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository Overview

**Conan Center Index (CCI)** is a curated collection of 1,900+ Conan 2 recipes for the JFrog ConanCenter package repository. Each recipe defines how to build, package, and distribute a C/C++ library.

## Build & Test Commands

Work from the recipe folder (e.g., `recipes/<package>`):

```bash
# Build and test a specific version
conan create all/conanfile.py --version=<version>

# Build with options
conan create all/conanfile.py --version=<version> -o "*/*:shared=True"
conan create all/conanfile.py --version=<version> -s build_type=Debug

# Test package separately (after export)
conan test all/test_package/conanfile.py <package>/<version>
```

## Recipe File Structure

```
recipes/<package>/
├── config.yml              # Maps versions to recipe folders
└── all/                    # Recipe implementation folder (default name)
    ├── conanfile.py        # Main recipe definition
    ├── conandata.yml       # Source URLs, SHA256 checksums, patches per version
    ├── patches/            # Patch files (optional)
    └── test_package/       # Validation tests
        ├── conanfile.py    # Test consumer
        ├── CMakeLists.txt  # Test build config
        └── test_package.cpp
```

## Key Files

**config.yml**: Version-to-folder mapping. Most recipes use a single "all" folder for all versions.

**conandata.yml**:
- `sources`: Download URLs (with mirrors) and SHA256 for each version
- `patches`: Per-version patch files with optional `patch_os`, `patch_type`, `patch_source` metadata

**conanfile.py**: Recipe implementation using Conan 2 APIs:
- Build system helpers: `CMakeToolchain`, `AutotoolsToolchain`, `MesonToolchain`, `MSBuildToolchain`
- Common methods: `source()`, `generate()`, `build()`, `package()`, `package_info()`
- Components defined in `package_info()` for granular dependency linking

## Build System Templates

Templates available in `docs/package_templates/`:
- **cmake_package** - CMake-based projects
- **autotools_package** - Autotools (configure/make)
- **meson_package** - Meson build system
- **msbuild_package** - MSBuild/Visual Studio projects
- **header_only** - Header-only libraries
- **prebuilt_tool_package** - Pre-compiled tools

## Contributing Guidelines

- **One recipe per PR** - multi-recipe changes require prior discussion via issue
- **GitFlow model** - branch from `master` as `package/xxx` or `feature/xxx`
- **Add only latest version** initially when creating new recipes
- **Test locally** with at least one configuration before submitting
- **Match upstream defaults** - options should reflect the original project's defaults
- **Patches**: Prefer submitting fixes upstream first; apply patches only when necessary
- **CLA required** - sign the Contributor License Agreement before PR acceptance
- **PR limits**: Max 30 open PRs with auto-CI, max 50 total open PRs per contributor

## Common Recipe Patterns

Standard options most recipes support:
- `shared`: Build as shared library (default: False)
- `fPIC`: Position-independent code (default: True, removed on Windows)

Package info components pattern:
```python
def package_info(self):
    self.cpp_info.components["libfoo"].libs = ["foo"]
    self.cpp_info.components["libfoo"].set_property("pkg_config_name", "foo")
```

## Documentation

- `docs/developing_recipes_locally.md` - Local development workflow
- `docs/adding_packages/README.md` - Complete guide for new contributors
- `docs/adding_packages/conandata_yml_format.md` - YAML metadata format
- `docs/faqs.md` - Common questions and answers
- `docs/review_process.md` - How PRs are validated and merged
