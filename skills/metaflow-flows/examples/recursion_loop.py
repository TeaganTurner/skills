"""Recursion: repeat one step until a condition is met (e.g. convergence).

Requires Metaflow 2.18+. Each iteration is its own task with its own artifacts,
so a failed run can `resume` from the last completed iteration.
Run:      python recursion_loop.py run --target 0.01
Expected: estimate converges to 2.0 (sqrt of 4) within tolerance.
"""

# verify: run --target 0.01
# expect: abs(end.estimate - 2.0) < 0.01
# expect: end.iterations >= 2
# expect: len(list(run["refine"])) == end.iterations

from metaflow import FlowSpec, Parameter, step


class RecursionLoopFlow(FlowSpec):
    target = Parameter("target", default=0.001, help="Stop when error < target")
    max_iter = Parameter("max_iter", default=50)

    @step
    def start(self):
        # Initialize loop state BEFORE entering the recursive step.
        self.value = 4.0
        self.estimate = self.value
        self.iterations = 0
        self.next(self.refine)

    @step
    def refine(self):
        # Newton's method for sqrt(value).
        self.estimate = 0.5 * (self.estimate + self.value / self.estimate)
        self.iterations += 1
        error = abs(self.estimate**2 - self.value)
        self.keep_going = error >= self.target and self.iterations < self.max_iter
        # A switch where one case points back at THIS step = recursion.
        # Only a single step may loop to itself. Multi-step cycles are rejected.
        self.next({True: self.refine, False: self.end}, condition="keep_going")

    @step
    def end(self):
        print(f"sqrt({self.value}) ~= {self.estimate} after {self.iterations} iterations")


if __name__ == "__main__":
    RecursionLoopFlow()
