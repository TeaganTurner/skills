"""Per-step third-party dependencies with @pypi.

Run:      python pypi_deps.py --environment=pypi run
          (--environment goes BEFORE `run`; the first run resolves the env and can
          take a few minutes; micromamba is downloaded automatically if missing)
Expected: the table step formats output using `tabulate` from its isolated env.
"""

# verify: pypi --environment=pypi run
# expect: end.table.startswith("name")

from metaflow import FlowSpec, pypi, pypi_base, step


# Flow-level default: every step gets this environment unless overridden.
# Pin exact versions. Omit python= to use the current interpreter's version.
@pypi_base(packages={})
class PypiDepsFlow(FlowSpec):
    @step
    def start(self):
        self.rows = [("apple", 5), ("banana", 6)]
        self.next(self.table_step)

    @pypi(packages={"tabulate": "0.9.0"})
    @step
    def table_step(self):
        # Import INSIDE the step. Each step only sees the packages declared for it
        # (system packages are NOT visible), and a top-level import would fail
        # in steps that don't have the package.
        from tabulate import tabulate

        self.table = tabulate(self.rows, headers=["name", "len"])
        self.next(self.end)

    @step
    def end(self):
        print(self.table)  # plain str artifact: readable without tabulate


if __name__ == "__main__":
    PypiDepsFlow()
