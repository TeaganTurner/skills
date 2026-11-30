# DAG patterns

Every transition is a single `self.next(...)` call. It must be the **last statement** of
the step. Metaflow parses the graph statically from source, so `self.next` inside
`if/else`, `try`, or a loop is invalid, and so is code after it (including `return`).

## Choose a pattern

| Need | Pattern | Join needed? | Example |
| --- | --- | --- | --- |
| Steps in sequence | linear `self.next(self.b)` | no | `examples/linear_flow.py` |
| A fixed set of different computations in parallel | static split `self.next(self.a, self.b)` | **yes** | `examples/branch_join.py` |
| The same computation over N items in parallel | foreach `self.next(self.p, foreach="items")` | **yes** | `examples/foreach_aggregate.py` |
| Grid over two lists (dataset × model) | nested foreach | **yes, one per level** | `examples/nested_foreach.py` |
| Run exactly one of several paths | switch `self.next({...}, condition="attr")` | **no** | `examples/conditional_switch.py` |
| Repeat one step until done | recursion (switch pointing at itself) | no | `examples/recursion_loop.py` |

Conditionals and recursion need Metaflow 2.18+. Nested foreach is allowed.

## All valid `self.next` forms

```python
self.next(self.b)                                          # linear (also out of a join)
self.next(self.a, self.b, self.c)                          # static split
self.next(self.work, foreach="items")                      # foreach: attribute NAME as str
self.next({"x": self.a, "y": self.b}, condition="mode")    # switch
self.next({True: self.loop, False: self.end}, condition="again")  # recursion
```

Any other combination is invalid: two keywords, a dict without `condition`, or more than one
target with `foreach`.

## Start and end

- A flow needs exactly one start step and one end step. By default these are the steps named
  `start` and `end`.
- Metaflow 2.19+ also allows `@step(start=True)` / `@step(end=True)` on custom names.
  Don't mix the two styles.
- `end` has no `self.next()` and must not be a join. If the last thing you do is join,
  add a separate `end` after the join.

## Static split and join

```python
@step
def start(self):
    self.next(self.a, self.b)

@step
def a(self):
    self.x = 1
    self.next(self.join)

@step
def b(self):
    self.x = 2
    self.next(self.join)

@step
def join(self, inputs):          # extra argument = this is a join step
    self.total = inputs.a.x + inputs.b.x   # access a branch by step name
    self.next(self.end)
```

- All branches of a split must lead into **the same** join.
- The join's `self` starts **empty**. See `artifacts-and-data.md` for `merge_artifacts`.
- `inputs` order isn't guaranteed. Use `inputs.<step_name>` or values you stored.
- A step can't be both a join and a split. To split again after a join, add a plain step
  in between. The linter error is "Step X is both a join step … and a split step".

## Foreach

```python
@step
def start(self):
    self.files = ["a.csv", "b.csv", "c.csv"]   # non-empty list
    self.next(self.process, foreach="files")

@step
def process(self):
    self.file = self.input        # this task's item; self.index is its position
    self.rows = count_rows(self.file)
    self.next(self.join)

@step
def join(self, inputs):
    self.rows_by_file = {i.file: i.rows for i in inputs}
    self.next(self.end)
```

- `foreach=` takes the attribute **name as a string**, not the list itself.
- The target must be a non-empty list. An empty list fails the run ("produced zero splits").
  A `set` has no stable order. To skip processing when there are no items, gate the foreach
  with a switch.
- Put at least one step between the foreach split and its join. You can chain several
  steps inside a foreach; `self.input` and `self.index` stay available.
- More than 100 items requires `run --max-num-splits N`. Parallelism is capped by
  `--max-workers` (default 16).
- Store the item on `self` (`self.file = self.input`) so the join can identify each result.

## Nested foreach

Every foreach level needs its own join, and you close them innermost first. A join may go
directly into the next join.

```
start --foreach--> per_dataset --foreach--> train -> join_models -> join_datasets -> end
```

Inside the inner step, `self.foreach_stack()` (a **method**) returns one
`(index, num_splits, value)` tuple per level, outermost first.

## Switch (conditional)

```python
@step
def start(self):
    self.route = "big" if self.n > 1000 else "small"   # condition value as an artifact
    self.next({"big": self.big, "small": self.small}, condition="route")

@step
def big(self):
    self.next(self.end)

@step
def small(self):
    self.next(self.end)
```

- The condition is the **name** of an artifact set in this step.
- Keys must be literals: `str`, `int` or `bool`. A Config value like `self.cfg.key` also works.
  Variables and expressions are rejected.
- Every value the artifact can take needs a key. An unmatched value raises a runtime error,
  "Switch condition variable … not in the available cases".
- Only one path runs, so the paths **converge on a normal step** with no `inputs` argument.
- A conditional path must **not** go directly into a join step. Add an intermediate step on
  that path first.
- `@catch` isn't allowed on the switch step itself.
- Switches can sit inside foreach and static branches, and a switch path can contain a
  foreach or a split. Each of those still needs its own join.

## Recursion

A switch in which one case points back at the same step:

```python
@step
def start(self):
    self.attempt = 0          # initialize loop state before the loop
    self.next(self.work)

@step
def work(self):
    self.attempt += 1
    self.done = do_work() or self.attempt >= 10   # always bound the loop
    self.next({False: self.work, True: self.end}, condition="done")
```

- Only a **single step** can loop to itself. Multi-step cycles fail the linter with "There
  is a loop in your flow".
- Each iteration is a separate task, and artifacts carry from one iteration to the next.
  `resume` restarts from the last completed iteration.
- Recursion works inside a foreach (a loop per item). Close the foreach with a join after
  the loop exits.
- Conditionals and recursion aren't supported on Step Functions, Airflow or Kubeflow.
  Argo and local runs support them.

## Linter errors → fixes

Run `python flow.py check` (or `show`) to validate without running.

| Error contains | Fix |
| --- | --- |
| "missing a self.next() transition" | Make `self.next(...)` the last line. Don't put it inside `if`. |
| "invalid self.next() transition" | Use one of the forms above. Switch keys must be literals. |
| "both a join step … and a split step" | Insert a plain step between the join and the next split. |
| "reached before a split started at step(s) … were joined" | Add the missing join(s), one per split level. |
| "joins steps from unrelated splits" | Each join must close exactly one split. |
| "is a reserved word" | Rename the step. `name`, `next`, `input`, `index` and `cmd` are reserved. |
| "invalid name" | Step names may use only lowercase letters, digits and `_`, and can't start with `_`. |
| "A conditional path cannot lead directly to a join step" | Add an unconditional step before the join. |
| "foreach split that has no children" | Put a step between the foreach and its join. |
| "There is a loop in your flow" | Only single-step self-recursion through a switch is allowed. |
