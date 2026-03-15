from conan import ConanFile
from conan.tools.apple import fix_apple_shared_install_name
from conan.tools.env import VirtualBuildEnv, VirtualRunEnv
from conan.tools.files import copy, get, rm, rmdir
from conan.tools.gnu import Autotools, AutotoolsToolchain, AutotoolsDeps
from conan.tools.layout import basic_layout
from conan.tools.microsoft import is_msvc, unix_path
from conan.errors import ConanInvalidConfiguration
from conan.tools.build import cross_building
import os


required_conan_version = ">=1.58.0"


class CloogConan(ConanFile):
    name = "cloog"
    description = "CLooG is a free software library to generate code for scanning Z-polyhedra"
    license = "LGPL-2.1-or-later"
    url = "https://github.com/conan-io/conan-center-index"
    homepage = "http://www.cloog.org/"
    topics = ("polyhedral", "code-generation", "compiler")
    package_type = "library"
    settings = "os", "arch", "compiler", "build_type"
    options = {
        "shared": [True, False],
        "fPIC": [True, False],
    }
    default_options = {
        "shared": False,
        "fPIC": True,
    }

    def config_options(self):
        if self.settings.os == "Windows":
            del self.options.fPIC

    def configure(self):
        if self.options.shared:
            self.options.rm_safe("fPIC")
        self.settings.rm_safe("compiler.libcxx")
        self.settings.rm_safe("compiler.cppstd")

    def layout(self):
        basic_layout(self, src_folder="src")

    def requirements(self):
        # CLooG 0.18.1 requires ISL 0.12.2 and GMP 4.3.2 from the same era
        self.requires("isl/0.12.2", transitive_headers=True)
        self.requires("gmp/4.3.2", transitive_headers=True)

    def validate(self):
        if is_msvc(self):
            raise ConanInvalidConfiguration(f"{self.ref} does not support MSVC")

    @property
    def _settings_build(self):
        return getattr(self, "settings_build", self.settings)

    def build_requirements(self):
        if self._settings_build.os == "Windows":
            self.win_bash = True
            if not self.conf.get("tools.microsoft.bash:path", check_type=str):
                self.tool_requires("msys2/cci.latest")

    def source(self):
        get(self, **self.conan_data["sources"][self.version], strip_root=True)

    def generate(self):
        env = VirtualBuildEnv(self)
        env.generate()
        if not cross_building(self):
            env = VirtualRunEnv(self)
            env.generate(scope="build")

        tc = AutotoolsToolchain(self)
        # CLooG 0.18.x uses ISL backend
        tc.configure_args.append("--with-gmp=system")
        tc.configure_args.append(f"--with-gmp-prefix={unix_path(self, self.dependencies['gmp'].package_folder)}")
        tc.configure_args.append("--with-isl=system")
        tc.configure_args.append(f"--with-isl-prefix={unix_path(self, self.dependencies['isl'].package_folder)}")
        tc.generate()

        tc = AutotoolsDeps(self)
        tc.generate()

    def build(self):
        autotools = Autotools(self)
        autotools.configure()
        autotools.make()

    def package(self):
        copy(self, "LICENSE", self.source_folder, os.path.join(self.package_folder, "licenses"), keep_path=False)
        autotools = Autotools(self)
        autotools.install()
        fix_apple_shared_install_name(self)
        rmdir(self, os.path.join(self.package_folder, "share"))
        rmdir(self, os.path.join(self.package_folder, "lib", "pkgconfig"))
        rm(self, "*.la", os.path.join(self.package_folder, "lib"), recursive=True)

    def package_info(self):
        self.cpp_info.set_property("pkg_config_name", "cloog-isl")
        self.cpp_info.libs = ["cloog-isl"]
        # CLooG 0.18.x uses GMP integers when built with ISL backend
        self.cpp_info.defines = ["CLOOG_INT_GMP=1"]
        if self.settings.os in ["Linux", "FreeBSD"]:
            self.cpp_info.system_libs = ["m"]
