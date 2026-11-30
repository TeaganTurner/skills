"""Conditional branching (switch): run exactly one of several paths.

Requires Metaflow 2.18+ for conditionals.
Run:      python conditional_switch.py run --rows 5000
Expected: route == "big", the big_path step ran, and small_path did not.
"""

# verify: run --rows 5000
# expect: end.route == "big"
# expect: end.strategy == "chunked"
# expect: "big_path" in steps and "small_path" not in steps

from metaflow import FlowSpec, Parameter, step


class ConditionalSwitchFlow(FlowSpec):
    rows = Parameter("rows", default=100)

    @step
    def start(self):
        # Compute the condition value and store it as an artifact.
        self.route = "big" if self.rows > 1000 else "small"
        # NEVER put self.next inside if/else. Use the dict + condition= form.
        # Keys must be literals (str/int/bool) and cover every possible value.
        self.next(
            {"big": self.big_path, "small": self.small_path},
            condition="route",
        )

    @step
    def big_path(self):
        self.strategy = "chunked"
        self.next(self.end)

    @step
    def small_path(self):
        self.strategy = "in-memory"
        self.next(self.end)

    @step
    def end(self):
        # Paths of a switch converge on a normal step (one argument, no join),
        # because only one of them ran. Their artifacts are available directly.
        print(self.route, self.strategy)


if __name__ == "__main__":
    ConditionalSwitchFlow()
