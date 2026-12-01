from metaflow import FlowSpec, step


class EnrichFlow(FlowSpec):
    @step
    def start(self):
        self.ids = [1, 2, 3, 4, 5, 6]
        self.next(self.route, foreach="ids")

    @step
    def route(self):
        self.rid = self.input
        self.value = self.rid
        self.kind = "even" if self.rid % 2 == 0 else "odd"
        self.next({"even": self.enrich, "odd": self.passthrough}, condition="kind")

    @step
    def enrich(self):
        self.value = self.rid * 100
        self.next(self.join)

    @step
    def passthrough(self):
        # A conditional path can't go straight into a join, so odd ids pass through here.
        self.next(self.join)

    @step
    def join(self, inputs):
        self.values = {i.rid: i.value for i in inputs}
        self.next(self.end)

    @step
    def end(self):
        print(self.values)


if __name__ == "__main__":
    EnrichFlow()
