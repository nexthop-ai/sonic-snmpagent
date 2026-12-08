
import importlib
# noinspection PyUnresolvedReferences
import tests.mock_tables.dbconnector


from unittest import TestCase

from ax_interface import ValueType
from ax_interface.pdu_implementations import GetPDU, GetNextPDU
from ax_interface.encodings import ObjectIdentifier
from ax_interface.constants import PduTypes
from ax_interface.pdu import PDU, PDUHeader
from ax_interface.mib import MIBTable
from sonic_ax_impl import mibs
from sonic_ax_impl.mibs.vendor.cisco import ciscoSwitchQosMIB

class TestQueueCounters(TestCase):
    @classmethod
    def setUpClass(cls):
        tests.mock_tables.dbconnector.load_database_config()
        # Reset Namespace cache and reload modules to clear any
        # multi-namespace state left by previously-run namespace tests
        # (pytest 8+ does not guarantee test file ordering).
        mibs.Namespace.db_config_loaded = False
        importlib.reload(ciscoSwitchQosMIB)
        cls.lut = MIBTable(ciscoSwitchQosMIB.csqIfQosGroupStatsTable)
        # Update MIBs
        for updater in cls.lut.updater_instances:
            updater.reinit_data()
            updater.update_data()

    def test_getQueueCounters(self):
        for counter_id in range(1, 8):
            oid = ObjectIdentifier(8, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 580, 1, 5, 5, 1, 4, 1, 2, 1, 1))
            get_pdu = GetPDU(
                header=PDUHeader(1, PduTypes.GET, 16, 0, 42, 0, 0, 0),
                oids=[oid]
            )

            encoded = get_pdu.encode()
            response = get_pdu.make_response(self.lut)
            print(response)

            value0 = response.values[0]
            self.assertEqual(value0.type_, ValueType.COUNTER_64)
            self.assertEqual(str(value0.name), str(oid))
            self.assertEqual(value0.data, 1)

    # Test issue https://github.com/sonic-net/sonic-buildimage/issues/17448
    # In this Scenario not all counters are created.
    # Ethernet16 is created on mock_tables\counters_db.json with only counters for UC 0,1,2,3,4,6
    # Ethernet24 is created on mock_tables\counters_db.json with only counters for MC 0,2,3,5,6,7
    # Ethernet32 is created on mock_tables\counters_db.json with only counters for UC 1,2,4,6,7 and MC 0,1,3,5,6
    # Test issue https://github.com/sonic-net/sonic-snmpagent/pull/330
    # Ethernet78 is created on mock_tables\counters_db.json with counters for UC 0,1,2,3,4,5,6,7,8,9,10 and MC 2,3,4,5,6,7
    # It is important there are more UC queues than half of the total number of queues.
    # A total of 16 queues for Ethernet78 is defined in mock_tables\state_db.json
    def test_getQueueCountersForPortWithAllCounters(self):
        tested_ports_counters_data = {
            17: { 1: {1:1, 2:23492723984237432, 5:3,6:0}, 2: {1:1, 2:2, 5:3, 6:0},
                  3: {1:1, 2:2, 5:3, 6:0}, 4: {1:1, 2:2, 5:3, 6:0},
                  5: {1:1, 2:2, 5:3, 6:0}, 7: {1:1, 2:2, 5:3, 6:0}
                  },
            25: { 1: {3:1, 4:2, 7:3, 8:0}, 3: {3:1, 4:2, 7:3, 8:0},
                  4: {3:1, 4:2, 7:3, 8:0}, 6: {3:1, 4:2, 7:3, 8:0},
                  7: {3:1, 4:2, 7:3, 8:0}, 8: {3:1, 4:2, 7:3, 8:0}
                  },
            33: { 1: {3:123459, 4:23492723984237432, 7:3, 8:0}, 2: {1:1, 2:2, 3:1, 4:2, 5:3, 6:0, 7:3,8:0},
                  3: {1:1, 2:2, 5:3, 6:0}, 4: {3:1, 4:2, 7:3, 8:0},
                  5: {1:1, 2:2, 5:3, 6:0}, 6: {3:1, 4:2, 7:3, 8:0},
                  7: {1:1, 2:2, 3:1, 4:2, 5:3, 6:0, 7:3,8:0}, 8: {1:1, 2:2, 5:3, 6:0}
                  },
            79: { 1: {1:1, 2:2, 5:3, 6:0}, 2: {1:1, 2:2, 3:1, 4:2, 5:3, 6:0, 7:3, 8:0},
                  3: {1:1, 2:2, 3:1, 4:2, 5:3, 6:0, 7:3, 8:0}, 4: {1:1, 2:2, 3:1, 4:2, 5:3, 6:0, 7:3, 8:0},
                  5: {1:1, 2:2, 3:1, 4:2, 5:3, 6:0, 7:3, 8:0}, 6: {1:1, 2:2, 3:1, 4:2, 5:3, 6:0, 7:3, 8:0},
                  7: {1:1, 2:2, 3:1, 4:2, 5:3, 6:0, 7:3, 8:0}, 8: {1:1, 2:2, 5:3, 6:0},
                  9: {1:1, 2:2, 5:3, 6:0}, 10: {1:1, 2:2, 5:3, 6:0}
                  }
        }

        for port, configured_queues in tested_ports_counters_data.items():
            for queue_id in range(1, sorted(configured_queues.keys(), reverse=True)[0]):
                for counter_id in range(1, 8):
                    oid = ObjectIdentifier(8, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 580, 1, 5, 5, 1, 4, port, 2, queue_id, counter_id))
                    get_pdu = GetPDU(
                        header=PDUHeader(1, PduTypes.GET, 16, 0, 42, 0, 0, 0),
                        oids=[oid]
                    )

                    encoded = get_pdu.encode()
                    response = get_pdu.make_response(self.lut)
                    print(response)
                    value0 = response.values[0]
                    if queue_id in configured_queues.keys() and counter_id in configured_queues[queue_id]:
                        self.assertEqual(value0.type_, ValueType.COUNTER_64)
                        self.assertEqual(str(value0.name), str(oid))
                        self.assertEqual(value0.data, configured_queues[queue_id][counter_id])
                    else:
                        self.assertEqual(value0.type_, ValueType.NO_SUCH_INSTANCE)
                        self.assertEqual(str(value0.name), str(oid))
                        self.assertEqual(value0.data, None)


    def test_getNextPduForQueueCounter(self):
        oid = ObjectIdentifier(8, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 580, 1, 5, 5, 1, 4, 1, 2, 1, 1))
        expected_oid = ObjectIdentifier(8, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 580, 1, 5, 5, 1, 4, 1, 2, 1, 2))
        get_pdu = GetNextPDU(
            header=PDUHeader(1, PduTypes.GET_NEXT, 16, 0, 42, 0, 0, 0),
            oids=[oid]
        )

        encoded = get_pdu.encode()
        response = get_pdu.make_response(self.lut)
        print(response)

        value0 = response.values[0]
        self.assertEqual(value0.type_, ValueType.COUNTER_64)
        self.assertEqual(str(value0.name), str(expected_oid))
        self.assertEqual(value0.data, 23492723984237432 % pow(2, 64)) # Test integer truncation

    def test_getNextPduForQueueCounter_wrapped(self):
        oid = ObjectIdentifier(8, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 580, 1, 5, 5, 1, 4, 1, 2, 1, 2))
        expected_oid = ObjectIdentifier(8, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 580, 1, 5, 5, 1, 4, 1, 2, 1, 3))
        get_pdu = GetNextPDU(
            header=PDUHeader(1, PduTypes.GET_NEXT, 16, 0, 42, 0, 0, 0),
            oids=[oid]
        )

        encoded = get_pdu.encode()
        response = get_pdu.make_response(self.lut)
        print(response)

        value0 = response.values[0]
        self.assertEqual(value0.type_, ValueType.COUNTER_64)
        self.assertEqual(str(value0.name), str(expected_oid))
        self.assertEqual(value0.data, 123459) # Test integer truncation

    def test_getIngressQueueCounters(self):
        oid = ObjectIdentifier(8, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 580, 1, 5, 5, 1, 4, 1, 1, 1, 1))
        get_pdu = GetPDU(
            header=PDUHeader(1, PduTypes.GET, 16, 0, 42, 0, 0, 0),
            oids=[oid]
        )

        encoded = get_pdu.encode()
        response = get_pdu.make_response(self.lut)
        print(response)

        value0 = response.values[0]
        self.assertEqual(value0.type_, ValueType.NO_SUCH_INSTANCE)
        self.assertEqual(str(value0.name), str(oid))
        self.assertEqual(value0.data, None)

    def test_getMulticastQueueCountersWrapped(self):
        oid = ObjectIdentifier(8, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 580, 1, 5, 5, 1, 4, 1, 2, 1, 3))
        get_pdu = GetPDU(
            header=PDUHeader(1, PduTypes.GET, 16, 0, 42, 0, 0, 0),
            oids=[oid]
        )

        encoded = get_pdu.encode()
        response = get_pdu.make_response(self.lut)
        print(response)

        value0 = response.values[0]
        self.assertEqual(value0.type_, ValueType.COUNTER_64)
        self.assertEqual(str(value0.name), str(oid))
        self.assertEqual(value0.data, 123459)

    def test_getMulticastQueueCounters(self):
        oid = ObjectIdentifier(8, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 580, 1, 5, 5, 1, 4, 1, 2, 1, 9))
        get_pdu = GetPDU(
            header=PDUHeader(1, PduTypes.GET, 16, 0, 42, 0, 0, 0),
            oids=[oid]
        )

        encoded = get_pdu.encode()
        response = get_pdu.make_response(self.lut)
        print(response)

        value0 = response.values[0]
        self.assertEqual(value0.type_, ValueType.NO_SUCH_INSTANCE)
        self.assertEqual(str(value0.name), str(oid))
        self.assertEqual(value0.data, None)

    def test_getSubtreeForQueueCounters(self):
        oid = ObjectIdentifier(8, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 580, 1, 5, 5))
        expected_oid = ObjectIdentifier(8, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 580, 1, 5, 5, 1, 4, 1, 2, 1, 1))
        get_pdu = GetNextPDU(
            header=PDUHeader(1, PduTypes.GET_NEXT, 16, 0, 42, 0, 0, 0),
            oids=[oid]
        )

        encoded = get_pdu.encode()
        response = get_pdu.make_response(self.lut)

        value0 = response.values[0]
        self.assertEqual(value0.type_, ValueType.COUNTER_64)
        self.assertEqual(str(value0.name), str(expected_oid))
        self.assertEqual(value0.data, 1)
<<<<<<< HEAD
=======

    # Ethernet4 (ifIndex 5) has unicast VOQs 1 and 3 in tests/mock_tables, beside a VOQ
    # for switch 2's Ethernet4 and one for the CPU port, which are not its own, a
    # multicast VOQ 5, and a unicast VOQ 9 at one of its multicast queue indexes.
    def test_getQueueCountersAddsVoqDrops(self):
        expected = {
            (5, 2, 2, 5): 3 + 153605928,  # egress queue 1 plus VOQ 1
            (5, 2, 2, 6): 78646235136,
            (5, 2, 4, 5): 3 + 10,  # egress queue 3 plus VOQ 3
            (5, 2, 4, 6): 5120,
            (5, 2, 1, 5): 3,  # queue 0 has no VOQ
            (5, 2, 2, 1): 1,  # sent packets come from the egress queue only
            (5, 2, 2, 7): 3,  # multicast queue 9 gets no VOQ drops
            (5, 2, 2, 8): 0,
            (5, 2, 6, 5): 3,  # a multicast VOQ adds nothing
            (9, 2, 2, 5): 3,  # Ethernet8 has no VOQs
        }
        for sub_id, value in expected.items():
            oid = ObjectIdentifier(8, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 580, 1, 5, 5, 1, 4) + sub_id)
            get_pdu = GetPDU(
                header=PDUHeader(1, PduTypes.GET, 16, 0, 42, 0, 0, 0),
                oids=[oid]
            )
            value0 = get_pdu.make_response(self.lut).values[0]
            self.assertEqual(value0.type_, ValueType.COUNTER_64)
            self.assertEqual(str(value0.name), str(oid))
            self.assertEqual(value0.data, value, sub_id)

    def get_queue_counter(self, sub_id):
        oid = ObjectIdentifier(8, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 580, 1, 5, 5, 1, 4) + sub_id)
        get_pdu = GetPDU(
            header=PDUHeader(1, PduTypes.GET, 16, 0, 42, 0, 0, 0),
            oids=[oid]
        )
        return get_pdu.make_response(self.lut).values[0]

    # The port's BUFFER_MAX_PARAM_TABLE row disappears while the port is still in the
    # cached port list, which is only reloaded by reinit_data().
    def test_getQueueCountersSkipsRemovedPort(self):
        updater = ciscoSwitchQosMIB.csqIfQosGroupStatsTable.queue_updater
        state_db = updater.db_conn[0].get_redis_client(mibs.STATE_DB)
        removed_port_row = mibs.buffer_max_parm_table('Ethernet4')
        max_queues = state_db.hget(removed_port_row, 'max_queues')
        self.assertIsNotNone(max_queues)

        # update_stats() walks ports in COUNTERS_PORT_NAME_MAP order: Ethernet8, Ethernet0,
        # Ethernet4, then Ethernet32, Ethernet16, Ethernet24, Ethernet78.
        served_before = [sub_id for sub_id in updater.mib_oid_list if sub_id[0] != 5]
        self.assertEqual([33, 17, 25, 79],
                         [i for i in updater.oid_name_map if i in updater.port_queue_list_map][3:])

        state_db.delete(removed_port_row)
        try:
            updater.update_data()

            # Ethernet4 (ifIndex 5) is gone; every other port, including those walked after it, is still served
            self.assertEqual(self.get_queue_counter((5, 2, 1, 1)).type_, ValueType.NO_SUCH_INSTANCE)
            self.assertFalse([sub_id for sub_id in updater.mib_oid_list if sub_id[0] == 5])
            self.assertEqual(updater.mib_oid_list, served_before)
            self.assertEqual(self.get_queue_counter((1, 2, 1, 1)).data, 1)
            self.assertEqual(self.get_queue_counter((9, 2, 2, 5)).data, 3)
            self.assertEqual(self.get_queue_counter((17, 2, 1, 5)).data, 3)
        finally:
            state_db.hset(removed_port_row, 'max_queues', max_queues)
            updater.update_data()

        self.assertEqual(self.get_queue_counter((5, 2, 1, 1)).data, 1)
>>>>>>> ff2a6e2 (NOS-24263: [ciscoSwitchQosMIB] Skip a removed port instead of failing the queue counter update (#165))
