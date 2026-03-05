import uuid
from collections import OrderedDict

UD = 'Undefined'


class OrderedDictWrapper:
    """
    Wrap normal class to OrderedDict
    """

    def __init__(self):
        pass

    def setattribs(self):
        if not hasattr(self, 'attrib'):
            raise Exception(
                'Child class must has attribute "attrib" string list')
        for a in getattr(self, 'attrib'):
            setattr(self, a, UD)

    def toOrderedDict(self):
        if not hasattr(self, 'attrib'):
            raise Exception(
                'Child class must has attribute "attrib" string list')
        key = getattr(self, 'attrib')
        value = [getattr(self, k) for k in key]
        return OrderedDict(zip(key, value))


# ---- Element Class Definition

class CfgFileGlobal(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['CfgFileNo', 'CfgTableCount',
                       'Date', 'SWPartNum', 'Version']
        super().setattribs()


class EndSystemTable(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['Arinc615A', 'DomainID', 'IcmpMode',
                       'LocationID', 'Name', 'PortSpeed', 'SideID', 'SnmpMode']
        super().setattribs()


class PartitionItem(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['Name', 'PartitionID', 'IPAddress']
        super().setattribs()


class SendPort(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['BufferNum', 'DstIP', 'DstUDP', 'FragmentationAllowed', 'LoaderID', 'MessageLength', 'PartitionId',
                       'PortId', 'PortType', 'SamplingFrequency', 'ServiceType', 'SnmpID', 'SrcUDP', 'TxSubvlId', 'TxVlId']
        super().setattribs()


class ReceivePort(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['BufferNum', 'DstIP', 'DstUDP', 'FragmentationAllowed', 'LoaderID', 'MessageLength',
                       'PortId', 'PortType', 'RxVlId', 'SamplingFrequency', 'ServiceType', 'SnmpID', 'SrcIP', 'SrcUDP']
        super().setattribs()


class ES_SndVL(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['BAG', 'Jitter', 'Lmax', 'Lmin', 'NetSelect', 'Redundancy',
                       'RtcPeriod', 'SWPort', 'SamplingFrequency', 'ServiceType', 'SubvlCount', 'VLID']
        super().setattribs()


class DstESNameList(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['DstESName']
        super().setattribs()


class ICDItem(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['ICDID']
        super().setattribs()


class ES_RcvVL(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['IntegrityCheck', 'Redundancy',
                       'SWPort', 'ServiceType', 'SkewMax', 'VLID']
        super().setattribs()


class EndSystem(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['ExtGuid', 'Guid',
                       'IpAddress', 'Name', 'SchedulingModel']
        super().setattribs()


class AesPhysPort(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['ExtGuid', 'Guid', 'Medium', 'Name', 'Speed']
        super().setattribs()


class TxVL(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['BAG', 'ExtGuid', 'Guid', 'HighIntegrity',
                       'MaxFrameSize', 'MinFrameSize', 'Name', 'NetworkInterface', 'VLID']
        super().setattribs()


class SrcComPort(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['DestTransportID', 'Guid', 'HighIntegrityMethod', 'IpDestAddress', 'IpDestAddressMethod', 'MaxMessageSize',
                       'MessagePeriod', 'PortType', 'QueueDepth', 'SourcePartitionID', 'SrcComPortID', 'SrcTransportID', 'SubVLID', 'TransportProtocol']
        super().setattribs()


class RxVL(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['ExtGuid', 'Guid', 'HighIntegrity', 'MaxFrameSize', 'MinFrameSize',
                       'Name', 'NetworkInterface', 'SrcMACAddress', 'SrcMACValidationEnabled', 'VLID']
        super().setattribs()


class DestComPort(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['DestComPortID', 'DestTransportID', 'ExtGuid', 'Guid', 'HighIntegrityMethod', 'IpDestAddress',
                       'MaxMessageSize', 'MessagePeriod', 'NetworkID', 'PortType', 'QueueDepth', 'TransportProtocol']
        super().setattribs()


class ApplicationPort(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['ApplicationPortDirection', 'ApplicationPortMessageSize', 'ApplicationPortName',
                       'ApplicationPortQueueDepth', 'ApplicationPortType', 'COMPortID', 'ExtGuid', 'Guid']
        super().setattribs()


class Settings(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['PartitionHMTable', 'RequiredMemorySize', 'allocDisable', 'appsIdleRelinquishEnabled', 'appsPriority', 'fpExcEnable', 'isrStackSize', 'maxEventQStallDuration',
                       'maxGlobalFDs', 'numDrivers', 'numFiles', 'numLogMsgs', 'numStackGuardPages', 'numWorkerTasks', 'selSvrQSize', 'syscallPermissions', 'watchDogDuration']
        super().setattribs()


class PseudoPartition(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['Id', 'Name', 'Type']
        super().setattribs()


class QueuingPort(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['Attribute', 'Direction', 'DriverName',
                       'MessageSize', 'Name', 'Protocol', 'QueueLength']
        super().setattribs()


class SamplingPort(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['Attribute', 'Direction', 'DriverName',
                       'MessageSize', 'Name', 'RefreshRate']
        super().setattribs()


class MemorySize(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['MemorySizeBss', 'MemorySizeData', 'MemorySizePersistentBss',
                       'MemorySizePersistentData', 'MemorySizeRoData', 'MemorySizeText']
        super().setattribs()


class AppQueuingPort(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['Direction', 'MessageSize',
                       'Name', 'Protocol', 'QueueLength']
        super().setattribs()


class AppSampingPort(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['Direction', 'MessageSize', 'Name', 'RefreshRate']
        super().setattribs()
