from io import StringIO
from conan import ConanFile
from conan.errors import ConanException
from conan.tools.build import can_run


class TestPackageConan(ConanFile):
    settings = "os", "arch", "compiler", "build_type"
    generators = "VirtualRunEnv"
    test_type = "explicit"

    def requirements(self):
        self.requires(self.tested_reference_str)

    def build(self):
        pass

    def test(self):
        if can_run(self):
            output = StringIO()
            self.run("java -version 2>&1", output, env="conanrun")
            version_output = output.getvalue()
            self.output.info(f"Java version output: {version_output}")
            if "1.8" not in version_output:
                raise ConanException(
                    f"Expected Oracle JDK 1.8, got: {version_output}"
                )
