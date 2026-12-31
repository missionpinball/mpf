import asyncio
from unittest.mock import MagicMock
from mpf.platforms.base_serial_communicator import BaseSerialCommunicator
from mpf.tests.MpfTestCase import MpfTestCase


class DummySerialCommunicator(BaseSerialCommunicator):

    async def _identify_connection(self):
        pass

    def _parse_msg(self, msg):
        pass


class TestBaseSerialCommunicator(MpfTestCase):

    def test_stop_aborts_transport_when_wait_closed_hangs(self):
        platform = MagicMock()
        platform.machine = self.machine
        platform.config = {"debug": False}

        comm = DummySerialCommunicator(platform, "COM1", 115200)

        async def never_finishes():
            await asyncio.sleep(10)

        writer = MagicMock()
        writer.wait_closed = never_finishes
        writer.transport = MagicMock()
        comm.writer = writer

        comm.stop()

        writer.close.assert_called_once()
        writer.transport.abort.assert_called_once()
        self.assertIsNone(comm.writer)
