from mpf.core.mode import Mode


class ExampleMode(Mode):

    def mode_start(self, **kwargs):
        super().mode_start(**kwargs)
        self.info_log("ExampleMode started!")
