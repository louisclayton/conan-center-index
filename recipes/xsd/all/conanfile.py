import glob
import os
import shlex
import shutil

from conan import ConanFile
from conan.errors import ConanInvalidConfiguration
from conan.tools.build import check_min_cppstd
from conan.tools.scm import Version
from conan.tools.files import apply_conandata_patches, chdir, copy, export_conandata_patches, get, replace_in_file, rmdir
from conan.tools.gnu import Autotools, AutotoolsDeps, AutotoolsToolchain
from conan.tools.layout import basic_layout

required_conan_version = ">=2.1"


class ConanXqilla(ConanFile):
    name = "xsd"
    description = (
        "XSD is a W3C XML Schema to C++ translator. "
        "It generates vocabulary-specific, statically-typed C++ mappings (also called bindings) from XML Schema definitions. "
        "XSD supports two C++ mappings: in-memory C++/Tree and event-driven C++/Parser."
    )
    license = ("GPL-2.0", "FLOSSE")
    url = "https://github.com/conan-io/conan-center-index"
    homepage = "https://codesynthesis.com/projects/xsd/"
    topics = ("xml", "c++")

    package_type = "application"
    settings = "os", "arch", "compiler", "build_type"

    def export_sources(self):
        export_conandata_patches(self)

    def layout(self):
        basic_layout(self, src_folder="src")

    def requirements(self):
        self.requires("xerces-c/3.2.3")
        if Version(self.version) < "4.0.0":
            self.requires("boost/1.85.0")

    def build_requirements(self):
        if Version(self.version) < "4.0.0":
            self.tool_requires("gnu-config/cci.20210814")

    def package_id(self):
        del self.info.settings.compiler

    def validate(self):
        if self.settings.os not in ["Linux", "FreeBSD"]:
            raise ConanInvalidConfiguration("The xsd recipe currently only supports Linux.")
        if self.settings.compiler.cppstd:
            check_min_cppstd(self, 11)

    def source(self):
        get(self, **self.conan_data["sources"][self.version], strip_root=True)

    def generate(self):
        tc = AutotoolsToolchain(self)
        if Version(self.version) < "4.0.0":
            # XSD 3.3.0's bundled libcult uses GNU extensions (typeof) that require gnu++ mode.
            tc.extra_cxxflags = ["-std=gnu++11"]
        else:
            tc.extra_cxxflags = ["-std=c++11"]
        tc.extra_ldflags = ["-pthread"]
        tc.generate()
        tc = AutotoolsDeps(self)
        tc.generate()

    def build(self):
        apply_conandata_patches(self)
        if Version(self.version) < "4.0.0":
            # Replace ancient config.guess/config.sub so aarch64 and other modern
            # architectures are recognized by libcult's old configure script.
            gnu_config = self.dependencies.build["gnu-config"]
            config_guess = gnu_config.conf_info.get("user.gnu-config:config_guess")
            config_sub = gnu_config.conf_info.get("user.gnu-config:config_sub")
            for dest in (os.path.join(self.source_folder, "build-0.3", "system", name)
                         for name in ("config.guess", "config.sub")):
                src = config_guess if dest.endswith("config.guess") else config_sub
                shutil.copy2(src, dest)
            # Rename plain-text 'version' files in library roots to avoid them
            # shadowing GCC 13's <version> C++20 feature-test header when those
            # directories are on the -I include path.
            for version_file in glob.glob(os.path.join(self.source_folder, "*/version")):
                os.rename(version_file, version_file + ".txt")
            # Fix GCC 13 incompatibilities in libcult:
            # (a) std::vector::erase()/insert() take const_iterator in C++11.
            #     IteratorAdapter<iterator> cannot implicitly convert in two
            #     steps. Add overloads to Vector<T> that unwrap via .base(),
            #     including a range-insert template for insert(pos, first, last).
            vector_hxx = os.path.join(self.source_folder, "libcult", "cult", "containers", "vector.hxx")
            replace_in_file(self, vector_hxx,
                "      Void\n      swap (Vector<Value>& other)\n      {\n        base ().swap (other);\n      }\n    };",
                "      Void\n      swap (Vector<Value>& other)\n      {\n        base ().swap (other);\n      }\n\n"
                "      // C++11 erase/insert take const_iterator; unwrap IteratorAdapter.\n"
                "      Iterator\n      erase (Iterator pos)\n      { return Iterator (base ().erase (pos.base ())); }\n\n"
                "      Iterator\n      erase (ConstIterator pos)\n      { return Iterator (base ().erase (pos.base ())); }\n\n"
                "      Iterator\n      insert (Iterator pos, Value const& val)\n      { return Iterator (base ().insert (pos.base (), val)); }\n\n"
                "      Iterator\n      insert (ConstIterator pos, Value const& val)\n      { return Iterator (base ().insert (pos.base (), val)); }\n\n"
                "      template <typename InputIterator>\n"
                "      Void\n      insert (Iterator pos, InputIterator first, InputIterator last)\n"
                "      { base ().insert (pos.base (), first, last); }\n    };")
            # (a2) Same erase/insert overloads for Deque<T>.
            deque_hxx = os.path.join(self.source_folder, "libcult", "cult", "containers", "deque.hxx")
            replace_in_file(self, deque_hxx,
                "      Void\n      swap (Deque<Value>& other)\n      {\n        base ().swap (other);\n      }\n    };",
                "      Void\n      swap (Deque<Value>& other)\n      {\n        base ().swap (other);\n      }\n\n"
                "      // C++11 erase/insert take const_iterator; unwrap IteratorAdapter.\n"
                "      Iterator\n      erase (Iterator pos)\n      { return Iterator (base ().erase (pos.base ())); }\n\n"
                "      Iterator\n      erase (ConstIterator pos)\n      { return Iterator (base ().erase (pos.base ())); }\n\n"
                "      Iterator\n      insert (Iterator pos, Value const& val)\n      { return Iterator (base ().insert (pos.base (), val)); }\n\n"
                "      Iterator\n      insert (ConstIterator pos, Value const& val)\n      { return Iterator (base ().insert (pos.base (), val)); }\n    };")
            # (b) Derived class cannot expose private base members via 'using'.
            #     Change p_/cp_/c_ in EvptrBase from private to protected.
            evptr_bits_hxx = os.path.join(self.source_folder, "libcult", "cult", "mm", "bits", "evptr.hxx")
            replace_in_file(self, evptr_bits_hxx,
                "      private:\n        template <typename>\n        friend class Evptr;",
                "      protected:\n        template <typename>\n        friend class Evptr;")
            # (c) Two-phase name lookup: unqualified 'assign' not found in
            #     dependent base class. Use 'this->assign' instead.
            for mm_hxx in ("evptr.hxx", "shptr.hxx"):
                hxx_path = os.path.join(self.source_folder, "libcult", "cult", "mm", mm_hxx)
                replace_in_file(self, hxx_path,
                    "        assign (", "        this->assign (", strict=False)
            # (d) Boost Filesystem v3 removed several APIs; replace with v3 equivalents.
            #     - native_file_string() → string()
            #     - native_directory_string() → string()
            #     - leaf() → filename().string()
            #     - branch_path() → parent_path()
            #     - path(str, native) constructor: drop the validator arg (same-line form)
            #     - normalize() → reassign via lexically_normal()
            #     - is_complete() → is_absolute()
            #     Apply to all source files in the tree using glob.
            for src_file in glob.glob(os.path.join(self.source_folder, "**", "*.cxx"), recursive=True) + \
                             glob.glob(os.path.join(self.source_folder, "**", "*.hxx"), recursive=True):
                replace_in_file(self, src_file, ".native_file_string ()", ".string ()",
                                strict=False)
                replace_in_file(self, src_file, "->native_file_string ()", "->string ()",
                                strict=False)
                replace_in_file(self, src_file, ".native_directory_string ()", ".string ()",
                                strict=False)
                replace_in_file(self, src_file, "->native_directory_string ()", "->string ()",
                                strict=False)
                replace_in_file(self, src_file, ".leaf ()", ".filename ().string ()",
                                strict=False)
                replace_in_file(self, src_file, ".branch_path ()", ".parent_path ()",
                                strict=False)
                replace_in_file(self, src_file, ", boost::filesystem::native", "",
                                strict=False)
                replace_in_file(self, src_file, ".is_complete ()", ".is_absolute ()",
                                strict=False)
                replace_in_file(self, src_file, ".normalize ()", " = abs_path.lexically_normal ()",
                                strict=False)
            # (d2) Boost Filesystem removed path(str, native) split across lines in parser.cxx.
            parser_cxx = os.path.join(self.source_folder, "libxsd-frontend",
                                      "xsd-frontend", "parser.cxx")
            replace_in_file(self, parser_cxx,
                "XML::transcode_to_narrow (e.getLocation ()->getURI ()),\n        boost::filesystem::native)",
                "XML::transcode_to_narrow (e.getLocation ()->getURI ()))",
                strict=False)
            replace_in_file(self, parser_cxx,
                "XML::transcode_to_narrow (base_uri),\n                 boost::filesystem::native)",
                "XML::transcode_to_narrow (base_uri))",
                strict=False)
            # (d3) GCC 13: operator new declared with throw(StdBadAlloc) does not match
            #     the C++11 implicit exception specification of the global operator new.
            #     Remove the throw() specifier from the declaration and definition.
            for new_file in ("new.hxx", "new.cxx"):
                new_path = os.path.join(self.source_folder, "libcult", "cult", "mm", new_file)
                replace_in_file(self, new_path,
                    "operator new (Cult::Size) throw (Cult::MM::StdBadAlloc);",
                    "operator new (Cult::Size);",
                    strict=False)
                replace_in_file(self, new_path,
                    "operator new (Size s) throw (MM::StdBadAlloc)",
                    "operator new (Size s)",
                    strict=False)
            # (e) GCC 13: adjacent mixed-prefix string literals 'L"..."L"..."' are
            #     fine but `"..."L"..."` (no space before L) is parsed as UDL suffix.
            #     Add a space to the split literal in elements.cxx.
            elements_cxx = os.path.join(self.source_folder, "xsd", "xsd", "cxx", "elements.cxx")
            replace_in_file(self, elements_cxx,
                '??"L"',
                '??" L"',
                strict=False)
            # (f) GCC 13 stricter about injected class name ambiguity: 'Node' is
            #     ambiguous between the Graph<Node,Edge>::Node typedef and the
            #     SemanticGraph::Node injected class name. Qualify the using-decl.
            for sg_hxx in ("elements.hxx", "schema.hxx", "compositors.hxx"):
                sg_path = os.path.join(self.source_folder, "libxsd-frontend",
                                       "xsd-frontend", "semantic-graph", sg_hxx)
                replace_in_file(self, sg_path,
                    "      using Node::add_edge_right;",
                    "      using SemanticGraph::Node::add_edge_right;",
                    strict=False)
        with chdir(self, self.source_folder):
            autotools = Autotools(self)
            make_args = []
            if Version(self.version) < "4.0.0":
                # XSD 3.3.0 uses a custom make-based build that ignores CPPFLAGS/LDFLAGS.
                # Pass dependency paths as make variables so the build system configure
                # scripts pick them up without interactive prompts.
                cpp_options = []
                ld_options = []
                libs = []
                for dep in self.dependencies.host.topological_sort.values():
                    agg = dep.cpp_info.aggregated_components()
                    for inc in agg.includedirs:
                        cpp_options.append(f"-I{inc}")
                    for lib_dir in agg.libdirs:
                        ld_options.append(f"-L{lib_dir}")
                    for lib in agg.libs:
                        libs.append(f"-l{lib}")
                    for lib in agg.system_libs:
                        libs.append(f"-l{lib}")
                # Values must be quoted so make treats them as a single variable
                # assignment, not individual flags parsed by make itself.
                def make_var(name, values):
                    return f"{name}={shlex.quote(' '.join(values))}" if values else f"{name}="
                make_args = [
                    make_var("cxx_pp_options", cpp_options),
                    make_var("cxx_ld_options", ld_options),
                    make_var("cxx_libs", libs),
                ]
            autotools.make(args=make_args)

    def package(self):
        copy(self, "LICENSE",
             dst=os.path.join(self.package_folder, "licenses"),
             src=os.path.join(self.source_folder, "xsd"))
        copy(self, "GPLv2",
             dst=os.path.join(self.package_folder, "licenses"),
             src=os.path.join(self.source_folder, "xsd"))
        copy(self, "FLOSSE",
             dst=os.path.join(self.package_folder, "licenses"),
             src=os.path.join(self.source_folder, "xsd"))
        with chdir(self, self.source_folder):
            autotools = Autotools(self)
            autotools.install(args=[f"install_prefix={self.package_folder}"])
        rmdir(self, os.path.join(self.package_folder, "share"))

    def package_info(self):
        self.cpp_info.frameworkdirs = []
        self.cpp_info.libdirs = []
        self.cpp_info.resdirs = []
        self.cpp_info.includedirs = []
