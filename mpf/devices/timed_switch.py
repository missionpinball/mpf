"""Contains the Timed Switch device class."""
from mpf.core.device_monitor import DeviceMonitor
from mpf.core.mode_device import ModeDevice
from mpf.core.system_wide_device import SystemWideDevice


@DeviceMonitor("active_switches")
class TimedSwitch(SystemWideDevice, ModeDevice):

    """Timed Switch device."""

    config_section = 'timed_switches'
    collection = 'timed_switches'
    class_label = 'timed_switch'

    def __init__(self, machine, name):
        """Initialize Timed Switch."""
        super().__init__(machine, name)
        # Assign a new list to change this. Device monitors are only notified on
        # assignment.
        self.active_switches = []

    def validate_and_parse_config(self, config: dict, is_mode_config: bool, debug_prefix: str = None) -> dict:
        """Validate and parse config."""
        config = super().validate_and_parse_config(config, is_mode_config, debug_prefix)

        for x in ('active', 'released'):
            if not config['events_when_{}'.format(x)]:
                config['events_when_{}'.format(x)] = [
                    "{}_{}".format(self.name, x)]

        if config['state'] == 'active':
            config['state'] = 1
        elif config['state'] == 'inactive':
            config['state'] = 0

        return config

    async def _initialize(self):
        await super()._initialize()

        for tag in self.config['switch_tags']:
            for switch in self.machine.switches.items_tagged(tag):
                if switch not in self.config['switches']:
                    self.config['switches'].append(switch)

        self._register_switch_handlers()

    @property
    def can_exist_outside_of_game(self):
        """Return true if this device can exist outside of a game."""
        return True

    def device_removed_from_mode(self, mode):
        """Mode ended.

        Args:
        ----
            mode: mode which stopped
        """
        del mode
        self._remove_switch_handlers()

    def _register_switch_handlers(self):
        for switch in self.config['switches']:
            switch.add_handler(self._activate,
                               state=self.config['state'] ^ 0,
                               ms=self.config['time'], return_info=True)
            switch.add_handler(self._deactivate,
                               state=self.config['state'] ^ 1,
                               ms=0, return_info=True)

    def _remove_switch_handlers(self):
        for switch in self.config['switches']:
            switch.remove_handler(self._activate,
                                  state=1 if self.config['state'] else 0)
            switch.remove_handler(self._deactivate,
                                  state=0 if self.config['state'] else 1)

    def _activate(self, switch_name, state, ms):
        del state, ms
        if not self.active_switches:
            for event in self.config['events_when_active']:
                self.machine.events.post(event)

        if switch_name not in self.active_switches:
            self.active_switches = self.active_switches + [switch_name]

    def _deactivate(self, switch_name, state, ms):
        del state, ms

        # We only want to post the event if the switch was active and it was the
        # last active one
        if switch_name in self.active_switches:
            self.active_switches = [x for x in self.active_switches if x != switch_name]

            if not self.active_switches:
                for event in self.config['events_when_released']:
                    self.machine.events.post(event)

        '''event: (name)_active
        config_attribute: events_when_active

        desc: Posted when one of the switches buttons has been active for ``time``.
        '''

        '''event: (name)_released
        config_attribute: events_when_released

        desc: Posted when one of the switches that has previously
        been active for more than ``time`` has been released.
        '''
