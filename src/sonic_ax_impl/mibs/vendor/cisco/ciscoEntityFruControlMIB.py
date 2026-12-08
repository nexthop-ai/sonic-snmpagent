from bisect import bisect_right
from enum import Enum, unique
from sonic_ax_impl import mibs
from ax_interface import MIBMeta, MIBUpdater, ValueType, SubtreeMIBEntry
from natsort import natsorted

CHASSIS_INFO_KEY_TEMPLATE = 'chassis {}'
PSU_INFO_KEY_TEMPLATE = 'PSU {}'

PSU_PRESENCE_OK = 'true'
PSU_STATUS_OK = 'true'

@unique
class CHASSISInfoDB(str, Enum):
    """
    CHASSIS info keys
    """

    PSU_NUM = "psu_num"

@unique
class PSUInfoDB(str, Enum):
    """
    PSU info keys
    """

    PRESENCE = "presence"
    STATUS = "status"

def get_chassis_data(chassis_info):
    """
    :param chassis_info: chassis info dict
    :return: tuple (psu_num) of chassis;
    Empty string if field not in chassis_info
    """

    return tuple(chassis_info.get(chassis_field.value, "") for chassis_field in CHASSISInfoDB)

def get_psu_data(psu_info):
    """
    :param psu_info: psu info dict
    :return: tuple (presence, status) of psu;
    Empty string if field not in psu_info
    """

    return tuple(psu_info.get(psu_field.value, "") for psu_field in PSUInfoDB)

def get_psu_oper_status(psu_info):
    """
    :param psu_info: psu info dict
    :return: the status of the PSU according to cefcModuleOperStatus ModuleOperType
             2 - PSU has correct functionalling - ok
             7 - PSU has a problem with functionalling - failed
             8 - the module is provisioned, but it is missing. This is a failure state.
    :ref: https://www.cisco.com/c/en/us/td/docs/switches/wan/mgx/mgx_8850/software/mgx_r2-0-10/pxm/reference/guide/pxm/cscoent.html
    """
    presence, status = get_psu_data(psu_info)

    if presence != PSU_PRESENCE_OK:
        return 8
    if status == PSU_STATUS_OK:
        return 2
    return 7

class PowerStatusUpdater(MIBUpdater):
    """
    Caches the power status of each PSU so that an SNMP request reads no database.
    """
    def __init__(self):
        super().__init__()
        self.statedb = mibs.init_db()
        self.statedb.connect(self.statedb.STATE_DB)
        self.psu_keys = []
        self.psu_status_map = {}
        self.sub_ids = []

    def reinit_data(self):
        """
        Refresh the PSU keys; they change only when a PSU entry is added or removed.
        """
        self.psu_keys = natsorted(mibs.scan_keys(self.statedb, self.statedb.STATE_DB, mibs.psu_info_table('*')))

    def update_data(self):
        """
        Refresh the status of the PSUs the chassis supports.
        """
        chassis_name = CHASSIS_INFO_KEY_TEMPLATE.format(1)
        chassis_info = self.statedb.get_all(self.statedb.STATE_DB, mibs.chassis_info_table(chassis_name))
        num_psus, = get_chassis_data(chassis_info or {})

        psu_status_map = {}
        for psu_index, psu_key in enumerate(self.psu_keys[:int(num_psus or 0)], start=1):
            psu_info = self.statedb.get_all(self.statedb.STATE_DB, psu_key)
            if psu_info:
                psu_status_map[(psu_index,)] = get_psu_oper_status(psu_info)

        self.psu_status_map = psu_status_map
        self.sub_ids = list(psu_status_map)

    def get_next(self, sub_id):
        """
        :param sub_id: The 1-based snmp sub-identifier query.
        :return: the next sub id.
        """
        right = bisect_right(self.sub_ids, sub_id)
        if right == len(self.sub_ids):
            return None
        return self.sub_ids[right]

    def get_psu_status(self, sub_id):
        """
        :param sub_id: The 1-based sub-identifier query.
        :return: the cached status of the requested PSU, None if it has none.
        """
        return self.psu_status_map.get(sub_id)

class cefcFruPowerStatusTable(metaclass=MIBMeta, prefix='.1.3.6.1.4.1.9.9.117.1.1.2'):
    """
    'cefcFruPowerStatusTable' http://oidref.com/1.3.6.1.4.1.9.9.117.1.1.2
    """

    power_status_updater = PowerStatusUpdater()

    # cefcFruPowerStatusTable = '1.3.6.1.4.1.9.9.117.1.1.2'
    # csqIfQosGroupStatsEntry = '1.3.6.1.4.1.9.9.117.1.1.2.1'

    psu_status = SubtreeMIBEntry('1.2', power_status_updater, ValueType.INTEGER, power_status_updater.get_psu_status)
