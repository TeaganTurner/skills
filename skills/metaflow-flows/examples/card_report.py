"""Attach an HTML report (card) to a step.

Run:      python card_report.py run
View:     python card_report.py card view report      (opens the latest run's card)
          python card_report.py card server           (local live viewer)
Expected: run succeeds; the `report` step has a card with a table.
"""

# verify: run
# verify-cmd: card list report
# expect: end.summary["rows"] == 3

from metaflow import FlowSpec, card, current, step
from metaflow.cards import Markdown, Table


class CardReportFlow(FlowSpec):
    @step
    def start(self):
        self.results = [("ridge", 0.81), ("lasso", 0.79), ("tree", 0.84)]
        self.next(self.report)

    # @card goes above @step. type="blank" starts empty, and you append components.
    @card(type="blank")
    @step
    def report(self):
        best = max(self.results, key=lambda r: r[1])
        current.card.append(Markdown(f"# Model comparison\nBest: **{best[0]}**"))
        current.card.append(
            Table([[name, f"{score:.2f}"] for name, score in self.results],
                  headers=["model", "score"])
        )
        self.summary = {"rows": len(self.results), "best": best[0]}
        self.next(self.end)

    @step
    def end(self):
        print(self.summary)


if __name__ == "__main__":
    CardReportFlow()
