from functools import lru_cache
from os import environ, name
from pathlib import Path
from shutil import which
from subprocess import Popen
from sys import argv, exit, stderr, stdout
from time import sleep


@lru_cache(maxsize=1)
def _get_perl() -> str:
    perl_exe = which("perl")
    if not perl_exe:
        raise ModuleNotFoundError("Must have perl installed to use verilator!")
    return perl_exe


@lru_cache(maxsize=1)
def _get_verilator() -> str:
    # this package installs a `verilator` command of its own, so a verilator
    # installed outside it is found by the `verilator_bin` beside it
    system_bin = which("verilator_bin")
    if system_bin:
        verilator_exe = str(Path(system_bin).with_name("verilator"))
    else:
        verilator_root = Path(__file__).parent.resolve()
        verilator_exe = str((verilator_root / "bin" / "verilator").resolve())
        environ["VERILATOR_ROOT"] = str(verilator_root.as_posix())
        environ["CXXFLAGS"] = environ.get("CXXFLAGS", "--std=c++20 -DVL_TIME_CONTEXT")
    _set_systemc_env()
    return verilator_exe


def _set_systemc_env() -> None:
    """Point Verilator at the bundled ``systemc`` Python package's headers/libs.

    Resolved at runtime so the paths are correct regardless of where ``systemc``
    was installed during the build (build isolation, different venvs, etc.).
    Existing ``SYSTEMC_INCLUDE`` / ``SYSTEMC_LIBDIR`` env vars take precedence.
    """
    if environ.get("SYSTEMC_INCLUDE") and environ.get("SYSTEMC_LIBDIR"):
        return
    try:
        import systemc
    except ImportError:
        return
    environ.setdefault("SYSTEMC_INCLUDE", systemc.include_path())
    environ.setdefault("SYSTEMC_LIBDIR", systemc.lib_path())


def verilator(argv):
    build_cmd = [
        _get_verilator(),
        *argv,
    ]
    if name == "nt":
        # run perl explicitly
        build_cmd.insert(0, _get_perl())
    process = Popen(build_cmd, stderr=stderr, stdout=stdout)
    while process.poll() is None:
        sleep(0.1)
    if process.returncode != 0:
        raise exit(process.returncode)


def build(
    input: list[str],
    output: str = "obj_dir",
    includes: list[str] | None = None,
    timing: bool = True,
    trace: bool = True,
    assert_: bool = True,
    cc: bool = True,
    build: bool = True,
    exe: str | None = None,
    top_module: str | None = None,
):
    """Utility to build a verilated module"""
    includes = includes or []
    args = [
        *input,
        *["-I" + _ for _ in includes],
    ]
    if timing:
        args.append("--timing")
    if trace:
        args.append("--trace")
    if assert_:
        args.append("--assert")
    if cc:
        args.append("--cc")
    if top_module:
        args.extend(["--top-module", top_module])
    if exe:
        args.extend(["--exe", exe])
    if build:
        args.extend(["--build", "-j", "0"])
    args.extend(["--Mdir", output])
    verilator(args)


def binding():
    """Utility to build a python binding of a verilated module"""
    # TODO


def main():
    try:
        from typer import Typer

        app = Typer()
        app.command("binding")(binding)
        app.command("build")(build)
        if len(argv) < 2 or argv[1] not in [_.name for _ in app.registered_commands]:
            return verilator(argv[1:])
        return app()
    except ImportError:
        pass
    return verilator(argv[1:])


if __name__ == "__main__":
    main()
