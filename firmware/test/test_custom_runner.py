"""PlatformIO custom runner: host C++ tests report pass/fail via process exit code."""
from platformio.test.result import TestCase, TestStatus
from platformio.test.runners.base import TestRunnerBase


class CustomTestRunner(TestRunnerBase):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._failed_summaries = 0
        self._passed_summaries = 0

    def on_testing_line_output(self, line):
        super().on_testing_line_output(line)
        text = (line or "").strip()
        if "passed" in text and "failed" in text:
            if text.endswith("0 failed") or " 0 failed" in text:
                self._passed_summaries += 1
            else:
                self._failed_summaries += 1

    def stage_testing(self):
        super().stage_testing()
        ok = self._failed_summaries == 0 and self._passed_summaries > 0
        self.test_suite.add_case(
            TestCase(
                name="native_host_tests",
                status=TestStatus.PASSED if ok else TestStatus.FAILED,
                message=None if ok else "Host tests failed or produced no summary",
            )
        )
