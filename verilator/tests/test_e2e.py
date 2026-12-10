from os import listdir
from pathlib import Path
from shutil import which
from subprocess import check_call

import pytest


@pytest.mark.parametrize("command", ["verilator", "verilator-cli"])
class TestEndToEnd:
    def test_basic(self, command):
        print(which(command))
        check_call(
            [
                command,
                "--help",
            ],
        )
        check_call(
            [
                command,
                "build",
                "--help",
            ],
        )

    def test_ff(self, command):
        root = Path("verilator/tests/module/")
        check_call(
            [
                command,
                "build",
                *[str((root / path).as_posix()).replace("\\", "/") for path in listdir(str(root)) if path.endswith(".sv")],
                "--includes",
                str(root.as_posix()),
                "--top-module",
                "ff_top",
                "--exe",
                "ff_sim_sv.cpp",
                "--output",
                str(root.as_posix()),
            ],
        )

        check_call([str(Path("verilator/tests/module/Vff_top").resolve())])
