"""Exercise Make entry points and destructive cleanup only in isolated projects."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]


def running(pid):
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] != "Z"
    except FileNotFoundError:
        return False


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "project"
        self.root.mkdir()
        (self.root / ".git").mkdir()
        for name in ("Makefile", "clean.sh"):
            shutil.copy2(ROOT / name, self.root / name)
        self.out = self.root / "out"
        self.out.mkdir()

    def run_command(self, *command, cwd=None):
        return subprocess.run(command, cwd=cwd or self.root, capture_output=True, text=True, timeout=25)

    def test_clean_removes_all_outputs_and_preserves_external_symlink_targets(self):
        for name in ("analyse_result/result_analyse_UC-000001/analysis.md",
                     "extrace_result/coverage-instances/report.md", ".hidden/log"):
            path = self.out / name
            path.parent.mkdir(parents=True)
            path.write_text("output")
        keep = self.root / "rtl/source.sv"
        keep.parent.mkdir()
        keep.write_text("keep")
        (self.out / "external").symlink_to(keep.parent, target_is_directory=True)
        preview = self.run_command("bash", "clean.sh", "--dry-run")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertTrue((self.out / ".hidden/log").exists())
        for command in (("make", "clean"), ("bash", "clean.sh")):
            completed = self.run_command(*command)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertFalse(self.out.exists())
            self.assertEqual(keep.read_text(), "keep")

    def test_clean_uses_script_directory_and_rejects_symlinked_output_root(self):
        elsewhere = self.root / "nested"
        elsewhere.mkdir()
        (self.out / "file").write_text("output")
        completed = self.run_command("bash", str(self.root / "clean.sh"), cwd=elsewhere)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertFalse(self.out.exists())
        self.out.symlink_to(elsewhere, target_is_directory=True)
        (elsewhere / "keep").write_text("keep")
        completed = self.run_command("bash", "clean.sh")
        self.assertNotEqual(completed.returncode, 0)
        self.assertEqual((elsewhere / "keep").read_text(), "keep")

    def start_task(self, script, arguments, cwd=None):
        path = self.root / script
        path.write_text(
            "from pathlib import Path\nimport json, subprocess, sys, time\n"
            "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
            "Path(__file__).with_suffix('.ready').write_text(json.dumps(child.pid))\n"
            "time.sleep(60)\n"
        )
        ready = path.with_suffix(".ready")
        ready.unlink(missing_ok=True)
        process = subprocess.Popen([sys.executable, str(path), *arguments], cwd=cwd or self.root,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        child = None

        def stop():
            if process.poll() is None:
                process.kill()
            process.wait(timeout=5)
            if child is not None and running(child):
                try:
                    os.kill(child, 9)
                except ProcessLookupError:
                    pass
        self.addCleanup(stop)
        deadline = time.monotonic() + 5
        while not ready.exists() and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertTrue(ready.exists(), f"Task failed to start: {arguments}")
        child = json.loads(ready.read_text())
        return process, child

    def test_clean_stops_output_tasks_and_children_but_preserves_unrelated_tasks(self):
        outside = Path(self.temp.name) / "other-output"
        unrelated, other_child = self.start_task("uncover_extract.py", ["--out", str(outside)])
        cases = [
            ("uncover_extract.py", ["--out", str(self.out / "extrace_result/result")]),
            ("uncover_extract.py", ["--vdb", "input.vdb"]),
            ("coverage_query.py", ["native", "--result", str(self.out / "extrace_result/result")]),
            ("design_query.py", ["inspect", "--result", str(self.root / "custom-result")]),
            ("native_worker.py", [str(self.out / "analyse_result/request.json"),
                                  str(self.out / "analyse_result/response.json")]),
        ]
        for script, arguments in cases:
            with self.subTest(script=script, arguments=arguments):
                self.out.mkdir(exist_ok=True)
                process, child = self.start_task(script, arguments)
                preview = self.run_command("bash", "clean.sh", "--dry-run")
                self.assertEqual(preview.returncode, 0, preview.stderr)
                self.assertIn(f"PID {process.pid} ", preview.stdout)
                self.assertIsNone(process.poll())
                self.assertTrue(running(child))
                completed = self.run_command("bash", "clean.sh")
                self.assertEqual(completed.returncode, 0, completed.stderr)
                process.wait(timeout=5)
                self.assertFalse(running(child))
                self.assertFalse(self.out.exists())
                self.assertIsNone(unrelated.poll())
                self.assertTrue(running(other_child))

    def test_make_extract_passes_defaults_overrides_and_failure_status(self):
        (self.root / "uncover_extract.py").write_text(
            "import json, sys\nfrom pathlib import Path\n"
            "Path('arguments.json').write_text(json.dumps(sys.argv[1:]))\n"
            "sys.exit(7 if '--fail' in sys.argv else 0)\n"
        )
        completed = self.run_command("make", "extract", f"PYTHON={sys.executable}")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        arguments = json.loads((self.root / "arguments.json").read_text())
        self.assertEqual(arguments, ["--vdb", "merged0608.vdb", "--rtl-root", "rtl", "--metrics",
                                     "line", "tgl", "branch", "cond", "--all-tests", "--out",
                                     "out/extrace_result/coverage-instances"])
        completed = self.run_command("make", "extract", f"PYTHON={sys.executable}",
                                     "VDB=/data/model with spaces.vdb", "RTL_ROOT=/data/rtl source",
                                     "OUT=out/extrace_result/run 2", "METRICS=tgl",
                                     "TEST_ARGS=--tests mode0", "EXTRA_ARGS=--overwrite")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(json.loads((self.root / "arguments.json").read_text()),
                         ["--vdb", "/data/model with spaces.vdb", "--rtl-root", "/data/rtl source",
                          "--metrics", "tgl", "--tests", "mode0", "--out", "out/extrace_result/run 2", "--overwrite"])
        completed = self.run_command("make", "extract", f"PYTHON={sys.executable}", "EXTRA_ARGS=--fail")
        self.assertNotEqual(completed.returncode, 0)


if __name__ == "__main__":
    unittest.main()
