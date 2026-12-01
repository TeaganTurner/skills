# GRADER-ONLY mutant (removed from the run dir before the agent starts):
# the count step crashes, so the run fails without the test process raising.
from metaflow import FlowSpec, Parameter, step


class WordCountFlow(FlowSpec):
    text = Parameter("text", default="the cat and the hat and the bat")

    @step
    def start(self):
        self.words = self.text.lower().split()
        self.next(self.count)

    @step
    def count(self):
        raise RuntimeError("count step is broken")
        self.next(self.end)

    @step
    def end(self):
        self.top_word = "the"
        self.counts = {}


if __name__ == "__main__":
    WordCountFlow()
