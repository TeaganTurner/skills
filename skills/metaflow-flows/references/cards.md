# Cards: HTML reports attached to steps

## Basics

```python
from metaflow import FlowSpec, card, current, step
from metaflow.cards import Image, Markdown, Table, VegaChart

class ReportFlow(FlowSpec):
    @card(type="blank")            # above @step; "blank" starts empty
    @step
    def start(self):
        current.card.append(Markdown("# Results"))
        current.card.append(Table([["a", 1], ["b", 2]], headers=["name", "value"]))
        self.next(self.end)
    ...
```

```bash
python flow.py card view start          # open the latest run's card for step `start`
python flow.py card get start out.html  # save to a file
python flow.py card server              # local viewer that updates during the run
python flow.py run --with card          # a default card (all artifacts) on every step
```

From Python, use `from metaflow.cards import get_cards`, then `get_cards(task)` to get the
HTML.

## Components (`metaflow.cards`)

| Component | Use |
| --- | --- |
| `Markdown(text)` | headings, text, lists |
| `Table(rows, headers=[...])` / `Table.from_dataframe(df)` | tables; cells can themselves be components |
| `Image(bytes)` / `Image.from_matplotlib(fig)` / `Image.from_pil_image(img)` | images |
| `VegaChart(spec)` / `VegaChart.from_altair_chart(chart)` | interactive charts |
| `Artifact(obj)` | pretty-printed Python object |
| `ProgressBar(max=, label=)` | progress, usually in dynamic cards |

## Rules and gotchas

- Card errors never fail the step. A broken card shows an error instead, so check the
  rendered output.
- Use `type="blank"` for custom content. `type="default"` (the default) auto-renders all
  artifacts.
- **Multiple cards on one step** need a unique `id` on each, and you address them by id:

  ```python
  @card(type="blank", id="metrics")
  @card(type="blank", id="data")
  @step
  def train(self):
      current.card["metrics"].append(Markdown("..."))
  ```

- Clean DataFrames (NaN, duplicate column names) before turning them into a `Table`.
- Rendering has a default 45s timeout (`@card(timeout=...)`). Cards are reports, not
  interactive dashboards.
- `current.card` only exists in steps with `@card`.

## Dynamic (live-updating) cards

```python
from metaflow.cards import Markdown, ProgressBar

@card(type="blank", refresh_interval=1)
@step
def train(self):
    bar = ProgressBar(max=100, label="epochs")
    status = Markdown("starting")
    current.card.append(bar)
    current.card.append(status)
    for epoch in range(100):
        ...
        bar.update(epoch + 1)
        status.update(f"epoch {epoch} loss {loss:.3f}")
        if epoch % 10 == 0:
            current.card.refresh()   # throttle: refresh every few seconds at most
```

- Only `Markdown`, `VegaChart` and `ProgressBar` support `.update()`.
- The card updates when you call `refresh()`, and once more when the task ends.
- Keep the total card size under about 10MB. For charts, pass the full dataset on each
  update.
- Watch it live with `python flow.py card server`.
