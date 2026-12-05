"""One error shape for the whole factory: code, problem, fix (Arabic)."""


class FactoryError(Exception):
    def __init__(self, code, problem, fix=""):
        self.code = code
        self.problem = problem
        self.fix = fix
        super().__init__(f"{code}: {problem}")

    def render(self):
        text = f"[{self.code}] {self.problem}"
        if self.fix:
            text += f"\n  الحل: {self.fix}"
        return text


class Report:
    """Collects findings so one run shows every problem, not just the first."""

    def __init__(self):
        self.errors = []
        self.warnings = []

    def error(self, code, problem, fix=""):
        self.errors.append(FactoryError(code, problem, fix))

    def warn(self, code, problem, fix=""):
        self.warnings.append(FactoryError(code, problem, fix))

    @property
    def ok(self):
        return not self.errors

    def render(self):
        lines = [e.render() for e in self.errors] + [w.render() for w in self.warnings]
        return "\n".join(lines) if lines else "كل الفحوص نجحت."
