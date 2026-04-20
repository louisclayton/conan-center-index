# FAXPP Conan Recipe Design

**Date:** 2026-04-20  
**Package:** faxpp 0.4  
**License:** Apache-2.0  
**Source:** https://sourceforge.net/projects/faxpp/files/faxpp/

---

## Overview

Add a new Conan Center Index recipe for FAXPP (Fast XML Pull Parser), a pure C library with no external dependencies. Version 0.4 only (latest and only release worth packaging). Build system is Autotools with a pre-generated `configure` script; we run `autoreconf` to regenerate it from `configure.in` for correctness.

---

## Recipe Structure

```
recipes/faxpp/
  config.yml
  all/
    conanfile.py
    conandata.yml
    test_package/
      conanfile.py
      CMakeLists.txt
      test_package.c
```

`config.yml` maps version `"0.4"` to the `all/` folder.

---

## `conandata.yml`

```yaml
sources:
  "0.4":
    url: "https://sourceforge.net/projects/faxpp/files/faxpp/0.4/faxpp-0.4.tar.gz/download"
    sha256: "21767548e74442529d5761c71f5fe5dfbd98730e73a739ef47c5b60098b0906a"
```

No patches required.

---

## `conanfile.py`

### Metadata

- `name = "faxpp"`
- `license = "Apache-2.0"`
- `homepage = "https://sourceforge.net/projects/faxpp/"`
- `url = "https://github.com/conan-io/conan-center-index"`
- `description = "Fast XML Pull Parser"`
- `topics = ("xml", "parser", "pull-parser")`
- `package_type = "library"`

### Settings & Options

- `settings = "os", "compiler", "build_type", "arch"`
- `options = {"shared": [True, False], "fPIC": [True, False]}`
- `default_options = {"shared": False, "fPIC": True}`
- `implements = ["auto_shared_fpic"]`

### Tool Requirements

- `autoconf` — to run `autoreconf`
- `automake` — required by autoreconf
- `libtool` — required by autoreconf (project uses `AC_PROG_LIBTOOL`)
- `pkgconf` — standard CCI Autotools requirement

### Build

1. `autoreconf --force --install` in the source folder
2. `AutotoolsToolchain` generates `./configure` arguments from Conan settings
3. `Autotools.configure()` + `Autotools.make()` + `Autotools.install()`
4. No FAXPP-specific configure flags — `--enable-debug`/`--enable-profile` are superseded by Conan's `build_type` setting and `AutotoolsToolchain` compiler flag injection

### `package()`

- Copy `LICENSE` → `self.package_folder/licenses/`
- Remove `.la` files from `lib/`
- Call `fix_apple_shared_install_name()` for macOS relocatability

### `package_id()`

Delete `compiler.cppstd` and `compiler.libcxx` from the package ID — FAXPP is a pure C library and these settings are irrelevant.

### `package_info()`

- `self.cpp_info.libs = ["faxpp"]`

---

## `test_package/`

A minimal test verifying headers are found and the library links:

- **`test_package.c`**: Creates and frees an `FAXPP_Parser` instance (~10 lines, pure C)
- **`CMakeLists.txt`**: `find_package(faxpp)`, links `faxpp::faxpp`
- **`conanfile.py`**: `CMakeDeps` + `CMakeToolchain` generators; `cmake.configure/build/test`

---

## Platform Support

- **Linux**: Full support
- **macOS**: Full support (with `fix_apple_shared_install_name`)
- **Windows**: Not explicitly blocked, not explicitly supported; Autotools on Windows requires MSYS2 and is outside scope

---

## Out of Scope

- Older versions (0.1, 0.2, 0.3)
- Windows MSYS2 toolchain support
- Exposing debug/profile build options (handled by `build_type`)
