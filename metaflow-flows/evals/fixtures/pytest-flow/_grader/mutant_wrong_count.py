# GRADER-ONLY mutant (removed from the run dir before the agent starts):
# off-by-one in counting.
from metaflow import FlowSpec, Parameter, step


class WordCountFlow(FlowSpec):
    text = Parameter("text", default="the cat and the hat and the bat")

    @step
    def start(self):
        self.words = self.text.lower().split()
        self.next(self.count)

    @step
    def count(self):
        self.counts = {}
        for w in self.words:
            self.counts[w] = self.counts.get(w, 1) + 1
        self.next(self.end)

    @step
    def end(self):
        self.top_word = max(self.counts, key=self.counts.get)
        print(self.top_word, self.counts)


if __name__ == "__main__":
    WordCountFlow()
