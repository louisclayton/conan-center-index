import os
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
        jdk = self.dependencies["oracle-jdk"]
        java_home = jdk.package_folder
        include = os.path.join(java_home, "include")
        linux_include = os.path.join(java_home, "include", "linux")
        src = self.source_folder
        build = self.build_folder

        # Always: compile the C JNI shared library — validates that the JDK
        # include/ directory is correctly packaged and usable from C.
        self.run(
            f"gcc -I{include} -I{linux_include} -shared -fPIC "
            f"{os.path.join(src, 'hello_jni.c')} -o {os.path.join(build, 'libhello_jni.so')}"
        )

        # Native arch only: compile the Java class (javac must run on the host).
        if can_run(self):
            self.run(
                f"{os.path.join(java_home, 'bin', 'javac')} "
                f"-d {build} {os.path.join(src, 'HelloJni.java')}"
            )

    def test(self):
        if can_run(self):
            build = self.build_folder

            # Verify JDK version.
            version_out = StringIO()
            self.run("java -version 2>&1", version_out, env="conanrun")
            if "1.8" not in version_out.getvalue():
                raise ConanException(
                    f"Expected Oracle JDK 1.8, got: {version_out.getvalue()}"
                )

            # Run the JNI program: loads the native library and calls hello().
            jni_out = StringIO()
            self.run(
                f"java -Djava.library.path={build} -cp {build} HelloJni",
                jni_out,
                env="conanrun",
            )
            result = jni_out.getvalue().strip()
            self.output.info(f"JNI output: {result}")
            if "Hello from JNI!" not in result:
                raise ConanException(f"JNI test failed, got: {result}")
