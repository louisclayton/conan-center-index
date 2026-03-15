from conan import ConanFile
from conan.tools.gnu import Autotools, AutotoolsToolchain
from conan.errors import ConanInvalidConfiguration
from conan.tools.layout import basic_layout
from conan.tools.apple import XCRun
from conan.tools.files import copy, get, replace_in_file, rmdir, rm
from conan.tools.build import cross_building
from conan.tools.env import VirtualBuildEnv
from conan.tools.microsoft import is_msvc
from conan.tools.scm import Version
import os
import platform

required_conan_version = ">=1.55.0"


class GccConan(ConanFile):
    name = "gcc"
    description = (
        "The GNU Compiler Collection includes front ends for C, "
        "C++, Objective-C, Fortran, Ada, Go, and D, as well as "
        "libraries for these languages (libstdc++,...). "
    )
    topics = ("gcc", "gnu", "compiler", "c", "c++")
    homepage = "https://gcc.gnu.org"
    url = "https://github.com/conan-io/conan-center-index"
    license = "GPL-3.0-only"
    settings = "os", "compiler", "arch", "build_type"

    def configure(self):
        if self.settings.compiler in ["clang", "apple-clang"]:
            # Can't remove this from cxxflags with autotools - so get rid of it
            del self.settings.compiler.libcxx
            
        # https://github.com/gcc-mirror/gcc/blob/6b5248d15c6d10325c6cbb92a0e0a9eb04e3f122/libcody/configure#L2505C11-L2505C25
        del self.settings.compiler.cppstd

    def build_requirements(self):
        if self.settings.os == "Linux":
            # binutils recipe is broken for Macos, and Windows uses tools
            # distributed with msys/mingw
            # For GCC < 5.0, use system binutils to avoid C runtime object path issues
            if Version(self.version) >= "5.0":
                self.tool_requires("binutils/2.42")
        self.tool_requires("flex/2.6.4")

    def requirements(self):
        # GCC 4.x requires era-appropriate dependency versions
        if Version(self.version) < "5.0":
            self.requires("mpc/0.8.1")
            self.requires("mpfr/2.4.2")
            self.requires("gmp/4.3.2")
            self.requires("isl/0.12.2")
            self.requires("cloog/0.18.1")
        else:
            self.requires("mpc/1.2.0")
            self.requires("mpfr/4.2.0")
            self.requires("gmp/6.3.0")
            self.requires("isl/0.26")
        self.requires("zlib/[>=1.2.13 <2]")

    def package_id(self):
        del self.info.settings.compiler

    def validate_build(self):
        if is_msvc(self):
            raise ConanInvalidConfiguration("GCC can't be built with MSVC")

    def validate(self):
        if self.settings.os == "Windows":
            raise ConanInvalidConfiguration(
                "Windows builds aren't currently supported. Contributions to support this are welcome."
            )
        if self.settings.os == "Macos":
            if self.settings.arch != "x86_64":
                # Only Intel macOS is supported, not Apple Silicon
                raise ConanInvalidConfiguration(
                    "macOS builds are only supported on Intel (x86_64) architecture. "
                    "Apple Silicon (ARM64) is not currently supported."
                )
            # Warn about case-sensitive filesystem requirement
            self.output.warning(
                "Building GCC on macOS requires a case-sensitive filesystem. "
                "If the build fails with 'redefinition of enumerator' errors in options.h, "
                "you need to build on a case-sensitive APFS volume. "
                "See: https://gist.github.com/scottsb/479bebe8b4b86bf17e2d"
            )
        if cross_building(self):
            raise ConanInvalidConfiguration(
                "Cross builds are not current supported. Contributions to support this are welcome"
            )

    def layout(self):
        basic_layout(self, src_folder="src")

    def generate(self):
        # Ensure binutils and flex are on the path.
        # TODO: Remove when conan 2.0 is released as this will be default behaviour
        buildenv = VirtualBuildEnv(self)
        buildenv.generate()

        tc = AutotoolsToolchain(self)
        tc.configure_args.append("--enable-languages=c,c++,fortran")
        tc.configure_args.append("--disable-nls")
        tc.configure_args.append("--disable-multilib")
        tc.configure_args.append("--disable-bootstrap")
        tc.configure_args.append(f"--with-zlib={self.dependencies['zlib'].package_folder}")
        tc.configure_args.append(f"--with-isl={self.dependencies['isl'].package_folder}")
        tc.configure_args.append(f"--with-gmp={self.dependencies['gmp'].package_folder}")
        tc.configure_args.append(f"--with-mpc={self.dependencies['mpc'].package_folder}")
        tc.configure_args.append(f"--with-mpfr={self.dependencies['mpfr'].package_folder}")

        # GCC 4.x uses CLooG for loop optimization
        if Version(self.version) < "5.0":
            tc.configure_args.append(f"--with-cloog={self.dependencies['cloog'].package_folder}")

        tc.configure_args.append(f"--with-pkgversion=conan GCC {self.version}")
        tc.configure_args.append(f"--program-suffix=-{self.version}")
        tc.configure_args.append(f"--with-bugurl={self.url}/issues")

        if self.settings.os == "Macos":
            xcrun = XCRun(self)
            tc.configure_args.append(f"--with-sysroot={xcrun.sdk_path}")
            # Set native system header dir to ${{sysroot}}/usr/include to
            # isolate installation from the system as much as possible
            tc.configure_args.append("--with-native-system-header-dir=/usr/include")
            tc.make_args.append("BOOT_LDFLAGS=-Wl,-headerpad_max_install_names")

            # Prevent Clang incompatibility error: unsupported option '-print-multi-os-directory'
            # macOS uses lib/ not lib64/, so we don't need multi-os-directory detection
            tc.configure_args.append("--disable-multi-os-directory")

            # Use system/Conan zlib instead of bundled zlib to avoid SDK conflicts
            # GCC 4.9.3's bundled zlib has macro conflicts with modern macOS SDK headers
            tc.configure_args.append("--with-system-zlib")

            # Set explicit build/host triplet for x86_64 macOS
            # Darwin version is the macOS kernel version
            darwin_version = platform.release().split('.')[0]
            build_triplet = f"x86_64-apple-darwin{darwin_version}"
            tc.configure_args.append(f"--build={build_triplet}")
            tc.configure_args.append(f"--host={build_triplet}")
        tc.generate()

        # Don't use AutotoolsDeps here - deps are passed directly in configure_args.
        # Using AutotoolsDeps causes the compiler tests to fail by erroneously adding
        # additional $LIBS to the test compilation

    def source(self):
        get(self, **self.conan_data["sources"][self.version], strip_root=True)

    def build(self):
        # If building on x86_64, change the default directory name for 64-bit libraries to "lib":
        replace_in_file(
            self,
            os.path.join(self.source_folder, "gcc", "config", "i386", "t-linux64"),
            "m64=../lib64",
            "m64=../lib",
            strict=False,
        )

        # Ensure correct install names when linking against libgcc_s;
        # see discussion in https://github.com/Homebrew/legacy-homebrew/pull/34303
        replace_in_file(
            self,
            os.path.join(self.source_folder, "libgcc", "config", "t-slibgcc-darwin"),
            "@shlib_slibdir@",
            os.path.join(self.package_folder, "lib"),
            strict=False,
        )

        # Set LIBRARY_PATH to help newly-built GCC find system C runtime objects (crti.o, crtn.o, etc.)
        # This is needed during the build when GCC uses its own xgcc to link libgcc_s.so
        library_path_env = os.environ.get("LIBRARY_PATH", "")
        if self.settings.os == "Linux":
            # Add standard library paths for finding C runtime objects
            system_lib_paths = ["/usr/lib64", "/usr/lib", "/lib64", "/lib"]
            if library_path_env:
                library_path_env = ":".join(system_lib_paths + [library_path_env])
            else:
                library_path_env = ":".join(system_lib_paths)
            os.environ["LIBRARY_PATH"] = library_path_env
            self.output.info(f"Set LIBRARY_PATH={library_path_env}")

        autotools = Autotools(self)
        autotools.configure()
        autotools.make()

    def package(self):
        autotools = Autotools(self)
        # Don't strip binaries on macOS - it breaks plugin loading capability
        if self.settings.os == "Macos":
            autotools.install()
        else:
            autotools.install(target="install-strip")

        rmdir(self, os.path.join(self.package_folder, "share"))
        rm(self, "*.la", self.package_folder, recursive=True)
        copy(
            self,
            pattern="COPYING*",
            dst=os.path.join(self.package_folder, "licenses"),
            src=self.source_folder,
            keep_path=False,
        )

    def package_info(self):
        if self.settings.os in ["Linux", "FreeBSD"]:
            self.cpp_info.system_libs.append("m")
            self.cpp_info.system_libs.append("rt")
            self.cpp_info.system_libs.append("pthread")
            self.cpp_info.system_libs.append("dl")

        bindir = os.path.join(self.package_folder, "bin")
        libdir = os.path.join(self.package_folder, "lib")

        # Explicitly declare lib directory so Conan knows about GCC's runtime libraries
        self.cpp_info.libdirs = [libdir]
        self.cpp_info.bindirs = [bindir]

        # Add lib directory to runtime library path for GCC runtime libraries
        # (libgcc_s.so, libstdc++.so, libgfortran.so, etc.)
        if self.settings.os == "Linux":
            self.runenv_info.prepend_path("LD_LIBRARY_PATH", libdir)
        elif self.settings.os == "Macos":
            self.runenv_info.prepend_path("DYLD_LIBRARY_PATH", libdir)

        cc = os.path.join(bindir, f"gcc-{self.version}")
        self.output.info("Creating CC env var with: " + cc)
        self.buildenv_info.define("CC", cc)

        cxx = os.path.join(bindir, f"g++-{self.version}")
        self.output.info("Creating CXX env var with: " + cxx)
        self.buildenv_info.define("CXX", cxx)

        fc = os.path.join(bindir, f"gfortran-{self.version}")
        self.output.info("Creating FC env var with: " + fc)
        self.buildenv_info.define("FC", fc)

        ar = os.path.join(bindir, f"gcc-ar-{self.version}")
        self.output.info("Creating AR env var with: " + ar)
        self.buildenv_info.define("AR", ar)

        nm = os.path.join(bindir, f"gcc-nm-{self.version}")
        self.output.info("Creating NM env var with: " + nm)
        self.buildenv_info.define("NM", nm)

        ranlib = os.path.join(bindir, f"gcc-ranlib-{self.version}")
        self.output.info("Creating RANLIB env var with: " + ranlib)
        self.buildenv_info.define("RANLIB", ranlib)

        # TODO: Remove after conan 2.0 is released
        self.env_info.CC = cc
        self.env_info.CXX = cxx
        self.env_info.FC = fc
        self.env_info.AR = ar
        self.env_info.NM = nm
        self.env_info.RANLIB = ranlib
