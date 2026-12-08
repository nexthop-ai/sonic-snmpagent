
# noinspection PyUnresolvedReferences
import tests.mock_tables.dbconnector


from unittest import TestCase, mock

from ax_interface import ValueType
from ax_interface.pdu_implementations import GetPDU, GetNextPDU
from ax_interface.encodings import ObjectIdentifier
from ax_interface.constants import PduTypes
from ax_interface.pdu import PDU, PDUHeader
from ax_interface.mib import MIBTable
from sonic_ax_impl import mibs
from sonic_ax_impl.mibs.vendor.cisco import ciscoEntityFruControlMIB

class TestPsuStatus(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lut = MIBTable(ciscoEntityFruControlMIB.cefcFruPowerStatusTable)
        cls.updater = ciscoEntityFruControlMIB.cefcFruPowerStatusTable.power_status_updater
        cls.refresh()

    @classmethod
    def refresh(cls):
        cls.updater.reinit_data()
        cls.updater.update_data()

    def get_psu_status(self, psu_index, pdu_cls=GetPDU, pdu_type=PduTypes.GET):
        oid = ObjectIdentifier(2, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 117, 1, 1, 2, 1, 2, psu_index))
        pdu = pdu_cls(header=PDUHeader(1, pdu_type, 16, 0, 42, 0, 0, 0), oids=[oid])
        return pdu.make_response(self.lut).values[0]

    def test_getNextPsu0(self):
        oid = ObjectIdentifier(2, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 117, 1, 1, 2, 1, 2))
        expected_oid = ObjectIdentifier(2, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 117, 1, 1, 2, 1, 2, 1))
        get_pdu = GetNextPDU(
            header=PDUHeader(1, PduTypes.GET_NEXT, 16, 0, 42, 0, 0, 0),
            oids=[oid]
        )

        encoded = get_pdu.encode()
        response = get_pdu.make_response(self.lut)

        value0 = response.values[0]
        self.assertEqual(value0.type_, ValueType.INTEGER)
        self.assertEqual(str(value0.name), str(expected_oid))
        self.assertEqual(value0.data, 8)

    def test_getPsu1Status(self):
        oid = ObjectIdentifier(2, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 117, 1, 1, 2, 1, 2, 1))
        get_pdu = GetPDU(
            header=PDUHeader(1, PduTypes.GET, 16, 0, 42, 0, 0, 0),
            oids=[oid]
        )

        encoded = get_pdu.encode()
        response = get_pdu.make_response(self.lut)

        value0 = response.values[0]
        self.assertEqual(value0.type_, ValueType.INTEGER)
        self.assertEqual(str(value0.name), str(oid))
        self.assertEqual(value0.data, 8)

    def test_getNextPsu1(self):
        oid = ObjectIdentifier(2, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 117, 1, 1, 2, 1, 2, 1))
        expected_oid = ObjectIdentifier(2, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 117, 1, 1, 2, 1, 2, 2))
        get_pdu = GetNextPDU(
            header=PDUHeader(1, PduTypes.GET_NEXT, 16, 0, 42, 0, 0, 0),
            oids=[oid]
        )

        encoded = get_pdu.encode()
        response = get_pdu.make_response(self.lut)

        value0 = response.values[0]
        self.assertEqual(value0.type_, ValueType.INTEGER)
        self.assertEqual(str(value0.name), str(expected_oid))
        self.assertEqual(value0.data, 2)

    def test_getPsu2Status(self):
        oid = ObjectIdentifier(2, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 117, 1, 1, 2, 1, 2, 2))
        get_pdu = GetPDU(
            header=PDUHeader(1, PduTypes.GET, 16, 0, 42, 0, 0, 0),
            oids=[oid]
        )

        encoded = get_pdu.encode()
        response = get_pdu.make_response(self.lut)

        value0 = response.values[0]
        self.assertEqual(value0.type_, ValueType.INTEGER)
        self.assertEqual(str(value0.name), str(oid))
        self.assertEqual(value0.data, 2)

    def test_getNextPsu3(self):
        oid = ObjectIdentifier(2, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 117, 1, 1, 2, 1, 2, 3))
        expected_oid = None
        get_pdu = GetNextPDU(
            header=PDUHeader(1, PduTypes.GET_NEXT, 16, 0, 42, 0, 0, 0),
            oids=[oid]
        )

        encoded = get_pdu.encode()
        response = get_pdu.make_response(self.lut)

        value0 = response.values[0]
        self.assertEqual(value0.type_, ValueType.END_OF_MIB_VIEW)
        self.assertEqual(str(value0.name), str(oid))
        self.assertEqual(value0.data, None)

    def test_getMissedPsu(self):
        oid = ObjectIdentifier(2, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 117, 1, 1, 2, 1, 2, 5, 1))
        expected_oid = None
        get_pdu = GetNextPDU(
            header=PDUHeader(1, PduTypes.GET_NEXT, 16, 0, 42, 0, 0, 0),
            oids=[oid]
        )

        encoded = get_pdu.encode()
        response = get_pdu.make_response(self.lut)

        value0 = response.values[0]
        self.assertEqual(value0.type_, ValueType.END_OF_MIB_VIEW)
        self.assertEqual(str(value0.name), str(oid))
        self.assertEqual(value0.data, None)

    def test_requests_read_no_database(self):
        with mock.patch.object(self.updater, 'statedb') as statedb:
            self.assertEqual(self.get_psu_status(2).data, 2)
            self.assertEqual(self.get_psu_status(2, GetNextPDU, PduTypes.GET_NEXT).data, 7)

        self.assertEqual(statedb.mock_calls, [])

    def test_status_change_seen_on_update(self):
        state_db = self.updater.statedb.get_redis_client(mibs.STATE_DB)
        psu_key = "PSU_INFO|PSU 1"
        self.addCleanup(self.refresh)
        self.addCleanup(state_db.hset, psu_key, "presence", "false")

        state_db.hset(psu_key, "presence", "true")
        self.assertEqual(self.get_psu_status(1).data, 8)

        self.updater.update_data()
        self.assertEqual(self.get_psu_status(1).data, 7)

    def test_psu_set_change_seen_on_reinit(self):
        state_db = self.updater.statedb.get_redis_client(mibs.STATE_DB)
        psu_key = "PSU_INFO|PSU 2"
        self.addCleanup(self.refresh)
        self.addCleanup(state_db.hmset, psu_key, state_db.hgetall(psu_key))

        state_db.delete(psu_key)
        self.updater.update_data()
        self.assertEqual(self.get_psu_status(2).type_, ValueType.NO_SUCH_INSTANCE)
        self.assertEqual(self.get_psu_status(3).data, 7)

        self.refresh()
        self.assertEqual(self.get_psu_status(2).data, 7)
        self.assertEqual(self.get_psu_status(3).type_, ValueType.NO_SUCH_INSTANCE)

    def test_no_psu_num_serves_no_rows(self):
        state_db = self.updater.statedb.get_redis_client(mibs.STATE_DB)
        chassis_key = "CHASSIS_INFO|chassis 1"
        self.addCleanup(self.refresh)
        self.addCleanup(state_db.hmset, chassis_key, state_db.hgetall(chassis_key))

        state_db.delete(chassis_key)
        self.updater.update_data()
        self.assertEqual(self.get_psu_status(1).type_, ValueType.NO_SUCH_INSTANCE)

    def test_getNextPsuIndex0(self):
        # Index 0 is below every PSU, so the walk continues at PSU 1.
        value0 = self.get_psu_status(0, GetNextPDU, PduTypes.GET_NEXT)
        expected_oid = ObjectIdentifier(2, 0, 0, 0, (1, 3, 6, 1, 4, 1, 9, 9, 117, 1, 1, 2, 1, 2, 1))
        self.assertEqual(value0.type_, ValueType.INTEGER)
        self.assertEqual(str(value0.name), str(expected_oid))
        self.assertEqual(value0.data, 8)

    def test_psu_num_caps_the_rows(self):
        state_db = self.updater.statedb.get_redis_client(mibs.STATE_DB)
        chassis_key = "CHASSIS_INFO|chassis 1"
        self.addCleanup(self.refresh)
        self.addCleanup(state_db.hset, chassis_key, "psu_num", state_db.hget(chassis_key, "psu_num"))

        # Three PSU_INFO rows, but the chassis supports two.
        state_db.hset(chassis_key, "psu_num", "2")
        self.updater.update_data()
        self.assertEqual(self.get_psu_status(2).data, 2)
        self.assertEqual(self.get_psu_status(3).type_, ValueType.NO_SUCH_INSTANCE)
        self.assertEqual(self.get_psu_status(2, GetNextPDU, PduTypes.GET_NEXT).type_, ValueType.END_OF_MIB_VIEW)
