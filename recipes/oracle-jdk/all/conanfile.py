import os
from conan import ConanFile
from conan.errors import ConanInvalidConfiguration
from conan.tools.files import copy, get


class OracleJdkConan(ConanFile):
    name = "oracle-jdk"
    description = "Oracle Java SE Development Kit 8"
    url = "https://github.com/conan-io/conan-center-index"
    homepage = "https://www.oracle.com/java/technologies/downloads/"
    topics = ("java", "jdk", "oracle", "sdk")
    license = "LicenseRef-Oracle-Binary-Code-License"
    package_type = "application"
    settings = "os", "arch", "compiler", "build_type"

    def package_id(self):
        del self.info.settings.compiler
        del self.info.settings.build_type

    def validate(self):
        if self.settings.os != "Linux":
            raise ConanInvalidConfiguration(
                f"{self.ref} only supports Linux (got {self.settings.os})"
            )
        if self.settings.arch != "x86_64":
            raise ConanInvalidConfiguration(
                f"{self.ref} only supports x86_64 (got {self.settings.arch})"
            )

    def build(self):
        get(
            self,
            **self.conan_data["sources"][self.version][str(self.settings.os)][str(self.settings.arch)],
            destination=self.build_folder,
            strip_root=True,
        )

    def package(self):
        src = self.build_folder
        pkg = self.package_folder

        for lic in ["LICENSE", "COPYRIGHT"]:
            copy(self, lic, src=src, dst=os.path.join(pkg, "licenses"))

        for folder in ["bin", "include", "lib"]:
            copy(self, "*", src=os.path.join(src, folder),
                 dst=os.path.join(pkg, folder))

        # JDK 8 bundles a complete JRE — required for java to function
        copy(self, "*", src=os.path.join(src, "jre"),
             dst=os.path.join(pkg, "jre"))

    def package_info(self):
        self.cpp_info.includedirs = []
        self.cpp_info.libdirs = []
        self.cpp_info.resdirs = []
        self.cpp_info.frameworkdirs = []

        java_home = self.package_folder
        bin_dir = os.path.join(java_home, "bin")

        self.buildenv_info.define_path("JAVA_HOME", java_home)
        self.runenv_info.define_path("JAVA_HOME", java_home)
        self.buildenv_info.prepend_path("PATH", bin_dir)
        self.runenv_info.prepend_path("PATH", bin_dir)

        # Conan 1.x compatibility
        self.env_info.JAVA_HOME = java_home
        self.env_info.PATH.append(bin_dir)
