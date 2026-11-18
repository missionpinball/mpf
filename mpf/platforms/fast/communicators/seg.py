"""Segment Display serial communicator interface."""
# mpf/platforms/fast/communicators/seg.py
from typing import TYPE_CHECKING

from packaging import version

from mpf.platforms.fast.communicators.base import FastSerialCommunicator
from mpf.core.utility_functions import Util

MIN_FW = version.parse('0.01')         # Minimum FW for a Segment Display


if TYPE_CHECKING:
    from mpf.core.machine import MachineController  # pylint: disable-msg=cyclic-import,unused-import


class FastSegCommunicator(FastSerialCommunicator):

    """Handles the serial communication to the FAST platform."""

    IGNORED_MESSAGES = []

    async def init(self):
        """Ping the display board for an ID."""
        # Loop here until we get a response
        await self.send_and_wait_for_response_processed('ID:', 'ID:', max_retries=-1)

    def start_tasks(self):
        """Setup the interval tasks for updating the display."""
        for s in self.machine.device_manager.collections["segment_displays"].values():
            self.platform.fast_segs.append(s.hw_display)

        self.platform.fast_segs.sort(key=lambda x: x.number)

        offset = 0
        for s in self.platform.fast_segs:
            s.hex_id = Util.int_to_hex_string(offset)
            offset += s.size

        if self.platform.fast_segs:
            self.tasks.append(self.machine.clock.schedule_interval(self._update_segs,
                              1 / self.config['fps']))

    def _update_segs(self, **kwargs):
        del kwargs
        for s in self.platform.fast_segs:

            if s.next_text:
                self.send_and_forget(f'PA:{s.hex_id},{s.next_text.convert_to_str()[0:s.size]}')
                s.next_text = None

            if s.next_color:
                self.send_and_forget(('PC:{},{}').format(s.hex_id, s.next_color))
                s.current_color = s.next_color
                s.next_color = None

    async def soft_reset(self):
        """Trigger a soft reset of all segments."""
        # TODO turn off all segments

    def stopping(self):
        """Stop the segment display and clear all text/colors."""
        for s in self.platform.fast_segs:
            self.send_and_forget(f'PA:{s.hex_id},')
            s.next_text = None
            s.next_color = None
            s.current_color = None
