import argparse
import os
import re
import shutil
from typing import Dict, List, Set, Tuple
from urllib.parse import urlparse
from urllib.request import url2pathname

from lxml import etree
from quixote.core import qlog
from x3 import x3, xml2file, xml2tree

import common
from quixote.core import qlog
from ES_.eselemdefs import *
from ES_.templatedef import *

qlog = common.utility.NonVervoseLogger(qlog)

# 每个硬件对应的所有应用，key=硬件的名字(str)，value=应用的集合(set(x3))
_hardware_applications_dict: Dict[str, Set[x3]] = dict()

# 每个硬件名字对应的Guid，key=硬件的名字(str), value=硬件的Guid(str)
_hardware_guid_dict: Dict[str, str] = dict()

# 每个gpm硬件对应的生成xml的句柄， key=硬件的名字(str), value=x3(module.xml)
_module_handles: Dict[str, x3] = dict()

# 每个硬件对应的生成xml的句柄， key=硬件的名字(str), value=x3(es.xml)
_es_handles: Dict[str, x3] = dict()

# 每个硬件，对应键是硬件，值是一个List
_gpmapp_handles: Dict[str, List[Tuple[str, x3]]] = dict()

# 每个硬件对应的 ComPortTx/Port_Ref 和 ComPortRx/Port_Ref
_hardware_port_dict: Dict[str, Dict[str, Dict[str, x3]]] = dict()

# 交换机不生成分区，IP需要特殊处理。交换机列表如下
_switch_hardware_list = ['ARS_1A', 'ARS_1B', 'ARS_2A', 'ARS_2B',
                         'CCR_LEFT.ACS_LA', 'CCR_LEFT.ACS_LB', 'CCR_RIGHT.ACS_RA', 'CCR_RIGHT.ACS_RB']

# 交换机 atano，equipmentpos获取。key=hardware, value=tuple(atano, pos)
_switch_hardware_atapos: Dict[str, Tuple[str, str]] = dict()

# 交换机 hardware - macaddress 字典
_switch_hardware_macaddress_dict: Dict[str, str] = dict()

# 增加可选的分区名字转换
GPM_APPLICATION_NAME_SWITCH = 0
change_list = ['DLC_.*', 'FIDO_.*', 'FSM_.*', 'HM_.*', 'NTM_.*', 'SM_.*']

# ip地址对照表
_app_ipaddress_table = dict()

def is_a664_equipment(hardware):
    special_deal = ['IDULEFTOUTBOARD', 'IDURIGHTOUTBOARD',
                    'IDULEFTINBOARD', 'IDURIGHTINBOARD', 'IDUCENTER']
    if hardware in special_deal:
        # print('\033[91m' + 'bug in IDULEFTOUTBOARD!!,must deal with it' + '\033[0m')
        return True
    if -1 != hardware.find('RDIU_'):
        # RGW 对应到 RDIU设备， 默认为 A664设备
        return True
    applications = _hardware_applications_dict[hardware]
    for application in applications:
        if application.select('AnalogPort') or application.select('A429Port') or application.select('CANPort'):
            return False
        if application.select('HFSamplingPort') or application.select('HFQueuingPort') or application.select('A653QueuingPort') or application.select('A653SamplingPort'):
            continue
        if 0 == len(application):
            if 'A653ApplicationComponent' == application.tag:
                continue
            if 'HostedFunction' == application.tag:
                return False
        else:
            raise Exception('Error in judge is_a664_equipment')
            print('forget %s' % application.attrib('Guid'))
    return True


def getGpmClassATA(appinfo_root):
    '''
    # 这部分单独处理GPM的硬件，因为ATA号在 ICD -> GPMCLASS 中有问题
    '''
    return appinfo_root.select('.//GPMClass').attrib('ATA')


def getRGWATA(appinfo_root):
    '''
    # 这部分单独处理RGW的硬件，因为RGW文件头没有 GuidDef
    '''
    return appinfo_root.select('.//RIUApplicationClass').attrib('ATA')


def getSwitchInfo(hardware):
    '''
    # 这部分单独处理SWITCH的硬件
    '''
    return _switch_hardware_atapos[hardware]


def getComportTxByRxPortRef(rxPortRef):
    '''
    根据ComPortRx/Port_Ref获取对应ComPortTx
    '''
    txportref = rxPortRef.parent().select('TxPort_Ref')
    comportTx = [comportx for comportx in rxPortRef.parent().parent().selectall('.//ComPortTx') if comportx.attrib('Guid') == txportref.attrib('Guid')][0]
    return comportTx


def getUnicastComportRxByTxPortRef(txPortRef):
    '''
    根据ComPortTx/Port_Ref获取对应ComPortRx数量
    '''
    comportRxs = [rxport for rxport in txPortRef.parent().parent().selectall('.//ComPortRx') if rxport.select('.//TxPort_Ref').attrib('Guid') == txPortRef.parent().attrib('Guid')]
    if len(comportRxs) != 1:
        raise Exception('The comportTx is not unicast port')
    else:
        return comportRxs[0]


def _refactor_ipaddress(hardware, application_handle, partitionid):
    '''
    # 这里会根据IP地址生成规则，生成硬件的IP地址，并回写入ICD中
    # rules as follows: 10.ATA.EquipmentPosition.PartitionID
    :return: ipaddress(str)
    '''
    if hardware in _switch_hardware_list:
        atano, switch_pos = getSwitchInfo(hardware)
    elif -1 != hardware.find('GPM_'):
        atano = GPM_ATANO
    elif re.match('RGW\d\d_.*_.*', application_handle.attrib('Name')) is not None:
        atano = RGW_ATANO
    else:
        atano = icdreader.getclselem(
            application_handle.attrib('GuidDef')).attrib['ATA'][0:2]
    try:
        pos = icdreader.getelem(
            _hardware_guid_dict[hardware]).attrib['EquipmentPosition'] if hardware not in _switch_hardware_list else switch_pos
    except:
        print('{} is not A664 Equipment'.format(hardware))
        raise Exception('Error in refactor ipaddress')
    ipaddress = '10.{}.{}.{}'.format(atano, pos, partitionid)
    # generate ipaddress table -------------------------------------------------------------
    application_handle._elem.attrib['IpAddress'] = ipaddress
    if not _app_ipaddress_table.get(application_handle.attrib('Guid')):
        _app_ipaddress_table[application_handle.attrib('Guid')] = ipaddress
    elif _app_ipaddress_table[application_handle.attrib('Guid')] != ipaddress:
        raise Exception('ipaddress calculate error!')
    elif _app_ipaddress_table[application_handle.attrib('Guid')] == ipaddress:
        pass
    else:
        raise Exception('impossible condition!')
    return ipaddress


def write_back_ipaddress(appinfo_root):
    path = url2pathname(urlparse(appinfo_root._elem.base).path)
    xml2file(appinfo_root._elem, path)
    # _app_ipaddress_table
    x3roots = []
    # with open('ipaddress.txt', 'w') as filehandle:
    #     for i, j in _app_ipaddress_table.items():
    #         filehandle.write(i)
    #         filehandle.write("          ")
    #         filehandle.write(j)
    #         filehandle.write('\n')
    for fileroot, _, files in os.walk(args.ICD_DIR):
        for file in files:
            fpath = os.path.join(fileroot, file)
            x3root = x3(xml2tree(fpath).getroot())
            x3roots.append(x3root)
    for guid, ip in _app_ipaddress_table.items():
        x3rootlist = [root for root in x3roots if root.attrib('Guid') == guid]
        if len(x3rootlist) != 1:
            raise Exception('get x3root error!')
        x3rootlist[0]._elem.attrib['IpAddress'] = ip



def get_macaddress(hardware, IpAddress,port_ref):
    if _switch_hardware_macaddress_dict.get(hardware) is not None:
        # 这里不需要回写了
        return _switch_hardware_macaddress_dict[hardware]
    atano = IpAddress.split('.')[1] #getSwitchInfo(hardware)
    pos = IpAddress.split('.')[2]
    network = port_ref.parent().attrib('Network')
    guid = _hardware_guid_dict[hardware]
    if 'A' == network:
        macaddress = '2.0.0.' + \
            '{:x}'.format(int(atano)) + '.' + \
            '{:x}'.format(int(pos)) + '.' + '20'
    elif 'B' == network:
        macaddress = '2.0.0.' + \
            '{:x}'.format(int(atano)) + '.' + \
            '{:x}'.format(int(pos)) + '.' + '40'
    else:
        macaddress = '2.0.0.' + \
            '{:x}'.format(int(atano)) + '.' + \
            '{:x}'.format(int(pos)) + '.' + '60'
        print(
            '\033[91m' + 'how to calculate macaddress with network==both' + '\033[0m')
        # raise Exception('{} network must be A or B'.format(hardware))
    # icdhandle = icdreader.getelem(guid)
    # icdhandle.attrib['MACAddress'] = macaddress
    # path = url2pathname(urlparse(icdhandle.base).path)
    # xml2file(icdhandle.getroottree().getroot(), path)
    _switch_hardware_macaddress_dict[hardware] = macaddress
    return macaddress


def _build_global_info(appinfopath):
    a653tags = ['A653ApplicationComponent', 'SwitchApplication',
                'HostedFunction', 'RIUApplication', 'RemoteGateway']
    hardwaretags = ["LRU", "RIU", "ARS"]
    root = x3(xml2tree(appinfopath).getroot())
    for a653tag in a653tags:
        for a653node in root.selectall('.//' + a653tag):
            if not a653node.attrib('Hardware'):
                qlog.warn('{} do not content hardware'.format(a653node.attrib('Guid')))
                continue
            if not _hardware_applications_dict.get(a653node.attrib('Hardware')):
                _hardware_applications_dict[a653node.attrib('Hardware')] = list()
            _hardware_applications_dict[a653node.attrib('Hardware')].append(a653node)
            # endif
        # endfor
    # endfor
    for hardwaretag in hardwaretags:
        for hardwarenode in root.selectall('.//' + hardwaretag):
            hardware_guid = hardwarenode.attrib('Guid')
            _hardware_guid_dict[hardwarenode.attrib('Name')] = hardware_guid
    for hardwarenode in root.selectall('.//CCR/ACS'):
        _hardware_guid_dict[hardwarenode.parent().attrib('Name') + '.' + hardwarenode.attrib('Name')] = hardwarenode.attrib('Guid')
    for hardwarenode in root.selectall('.//CCR/GPM'):
        _hardware_guid_dict[hardwarenode.parent().attrib('Name') + '.' + hardwarenode.attrib('Name')] = hardwarenode.attrib('Guid')
    for hardware, application_handles in _hardware_applications_dict.items():
        if not is_a664_equipment(hardware):
            continue
        if hardware in _switch_hardware_list:
            _es_handles[hardware] = x3(Switch_Template().getroot())
        else:
            _es_handles[hardware] = x3(ES_Tepmlate(hardware).getroot())
        if -1 == hardware.find('GPM_'):
            continue
        _module_handles[hardware] = x3(Module_Template().getroot())
        _gpmapp_handles[hardware] = list()
        for application_handle in application_handles:
            _gpmapp_handles[hardware].append(
                (application_handle.attrib('Name'), x3(Application_Template().getroot())))
        # endfor
    # endfor
    # _switch_hardware_atapos
    for hardwarenode in root.selectall('.//CCR/ACS'):
        hardware = hardwarenode.parent().attrib('Name') + '.' + hardwarenode.attrib('Name')
        ata = hardwarenode.parent().attrib('ATA')[0:2]
        pos = hardwarenode.attrib('EquipmentPosition')
        _switch_hardware_atapos[hardware] = (ata, pos)
    # endfor
    for hardwarenode in root.selectall('.//ARS'):
        hardware = hardwarenode.attrib('Name')
        ata = icdreader.getclselem(hardwarenode.attrib('GuidDef')).attrib['ATA'][0:2]
        pos = hardwarenode.attrib('EquipmentPosition')
        _switch_hardware_atapos[hardware] = (ata, pos)
    # endif
    return root


def _calculate_multicast_ipaddress(vlid):
    third_pos = str((vlid >> 8) & 0xff)
    fourth_pos = str(vlid & 0xff)
    return '224.224.{}.{}'.format(third_pos, fourth_pos)


def _parse_virtuallink(vldir):
    root = x3(xml2tree(vldir).getroot())
    for tx_port_ref in root.selectall('.//ComPortTx/Port_Ref'):
        try:
            hardware = icdreader.base_node(x3(icdreader.getelem(tx_port_ref.attrib('Guid')))).attrib('Hardware')
        except:
            print(tx_port_ref.attrib('Guid'))
            raise Exception('get tx hardware in debug')
        if _hardware_port_dict.get(hardware) is None:
            _hardware_port_dict[hardware] = dict()
        if _hardware_port_dict[hardware].get('sendport') is None:
            _hardware_port_dict[hardware]['sendport'] = dict()
        if _hardware_port_dict[hardware]['sendport'].get(tx_port_ref.parent().attrib('ID')) is not None:
            raise Exception('exception in debug')
        _hardware_port_dict[hardware]['sendport'][tx_port_ref.parent().attrib('ID')] = tx_port_ref
    for rx_port_ref in root.selectall('.//ComPortRx/Port_Ref'):
        try:
            hardware = icdreader.base_node(x3(icdreader.getelem(rx_port_ref.attrib('Guid')))).attrib('Hardware')
        except:
            print(rx_port_ref.attrib('Guid'))
            raise Exception('get rx hardware error')
        if _hardware_port_dict.get(hardware) is None:
            _hardware_port_dict[hardware] = dict()
        if _hardware_port_dict[hardware].get('recvport') is None:
            _hardware_port_dict[hardware]['recvport'] = dict()
        if _hardware_port_dict[hardware]['recvport'].get(rx_port_ref.parent().attrib('ID')) is not None:
            raise Exception('{} already exists in hardware: {}, Guid is {}'.format(rx_port_ref.attrib(
                'Guid'), hardware, _hardware_port_dict[hardware]['recvport'].get(rx_port_ref.parent().attrib('ID')).attrib('Guid')))
        _hardware_port_dict[hardware]['recvport'][rx_port_ref.parent().attrib('ID')] = rx_port_ref
    # endfor


def _generate_partitions():
    for hardware, application_handles in _hardware_applications_dict.items():
        if not is_a664_equipment(hardware):
            continue
        elif hardware in _switch_hardware_list:
            if len(application_handles) == 1:
                application_handle = application_handles[0]
            else:
                raise Exception('{} has more than one application'.format(hardware))
            # !if
            _refactor_ipaddress(hardware, application_handle, 0)
            continue
        elif -1 != hardware.find('GPM_'):
            startpartitionid = 1
        else:
            startpartitionid = 0
        application_handles.sort(key=lambda x: x.attrib('Name'))
        for application_handle in application_handles:
            _generate_partitions_detail(
                application_handle, hardware, startpartitionid)
            startpartitionid = startpartitionid + 1
        # endfor
    # endfor


def _generate_partitions_detail(application_handle, hardware, partitionid):
    application_name = application_handle.attrib('Name')

    # 生成 es.xml 的 PartitionItem-----------------------------------------------------
    partitionitem = PartitionItem()
    partitionitem.Name = application_name
    partitionitem.PartitionID = str(partitionid)
    partitionitem.IPAddress = _refactor_ipaddress(hardware, application_handle, partitionid)
    partitionitem_elem = etree.Element(PartitionItem.__name__, partitionitem.toOrderedDict())
    _es_handles[hardware].select('.//EndSystemTable')._elem.append(partitionitem_elem)

    if -1 == hardware.find('GPM_'):
        return
    # 生成 module.xml 的 Applications--------------------------------------------------
    application = etree.Element('Application')
    application.set('Name', application_name)
    xi_include = etree.Element('xi_include')
    xi_include.set('href', application_name + '.xml')
    application.append(xi_include)
    _module_handles[hardware].select(
        './/Applications')._elem.append(application)

    # 生成 module.xml 的 Payloads----------------------------------------------------
    partition_payload = etree.Element('PartitionPayload')
    partition_payload.set('NameRef', application_name)
    _module_handles[hardware].select(
        './/Payloads')._elem.append(partition_payload)

    # 生成 module.xml 的 Partitions----------------------------------------------------
    partition = etree.Element('Partition')
    partition.set('Name', application_name)
    partition.set('Id', str(partitionid))
    partition_description = etree.Element('PartitionDescription')
    partition.append(partition_description)
    clsroot = icdreader.getclselem(application_handle.attrib('GuidDef'))
    partition_application = etree.Element('Application')
    partition_application.set('NameRef', application_name)
    partition_description.append(partition_application)
    partition_sharedLibraryRegion = etree.Element('SharedLibraryRegion')
    partition_sharedLibraryRegion.set('NameRef', 'pos')
    partition_description.append(partition_sharedLibraryRegion)
    partition_description.append(Elem_Settings('0x{:08X}'.format(
        int(clsroot.attrib['RequiredMemorySize'])))._elem)
    _module_handles[hardware].select('.//Partitions')._elem.append(partition)


def _generate_message_port():
    for hardware, message_info in _hardware_port_dict.items():
        if not is_a664_equipment(hardware):
            raise Exception(
                '{} is not a664 device but appeared in virtuallinks.xml'.format(hardware))
        if hardware in _switch_hardware_list:
            _generate_switch_application(hardware, message_info)
            _generate_switch_endsystem(hardware, message_info)
            _generate_switch_vl(hardware, message_info)
            continue
        _generate_gpm_pseudopartition(hardware, message_info)
        _generate_gpm_connections(hardware, message_info)
        _generate_es_messageports(hardware, message_info)
        _generate_es_vl(hardware, message_info)
        _generate_gpm_application(hardware, message_info)


def _generate_gpm_pseudopartition(hardware, message_info):
    if _module_handles.get(hardware) is None:
        return
    _module_handle = _module_handles[hardware]
    for portid, tx_port_ref in message_info['sendport'].items():
        if -1 != icdreader.getelem(tx_port_ref.attrib('Guid')).tag.find('Queuing'):
            pseudopartition_port = QueuingPort()
        elif -1 != icdreader.getelem(tx_port_ref.attrib('Guid')).tag.find('Sampling'):
            pseudopartition_port = SamplingPort()
        else:
            raise Exception('tag error')
        # endif
        clselem = icdreader.getclselem(icdreader.getelem(
            tx_port_ref.attrib('Guid')).attrib['GuidDef'])
        pseudopartition_port.Attribute = 'PSEUDO_PORT'
        pseudopartition_port.DriverName = 'a664_driver'
        pseudopartition_port.Direction = 'SOURCE' if clselem.attrib[
            'Direction'] == 'Destination' else 'DESTINATION'
        pseudopartition_port.MessageSize = clselem.attrib['MessageSize']
        pseudopartition_port.Name = 'pseudoport_a664_tx_' + portid
        if -1 != icdreader.getelem(tx_port_ref.attrib('Guid')).tag.find('Queuing'):
            pseudopartition_port.Protocol = "RECEIVER_DISCARD" if clselem.attrib[
                'Direction'] == 'Destination' else 'NOT_APPLICABLE'
            pseudopartition_port.QueueLength = clselem.attrib['QueueLength']
            pseudopartition_port_elem = etree.Element(
                QueuingPort.__name__, pseudopartition_port.toOrderedDict())
            _module_handle.select('.//PseudoPartition/PseudoPartitionDescription/Ports')._elem.insert(
                len(_module_handle.selectall('.//PseudoPartitionDescription/Ports/QueuingPort')), pseudopartition_port_elem)
        elif -1 != icdreader.getelem(tx_port_ref.attrib('Guid')).tag.find('Sampling'):
            pseudopartition_port.RefreshRate = str(
                int(clselem.attrib['RefreshPeriod']) / 1000)
            pseudopartition_port_elem = etree.Element(
                SamplingPort.__name__, pseudopartition_port.toOrderedDict())
            _module_handle.select(
                './/PseudoPartition/PseudoPartitionDescription/Ports')._elem.append(pseudopartition_port_elem)
        # endif
    # endfor
    for portid, rx_port_ref in message_info['recvport'].items():
        if -1 != icdreader.getelem(rx_port_ref.attrib('Guid')).tag.find('Queuing'):
            pseudopartition_port = QueuingPort()
        elif -1 != icdreader.getelem(rx_port_ref.attrib('Guid')).tag.find('Sampling'):
            pseudopartition_port = SamplingPort()
        else:
            raise Exception('tag error')
        # endif
        clselem = icdreader.getclselem(icdreader.getelem(
            rx_port_ref.attrib('Guid')).attrib['GuidDef'])
        pseudopartition_port.Attribute = 'PSEUDO_PORT'
        pseudopartition_port.DriverName = 'a664_driver'
        pseudopartition_port.Direction = 'SOURCE' if clselem.attrib[
            'Direction'] == 'Destination' else 'DESTINATION'
        pseudopartition_port.MessageSize = clselem.attrib['MessageSize']
        pseudopartition_port.Name = 'pseudoport_a664_rx_' + portid
        if -1 != icdreader.getelem(rx_port_ref.attrib('Guid')).tag.find('Queuing'):
            pseudopartition_port.Protocol = "RECEIVER_DISCARD" if clselem.attrib[
                'Direction'] == 'Destination' else 'NOT_APPLICABLE'
            pseudopartition_port.QueueLength = clselem.attrib['QueueLength']
            pseudopartition_port_elem = etree.Element(
                QueuingPort.__name__, pseudopartition_port.toOrderedDict())
            _module_handle.select('.//PseudoPartition/PseudoPartitionDescription/Ports')._elem.insert(
                len(_module_handle.selectall('.//PseudoPartitionDescription/Ports/QueuingPort')), pseudopartition_port_elem)
        elif -1 != icdreader.getelem(rx_port_ref.attrib('Guid')).tag.find('Sampling'):
            pseudopartition_port.RefreshRate = str(
                int(clselem.attrib['RefreshPeriod']) / 1000)
            pseudopartition_port_elem = etree.Element(
                SamplingPort.__name__, pseudopartition_port.toOrderedDict())
            _module_handle.select(
                './/PseudoPartition/PseudoPartitionDescription/Ports')._elem.append(pseudopartition_port_elem)
        # endif
    # endfor


def _generate_gpm_connections(hardware, message_info):
    if _module_handles.get(hardware) is None:
        return
    _module_handle = _module_handles[hardware]
    for portid, rx_port_ref in message_info['recvport'].items():
        application_info = icdreader.getelem(rx_port_ref.attrib('Guid'))
        channel = etree.Element('Channel')
        channel.set('Id', str(len(_module_handle.selectall(
            './/Connections/Channel')._group) + 1))
        source = etree.Element('Source')
        destination = etree.Element('Destination')
        source.set('PartitionNameRef', 'AfdxDriverPartition')
        source.set('PortNameRef', 'pseudoport_a664_rx_' + portid)
        destination.set('PartitionNameRef', icdreader.base_node(x3(application_info)).attrib('Name'))
        destination.set('PortNameRef', application_info.attrib['Name'])
        channel.append(source)
        channel.append(destination)
        _module_handle.select('.//Connections')._elem.append(channel)
    for portid, tx_port_ref in message_info['sendport'].items():
        application_info = icdreader.getelem(tx_port_ref.attrib('Guid'))
        channel = etree.Element('Channel')
        channel.set('Id', str(len(_module_handle.selectall(
            './/Connections/Channel')._group) + 1))
        source = etree.Element('Source')
        destination = etree.Element('Destination')
        source.set('PartitionNameRef', icdreader.base_node(x3(application_info)).attrib('Name'))
        source.set('PortNameRef', application_info.attrib['Name'])
        destination.set('PartitionNameRef', 'AfdxDriverPartition')
        destination.set('PortNameRef', 'pseudoport_a664_tx_' + portid)
        channel.append(source)
        channel.append(destination)
        _module_handle.select('.//Connections')._elem.append(channel)


def _generate_es_messageports(hardware, message_info):
    _es_handle = _es_handles[hardware]
    # 有的设备没有发送，故没有 sendport. 梵工没生成这部分ES
    if message_info.get('sendport') is None:
        print('\033[91m' +
              '{} does not have sendport'.format(hardware) + '\033[0m')
    if message_info.get('recvport') is None:
        print('\033[91m' +
              '{} does not have recvport'.format(hardware) + '\033[0m')
    if message_info.get('sendport') is not None:
        for portid, tx_port_ref in message_info['sendport'].items():
            matchresult = re.match('RGW\d\d_.*_.*', tx_port_ref.attrib('Name'))
            if matchresult is None:
                clselem = icdreader.getclselem(icdreader.getelem(
                    tx_port_ref.attrib('Guid')).attrib['GuidDef'])
            else:
                clselem = icdreader.getelem(tx_port_ref.attrib('Guid'))
            virtuallink = tx_port_ref.parent().parent()
            application_name = icdreader.base_node(x3(icdreader.getelem(tx_port_ref.attrib('Guid')))).attrib('Name')
            sendport = SendPort()
            sendport.BufferNum = '1' if - \
                1 != clselem.tag.find('Sampling') else clselem.attrib['QueueLength']
            if tx_port_ref.parent().attrib('IPDestAddrFormat') != 'MULTICAST':
                rx_port_ref = getUnicastComportRxByTxPortRef(tx_port_ref).select('.//Port_Ref')
                # sendport.DstIP = _get_icd_root(icdreader.getelem(rx_port_ref.attrib('Guid'))).attrib['IpAddress']
                sendport.DstIP = _app_ipaddress_table[icdreader.base_node(x3(icdreader.getelem(rx_port_ref.attrib('Guid')))).attrib('Guid')]
                sendport.DstUDP = rx_port_ref.parent().attrib('UdpDstId')
            else:
                sendport.DstIP = _calculate_multicast_ipaddress(int(virtuallink.attrib('ID')))
                sendport.DstUDP = [rxport for rxport in tx_port_ref.parent().parent().selectall('.//ComPortRx') if rxport.select('.//TxPort_Ref').attrib('Guid') == tx_port_ref.parent().attrib('Guid')][0].attrib('UdpDstId')
            # !if
            sendport.FragmentationAllowed = '1' if int(clselem.attrib['MessageSize']) > int(
                virtuallink.attrib('MTU')) else '0'
            sendport.MessageLength = clselem.attrib['MessageSize']
            sendport.SamplingFrequency = clselem.attrib['SamplePeriod'] if clselem.get('SamplePeriod') else clselem.attrib['RefreshPeriod']
            sendport.LoaderID = '0'
            sendport.PartitionId = [partition.attrib('PartitionID') for partition in _es_handle.selectall(
                './/PartitionItem') if partition.attrib('Name') == application_name][0]
            sendport.PortId = tx_port_ref.parent().attrib('ID')
            sendport.ServiceType = '0' 
            sendport.PortType = '0' if - \
                1 != clselem.tag.find('Sampling') else '1'
            sendport.SnmpID = '0'
            sendport.SrcUDP = tx_port_ref.parent().attrib('UdpSrcId')
            sendport.TxSubvlId = tx_port_ref.parent().attrib('SubVLID')
            sendport.TxVlId = virtuallink.attrib('ID')
            sendport_elem = etree.Element('SendPort', sendport.toOrderedDict())
            _es_handle.select('.//EndSystemTable')._elem.append(sendport_elem)
        # endfor
    # endif
    if message_info.get('recvport') is not None:
        for portid, rx_port_ref in message_info['recvport'].items():
            matchresult = re.match('RGW\d\d_.*_.*', rx_port_ref.attrib('Name'))
            if matchresult is None:
                clselem = icdreader.getclselem(icdreader.getelem(
                    rx_port_ref.attrib('Guid')).attrib['GuidDef'])
            else:
                clselem = icdreader.getelem(rx_port_ref.attrib('Guid'))
            virtuallink = rx_port_ref.parent().parent()
            receivePort = ReceivePort()
            receivePort.BufferNum = '1' if - \
                1 != clselem.tag.find('Sampling') else clselem.attrib['QueueLength']
            comport_tx = [comport_tx for comport_tx in virtuallink.selectall('.//ComPortTx') if
                          comport_tx.attrib('Guid') == rx_port_ref.parent().select(
                              './/TxPort_Ref').attrib('Guid')][0]
            receivePort.DstIP = _app_ipaddress_table[
                icdreader.base_node(x3(icdreader.getelem(rx_port_ref.attrib('Guid')))).attrib(
                    'Guid')] if comport_tx.attrib(
                'IPDestAddrFormat') != 'MULTICAST' else _calculate_multicast_ipaddress(int(virtuallink.attrib('ID')))
            receivePort.DstUDP = rx_port_ref.parent().attrib('UdpDstId')
            receivePort.FragmentationAllowed = '1' if int(clselem.attrib['MessageSize']) > int(
                virtuallink.attrib('MTU')) else '0'
            receivePort.LoaderID = '0'
            receivePort.MessageLength = clselem.attrib['MessageSize']
            # receivePort.SrcIP = _get_icd_root(icdreader.getelem(comport_tx.select('.//Port_Ref').attrib('Guid'))).attrib['IpAddress']
            try:
                receivePort.SrcIP = _app_ipaddress_table[
                    icdreader.base_node(x3(icdreader.getelem(comport_tx.select('.//Port_Ref').attrib('Guid')))).attrib(
                        'Guid')]
            except:
                print('')
            receivePort.PortId = rx_port_ref.parent().attrib('ID')
            receivePort.ServiceType = '0' 
            receivePort.RxVlId = virtuallink.attrib('ID')
            receivePort.SamplingFrequency = clselem.attrib['SamplePeriod'] if clselem.get('SamplePeriod') else clselem.attrib['RefreshPeriod']
            receivePort.PortType = '0' if - \
                1 != clselem.tag.find('Sampling') else '1'
            receivePort.SnmpID = '0'
            receivePort.SrcUDP = comport_tx.attrib('UdpSrcId')
            receivePort_elem = etree.Element(
                'ReceivePort', receivePort.toOrderedDict())
            _es_handle.select(
                './/EndSystemTable')._elem.append(receivePort_elem)
        # endfor
    # endif


def _generate_es_vl(hardware, message_info):
    _es_handle = _es_handles[hardware]
    if message_info.get('sendport') is not None:
        for portid, tx_port_ref in message_info['sendport'].items():
            virtuallink = tx_port_ref.parent().parent()
            if virtuallink.attrib('ID') in [send_vl.attrib('VLID') for send_vl in _es_handle.selectall('.//ES_SndVL')]:
                continue
            matchresult = re.match('RGW\d\d_.*_.*', tx_port_ref.attrib('Name'))
            if matchresult is None:
                clselem = icdreader.getclselem(icdreader.getelem(
                    tx_port_ref.attrib('Guid')).attrib['GuidDef'])
            else:
                clselem = icdreader.getelem(tx_port_ref.attrib('Guid'))
            sendvl = ES_SndVL()
            sendvl.BAG = str(int(float(virtuallink.attrib('BAG'))))
            sendvl.Jitter = virtuallink.attrib('AesJitter')
            sendvl.Lmax = virtuallink.attrib('MTU')
            sendvl.Lmin = "64"
            sendvl.SamplingFrequency = clselem.attrib['RefreshPeriod']
            sendvl.ServiceType = '0' 
            if clselem.attrib['Networks'] == 'A':
                sendvl.NetSelect = '1'
            elif clselem.attrib['Networks'] == 'B':
                sendvl.NetSelect = '2'
            elif clselem.attrib['Networks'] == 'Both':
                sendvl.NetSelect = '3'
            sendvl.Redundancy = '1'
            sendvl.RtcPeriod = '1000'
            sendvl.SWPort = '0'
            sendvl.SubvlCount = str(len(virtuallink.selectall('.//SubVL')))
            sendvl.VLID = virtuallink.attrib('ID')
            sendvl_elem = etree.Element('ES_SndVL', sendvl.toOrderedDict())
            hardware_set = set()
            portid_set = set()
            for rxPort_Ref in virtuallink.selectall('.//ComPortRx/Port_Ref'):
                txPort_Ref = [txPort_Ref for txPort_Ref in virtuallink.selectall(
                    './/ComPortTx/Port_Ref') if txPort_Ref.parent().attrib('Guid') == rxPort_Ref.parent().select('.//TxPort_Ref').attrib('Guid')][0]
                hardware_set.add(icdreader.base_node(x3(icdreader.getelem(rxPort_Ref.attrib('Guid')))).attrib('Hardware'))
                portid_set.add(txPort_Ref.parent().attrib('ID'))
            # endfor
            for hd in hardware_set:
                dstESNameList = DstESNameList()
                dstESNameList.DstESName = hd
                dstESNameList_elem = etree.Element(
                    'DstESNameList', dstESNameList.toOrderedDict())
                sendvl_elem.append(dstESNameList_elem)
            # endfor
            for portid in portid_set:
                iCDItem = ICDItem()
                iCDItem.ICDID = portid
                iCDItem_elem = etree.Element(
                    'ICDItem', iCDItem.toOrderedDict())
                sendvl_elem.append(iCDItem_elem)
            # endfor
            _es_handle.select('.//EndSystemTable')._elem.append(sendvl_elem)
        # endfor
    # endif
    if message_info.get('recvport') is not None:
        for portid, rx_port_ref in message_info['recvport'].items():
            virtuallink = rx_port_ref.parent().parent()
            if virtuallink.attrib('ID') in [recv_vl.attrib('VLID') for recv_vl in _es_handle.selectall('.//ES_RcvVL')]:
                continue
            recvl = ES_RcvVL()
            recvl.IntegrityCheck = '1'
            recvl.Redundancy = '1'
            recvl.SWPort = '0'
            recvl.ServiceType = '0'
            recvl.SkewMax = '100'
            recvl.VLID = virtuallink.attrib('ID')
            recvl_elem = etree.Element('ES_RcvVL', recvl.toOrderedDict())
            dstESNameList = DstESNameList()
            dstESNameList.DstESName = icdreader.base_node(x3(icdreader.getelem(rx_port_ref.attrib('Guid')))).attrib('Hardware')
            dstESNameList_elem = etree.Element(
                'DstESNameList', dstESNameList.toOrderedDict())
            recvl_elem.append(dstESNameList_elem)
            portid_set = set()
            for rx in virtuallink.selectall('.//ComPortRx/Port_Ref'):
                if icdreader.base_node(x3(icdreader.getelem(rx.attrib('Guid')))).attrib('Hardware') == hardware:
                    portid_set.add(rx.parent().attrib('ID'))
            for portid in portid_set:
                iCDItem = ICDItem()
                iCDItem.ICDID = portid
                iCDItem_elem = etree.Element(
                    'ICDItem', iCDItem.toOrderedDict())
                recvl_elem.append(iCDItem_elem)
            _es_handle.select('.//EndSystemTable')._elem.append(recvl_elem)
        # endfor
    # endif


def _generate_gpm_application(hardware, message_info):
    if -1 == hardware.find('GPM_'):
        return
    # application_name_set = set()
    tx_port_refs = list()
    rx_port_refs = list()
    for _, tx_port_ref in message_info['sendport'].items():
        if tx_port_ref.attrib('Name') not in [port.attrib('Name') for port in tx_port_refs]:
            tx_port_refs.append(tx_port_ref)
    for _, rx_port_ref in message_info['recvport'].items():
        if rx_port_ref.attrib('Name') not in [port.attrib('Name') for port in rx_port_refs]:
            rx_port_refs.append(rx_port_ref)
    port_refs = tx_port_refs + rx_port_refs
    for (appname, _gpmapp_handle) in _gpmapp_handles[hardware]:
        icdhandle = [handle for handle in _hardware_applications_dict[hardware] if handle.attrib('Name') == appname][0]
        clselemroot = x3(icdreader.getclselem(icdhandle.attrib('GuidDef')))._elem
        memorysize = MemorySize()
        memorysize.MemorySizeBss = '0x{:08X}'.format(
            int(clselemroot.attrib['MemoryBssSize']))
        memorysize.MemorySizeData = '0x{:08X}'.format(
            int(clselemroot.attrib['MemoryDataSize']))
        memorysize.MemorySizePersistentBss = '0x{:08X}'.format(
            int(clselemroot.attrib['MemoryPersistentBssSize']))
        memorysize.MemorySizePersistentData = '0x{:08X}'.format(
            int(clselemroot.attrib['MemoryPersistentDataSize']))
        memorysize.MemorySizeRoData = '0x{:08X}'.format(
            int(clselemroot.attrib['MemoryRoDataSize']))
        memorysize.MemorySizeText = '0x{:08X}'.format(
            int(clselemroot.attrib['MemoryTextSize']))
        memorysize_elem = etree.Element(
            MemorySize.__name__, memorysize.toOrderedDict())
        _gpmapp_handle._elem.append(memorysize_elem)
        _gpmapp_handle._elem.append(etree.Element('Ports'))



    for port_ref in port_refs:
        application_port = icdreader.getelem(port_ref.attrib('Guid'))
        application_name = icdreader.base_node(x3(application_port)).attrib('Name')
        clselem = x3(icdreader.getclselem(application_port.attrib['GuidDef']))
        # clselemroot = clselem.getroot()._elem
        _gpmapp_handle = [_gpmapp_handle for (appname, _gpmapp_handle) in _gpmapp_handles[hardware] if appname == application_name][0]
        # if application_name not in application_name_set:
        #     application_name_set.add(application_name)
        #     memorysize = MemorySize()
        #     memorysize.MemorySizeBss = '0x{:08X}'.format(
        #         int(clselemroot.attrib['MemoryBssSize']))
        #     memorysize.MemorySizeData = '0x{:08X}'.format(
        #         int(clselemroot.attrib['MemoryDataSize']))
        #     memorysize.MemorySizePersistentBss = '0x{:08X}'.format(
        #         int(clselemroot.attrib['MemoryPersistentBssSize']))
        #     memorysize.MemorySizePersistentData = '0x{:08X}'.format(
        #         int(clselemroot.attrib['MemoryPersistentDataSize']))
        #     memorysize.MemorySizeRoData = '0x{:08X}'.format(
        #         int(clselemroot.attrib['MemoryRoDataSize']))
        #     memorysize.MemorySizeText = '0x{:08X}'.format(
        #         int(clselemroot.attrib['MemoryTextSize']))
        #     memorysize_elem = etree.Element(
        #         MemorySize.__name__, memorysize.toOrderedDict())
        #     _gpmapp_handle._elem.append(memorysize_elem)
        #     _gpmapp_handle._elem.append(etree.Element('Ports'))
        if -1 != application_port.tag.find('Queuing'):
            queuingport = AppQueuingPort()
            queuingport.Direction = clselem.attrib('Direction').upper()
            queuingport.MessageSize = clselem.attrib('MessageSize')
            #2019-04-03 02:43:30 临时用一下
            #queuingport.Name = clselem.attrib('Name')
            queuingport.Name = application_port.attrib['Name']
            queuingport.Protocol = 'NOT_APPLICABLE' if 'DESTINATION' == queuingport.Direction else 'RECEIVER_DISCARD'
            queuingport.QueueLength = clselem.attrib('QueueLength')
            queuingport_elem = etree.Element(
                'QueuingPort', queuingport.toOrderedDict())
            _gpmapp_handle.select('.//Ports')._elem.append(queuingport_elem)
        elif -1 != application_port.tag.find('Sampling'):
            samplingport = AppSampingPort()
            samplingport.Direction = clselem.attrib('Direction').upper()
            samplingport.MessageSize = clselem.attrib('MessageSize')
            samplingport.Name = application_port.attrib['Name']
            samplingport.RefreshRate = str(
                int(clselem.attrib('RefreshPeriod')) / 1000)
            samplingport_elem = etree.Element(
                'SamplingPort', samplingport.toOrderedDict())
            _gpmapp_handle.select('.//Ports')._elem.append(samplingport_elem)
        else:
            raise Exception("Impossible")


def _generate_switch_bindings(hardware, port_refs, _es_handle):
    icmpbindings = etree.Element('ICMPBindings')
    snmpbindings = etree.Element('SNMPBindings')
    icmp_portpair = etree.Element('PortPair')
    snmp_portpair = etree.Element('PortPair')
    for port_ref in port_refs:
        if hardware != icdreader.base_node(x3(icdreader.getelem(port_ref.attrib('Guid')))).attrib('Hardware'):
            continue
        if -1 != port_ref.attrib('Name').find('ICMP_ECHO_REQUEST_RX'):
            icmp_portpair.set('DestComPortID', port_ref.parent().attrib('ID'))
        # endif
        if -1 != port_ref.attrib('Name').find('ICMP_ECHO_RESPONSE_TX'):
            icmp_portpair.set('SrcComPortID', port_ref.parent().attrib('ID'))
        # endif
        if -1 != port_ref.attrib('Name').find('ATE_MIB_REQUEST_RX'):
            snmp_portpair.set('DestComPortID', port_ref.parent().attrib('ID'))
        # endif
        if -1 != port_ref.attrib('Name').find('ATE_MIB_RESPONSE_TX'):
            snmp_portpair.set('SrcComPortID', port_ref.parent().attrib('ID'))
        # endif
    icmpbindings.append(icmp_portpair)
    snmpbindings.append(snmp_portpair)
    _es_handle.select('.//ICMPBindings')._elem.append(icmp_portpair)
    _es_handle.select('.//SNMPBindings')._elem.append(snmp_portpair)


def _generate_switch_application(hardware, message_info):
    if _es_handles.get(hardware) is None:
        return
    _es_handle = _es_handles[hardware]
    port_refs = list()
    for _, tx_port_ref in message_info['sendport'].items():
        port_refs.append(tx_port_ref)
    for _, rx_port_ref in message_info['recvport'].items():
        port_refs.append(rx_port_ref)
    _generate_switch_bindings(hardware, port_refs, _es_handle)
    for port_ref in port_refs:
        if -1 != port_ref.attrib('Name').find('ATE_MIB_REQUEST_RX'):
            continue
        if -1 != port_ref.attrib('Name').find('ICMP_ECHO_REQUEST_RX'):
            continue
        if -1 != port_ref.attrib('Name').find('ICMP_ECHO_RESPONSE_TX'):
            continue
        if -1 != port_ref.attrib('Name').find('ATE_MIB_RESPONSE_TX'):
            continue
        clselem = icdreader.getclselem(icdreader.getelem(
            port_ref.attrib('Guid')).attrib['GuidDef'])
        applicationport = ApplicationPort()
        applicationport.ApplicationPortDirection = 'Transmit' if clselem.attrib[
            'Direction'] == 'Source' else 'Receive'
        applicationport.ApplicationPortMessageSize = clselem.attrib['MessageSize']
        applicationport.ApplicationPortName = clselem.attrib['Name']
        applicationport.ApplicationPortQueueDepth = clselem.get(
            'QueueLength', '1')
        applicationport.ApplicationPortType = 'Sampling' if - \
            1 != clselem.tag.find('Sampling') else 'Queuing'
        applicationport.COMPortID = port_ref.parent().attrib('ID')
        applicationport.ExtGuid = '123'
        applicationport.Guid = port_ref.attrib('Guid')
        applicationport_elem = etree.Element(
            ApplicationPort.__name__, applicationport.toOrderedDict())
        _es_handle.select(
            './/ApplicationPorts')._elem.append(applicationport_elem)


def _generate_switch_endsystem(hardware, message_info):
    _es_handle = _es_handles[hardware]
    # switch_path = args.SW_PATH
    # switch_root = x3(xml2tree(switch_path).getroot())
    for _, tx_port_ref in message_info['sendport'].items():
        application = icdreader.base_node(x3(icdreader.getelem(tx_port_ref.attrib('Guid'))))
        ipaddress = _refactor_ipaddress(hardware, application, '0')
        break  # 一个交换机只有一个应用，所以只写一次就好
    # print('\033[91m' + 'error in SwitchNetConfig，just write down' + '\033[0m')
    # 这里 SwitchNetConfig 生成错误，暂时写死
    # for endsystem in switch_root.selectall('.//EndSystems/EndSystem'):
    #     if hardware != endsystem.attrib('Name'):
    #         continue
    #     endsystem_dstelem = _es_handle.select('.//EndSystem')
    #     endsystem_dstelem.set('ExtGuid', '123')
    #     endsystem_dstelem.set('Guid', endsystem.attrib('Guid'))
    #     endsystem_dstelem.set('IpAddress', ipaddress)
    #     endsystem_dstelem.set('Name', hardware)
    #     endsystem_dstelem.set('SchedulingModel', 'No Contention')
    #     aes_physport = AesPhysPort()
    #     aes_physport.ExtGuid = '123'
    #     aes_physport.Guid = endsystem.select('.//AesPhysPort').attrib('Guid')
    #     aes_physport.Medium = endsystem.select('.//AesPhysPort').attrib('Medium')
    #     aes_physport.Name = endsystem.select('.//AesPhysPort').attrib('Name')
    #     aes_physport.Speed = endsystem.select('.//AesPhysPort').attrib('Speed')
    #     aes_physport_elem = etree.Element(AesPhysPort.__name__, aes_physport.toOrderedDict())
    #     endsystem_dstelem.append(aes_physport_elem)
    endsystem_dstelem = _es_handle.select('.//EndSystem')
    endsystem_dstelem._elem.set('ExtGuid', '123')
    endsystem_dstelem._elem.set('Guid', str(uuid.uuid4()))
    endsystem_dstelem._elem.set('IpAddress', ipaddress)
    endsystem_dstelem._elem.set('Name', hardware)
    endsystem_dstelem._elem.set('SchedulingModel', 'No Contention')
    aes_physport = AesPhysPort()
    aes_physport.ExtGuid = '123'
    aes_physport.Guid = str(uuid.uuid4())
    aes_physport.Medium = 'COPPER'
    aes_physport.Name = 'INTERNAL'
    aes_physport.Speed = '100'
    aes_physport_elem = etree.Element(
        AesPhysPort.__name__, aes_physport.toOrderedDict())
    endsystem_dstelem._elem.append(aes_physport_elem)


def _generate_switch_vl(hardware, message_info):
    _es_handle = _es_handles[hardware]
    for _, tx_port_ref in message_info['sendport'].items():
        virtuallink = tx_port_ref.parent().parent()
        clselem = icdreader.getclselem(icdreader.getelem(
            tx_port_ref.attrib('Guid')).attrib['GuidDef'])
        txvl = TxVL()
        # txvl.BAG = str(int(float(virtuallink.attrib('BAG'))))
        txvl.BAG = '128'
        txvl.ExtGuid = '123'
        txvl.Guid = virtuallink.attrib('Guid')
        txvl.HighIntegrity = 'False'
        txvl.MaxFrameSize = virtuallink.attrib('MTU')
        txvl.MinFrameSize = "64"
        txvl.Name = virtuallink.attrib('Name')
        txvl.NetworkInterface = virtuallink.attrib('Networks')
        txvl.VLID = virtuallink.attrib('ID')
        txvl_elem = etree.Element(TxVL.__name__, txvl.toOrderedDict())
        srccomport = SrcComPort()
        srccomport.DestTransportID = tx_port_ref.parent().attrib('UdpSrcId')
        srccomport.Guid = tx_port_ref.attrib('Guid')
        srccomport.HighIntegrityMethod = 'None'
        if 'MULTICAST' == tx_port_ref.parent().attrib('IPDestAddrFormat'):
            srccomport.IpDestAddress = _calculate_multicast_ipaddress(
                int(txvl.VLID))
        else:
            rx = [TxPort_Ref.parent().select('.//Port_Ref') for TxPort_Ref in virtuallink.selectall(
                './/ComPortRx/TxPort_Ref') if TxPort_Ref.attrib('Guid') == tx_port_ref.parent().attrib('Guid')][0]
            # srccomport.IpDestAddress = icdreader.getelem(
            #     rx.attrib('Guid')).getroottree().getroot().attrib['IpAddress']
            srccomport.IpDestAddress = _app_ipaddress_table[
                icdreader.base_node(x3(icdreader.getelem(rx.attrib('Guid')))).attrib(
                    'Guid')]
        srccomport.IpDestAddressMethod = 'SAP' if -1 != tx_port_ref.attrib('Name').find(
            'ICMP_ECHO_RESPONSE_TX') or -1 != tx_port_ref.attrib('Name').find('ATE_MIB_RESPONSE_TX') else 'Static'
        srccomport.MaxMessageSize = clselem.attrib['MessageSize']
        srccomport.MessagePeriod = '9'
        srccomport.PortType = 'Queuing' if -1 != clselem.tag.find(
            'Queuing') else 'Sampling'
        srccomport.QueueDepth = clselem.get('QueueLength', '1')
        srccomport.SourcePartitionID = '0'
        srccomport.SrcComPortID = tx_port_ref.parent().attrib('ID')
        srccomport.SrcTransportID = tx_port_ref.parent().attrib('UdpSrcId')
        srccomport.SubVLID = tx_port_ref.parent().attrib('SubVLID')
        srccomport.TransportProtocol = '1' if -1 != tx_port_ref.attrib('Name').find(
            'ICMP_ECHO_RESPONSE_TX') or -1 != tx_port_ref.attrib('Name').find('ICMP_ECHO_REQUEST_RX') else '17'
        srccomport_elem = etree.Element(SrcComPort.__name__, srccomport.toOrderedDict())
        txvl_elem.append(srccomport_elem)
        _es_handle.select('.//VLs')._elem.append(txvl_elem)
    for _, rx_port_ref in message_info['recvport'].items():
        virtuallink = rx_port_ref.parent().parent()
        clselem = icdreader.getclselem(icdreader.getelem(
            rx_port_ref.attrib('Guid')).attrib['GuidDef'])
        tx = [tx_ref for tx_ref in virtuallink.selectall('.//ComPortTx/Port_Ref') if
              tx_ref.parent().attrib('Guid') == rx_port_ref.parent().select('.//TxPort_Ref').attrib('Guid')][0]
        rxvl = RxVL()
        rxvl.ExtGuid = '123'
        rxvl.Guid = virtuallink.attrib('Guid')
        rxvl.HighIntegrity = 'False'
        rxvl.MaxFrameSize = virtuallink.attrib('MTU')
        rxvl.MinFrameSize = "64"
        rxvl.Name = virtuallink.attrib('Name')
        # rxvl.NetworkInterface = virtuallink.attrib('Networks')
        rxvl.NetworkInterface = rx_port_ref.parent().attrib('Network')
        # TODO ERROR HERE
        IpAddress = icdreader.base_node(x3(icdreader.getelem(tx.attrib("Guid")))).attrib("IpAddress")
        rxvl.SrcMACAddress = (get_macaddress(hardware, IpAddress, rx_port_ref)).upper()
        rxvl.SrcMACValidationEnabled = 'False'
        rxvl.VLID = virtuallink.attrib('ID')
        rxvl_elem = etree.Element(RxVL.__name__, rxvl.toOrderedDict())
        destcomport = DestComPort()
        destcomport.DestComPortID = rx_port_ref.parent().attrib('ID')
        destcomport.DestTransportID = rx_port_ref.parent().attrib('UdpDstId')
        destcomport.ExtGuid = '123'
        destcomport.Guid = rx_port_ref.attrib('Guid')
        destcomport.HighIntegrityMethod = 'None'
        if 'MULTICAST' == tx.parent().attrib('IPDestAddrFormat'):
            destcomport.IpDestAddress = _calculate_multicast_ipaddress(
                int(rxvl.VLID))
        else:
            destcomport.IpDestAddress = _es_handle.getroot().select(
                './/EndSystem').attrib('IpAddress')
        destcomport.MaxMessageSize = clselem.attrib['MessageSize']
        destcomport.MessagePeriod = '6'
        destcomport.NetworkID = clselem.attrib['Networks']
        destcomport.PortType = 'Queuing' if -1 != clselem.tag.find(
            'Queuing') else 'Sampling'
        destcomport.QueueDepth = clselem.get('QueueLength', '1')
        destcomport.TransportProtocol = '1' if -1 != rx_port_ref.attrib('Name').find(
            'ICMP_ECHO_RESPONSE_TX') or -1 != rx_port_ref.attrib('Name').find('ICMP_ECHO_REQUEST_RX') else '17'
        destcomport_elem = etree.Element(DestComPort.__name__, destcomport.toOrderedDict())
        rxvl_elem.append(destcomport_elem)
        _es_handle.select('.//VLs')._elem.append(rxvl_elem)


def _generate_module_schedules(appinfo_root):
    _hardware_schedule_handles: Dict[str, x3] = dict()
    for gpm_handle in appinfo_root.selectall('.//CCR/GPM'):
        _hardware_schedule_handles[gpm_handle.parent().attrib(
            'Name') + '.' + gpm_handle.attrib('Name')] = gpm_handle.selectall('.//GPMSchedule')
    for hardware, _module_handle in _module_handles.items():
        icd_schedule_handles = _hardware_schedule_handles[hardware]
        for icd_schedule_handle in icd_schedule_handles:
            schedule = etree.Element('Schedule')
            schedule.set('Id', icd_schedule_handle.attrib('ScheduleID'))
            for schedulewindow in icd_schedule_handle.selectall('.//ScheduleWindow'):
                partitionwindow = etree.Element('PartitionWindow')
                partitionwindow.set('Duration', str(
                    float(schedulewindow.attrib('WindowDuration'))/1000))
                partitionwindow.set('PartitionNameRef',
                                    schedulewindow.attrib('Name'))
                partitionwindow.set('ReleasePoint', '1')
                schedule.append(partitionwindow)
            # endfor
            _module_handle.select('.//Schedules')._elem.append(schedule)
    # endfor


def generate_pos_P2020careri(hardware_folder):
    # print(os.path.curdir())
    shutil.copyfile('./pos.xml', os.path.join(hardware_folder, 'pos.xml'))
    print("write to file: ", os.path.join(hardware_folder, 'pos.xml'))
    shutil.copyfile('./pos-api.xml',
                    os.path.join(hardware_folder, 'pos-api.xml'))
    print("write to file: ", os.path.join(hardware_folder, 'pos-api.xml'))
    shutil.copyfile('./P2020careri.xml',
                    os.path.join(hardware_folder, 'P2020careri.xml'))
    print("write to file: ", os.path.join(hardware_folder, 'P2020careri.xml'))

def _save_config(outputdir, apphandles):
    for hardware, xml_handle in _module_handles.items():
        if not os.path.isdir(outputdir):
            os.mkdir(outputdir)
        filedir = os.path.join(outputdir, hardware)
        if not os.path.isdir(filedir):
            os.mkdir(filedir)
        filepath = os.path.join(filedir, 'module.xml')
        xml2file(xml_handle._elem, filepath)
    for hardware, xml_handle in _es_handles.items():
        if hardware in _switch_hardware_list:
            swdir = os.path.join(outputdir, 'ACS')
            if not os.path.isdir(swdir):
                os.mkdir(swdir)
            filepath = os.path.join(
                swdir, 'SwitchESConfig_' + hardware + '.xml')
            xml2file(xml_handle._elem, filepath)
        else:
            filedir = os.path.join(outputdir, hardware)
            if not os.path.isdir(filedir):
                os.mkdir(filedir)
            filepath = os.path.join(filedir, 'ES.xml')
            xml2file(xml_handle._elem, filepath)

    for hardware, application_info in _gpmapp_handles.items():
        for (appname, xml_handle) in application_info:
            if True in [bool(re.match(item, appname)) for item in change_list] and 0 != GPM_APPLICATION_NAME_SWITCH:
                filepath = os.path.join(outputdir, hardware, apphandles[appname].attrib('NameDef')+'.xml')
            else:
                filepath = os.path.join(outputdir, hardware, appname + '.xml')
            # !if
            xml2file(xml_handle._elem, filepath)
            # !if
        # !for
    # !for

    for hardware in ['CCR_LEFT.GPM_L1', 'CCR_LEFT.GPM_L2', 'CCR_LEFT.GPM_L3', 'CCR_LEFT.GPM_L4', 'CCR_LEFT.GPM_L5', 'CCR_LEFT.GPM_L6',
                     'CCR_RIGHT.GPM_R1', 'CCR_RIGHT.GPM_R2', 'CCR_RIGHT.GPM_R3', 'CCR_RIGHT.GPM_R4', 'CCR_RIGHT.GPM_R5',
                     'CCR_RIGHT.GPM_R6']:
        hardware_folder = os.path.join(args.OUT_DIR, hardware)
        generate_pos_P2020careri(hardware_folder)


def _write_xiinclude():
    for root, dirs, files in os.walk(args.OUT_DIR):
        for file in files:
            filepath = os.path.join(root, file)
            if -1 != filepath.find('module.xml'):
                with open(filepath, 'r') as readfilehandle:
                    lines = readfilehandle.readlines()
                    for index, line in enumerate(lines):
                        lines[index] = line.replace('xi_include', 'xi:include')
                    # endfor
                with open(filepath, 'w') as writefilehandle:
                    writefilehandle.writelines(lines)


# 增加可选的分区名字转换
def _refactor_partition(appinfo_root):
    icdhandles = [i for i in appinfo_root.selectall('.//A653ApplicationComponent')]
    apphandles = dict()

    for module, handle in _module_handles.items():
        for application in handle.selectall('.//Applications/Application'):
            if True in [bool(re.match(item, application.attrib('Name'))) for item in change_list]:
                x3root = [approot for approot in icdhandles if approot.attrib('Name') == application.attrib('Name')][0]
                apphandles[application.attrib('Name')] = x3root
                application._elem.attrib['Name'] = x3root.attrib('NameDef')
                application.select('.//xi_include')._elem.attrib['href'] = x3root.attrib('NameDef') + '.xml'
            # !if
        # !for
        for Partition in handle.selectall('.//Partition'):
            if True in [bool(re.match(item, Partition.attrib('Name'))) for item in change_list]:
                x3root = apphandles[Partition.attrib('Name')]
                Partition._elem.attrib['Name'] = x3root.attrib('NameDef')
                Partition.select('.//Application')._elem.attrib['NameRef'] = x3root.attrib('NameDef')
            # !if
        # !for
        for ChannelPart in handle.selectall('.//Destination') + handle.selectall('.//Source'):
            if True in [bool(re.match(item, ChannelPart.attrib('PartitionNameRef'))) for item in change_list]:
                x3root = apphandles[ChannelPart.attrib('PartitionNameRef')]
                ChannelPart._elem.attrib['PartitionNameRef'] = x3root.attrib('NameDef')
            # !if
        # !for
        for PartitionPayload in handle.selectall('.//Payloads/PartitionPayload'):
            if True in [bool(re.match(item, PartitionPayload.attrib('NameRef'))) for item in change_list]:
                x3root = apphandles[PartitionPayload.attrib('NameRef')]
                PartitionPayload._elem.attrib['NameRef'] = x3root.attrib('NameDef')
            # !if
        # !for        
    # !for
    for hardware, handle in _es_handles.items():
        if -1 == hardware.find('GPM'):
            continue
        for PartitionItem in handle.selectall('.//PartitionItem'):
            if True in [bool(re.match(item, PartitionItem.attrib('Name'))) for item in change_list]:
                x3root = apphandles[PartitionItem.attrib('Name')]
                PartitionItem._elem.attrib['Name'] = x3root.attrib('NameDef')
            # !if
        # !for
    # !for
    return apphandles


if __name__ == '__main__':

    parser = argparse.ArgumentParser(
        description="ES generate - build on 2019-04-17 10:40 - last version  c1a8a14a8f")
    parser.add_argument("-i", "--APPINFO_PATH", required=True,
                        help="folder location of ICD which contains both ICD and RGW")
    parser.add_argument("-v", "--VL_PATH", required=True,
                        help="file path of VirtualLinks")
    parser.add_argument("-o", "--OUT_DIR", required=True, help="output folder")
    parser.add_argument("-d", "--ICD_DIR", required=True, help="ICD DIR")

    args = parser.parse_args()

    if not os.path.isfile(args.APPINFO_PATH):
        print("ICD folder is not valid! \nuse -h for help")
        exit(-1)

    if not os.path.isdir(os.path.dirname(args.OUT_DIR)):
        print("output file path is not valid! \nuse -h for help")
        exit(-1)

    if not os.path.isfile(args.VL_PATH):
        print("dependency file VirtualLinks is not valid! \nuse -h for help")
        exit(-1)

    if not os.path.isdir(args.ICD_DIR):
        print("icddir is not valid! \nuse -h for help")
        exit(-1)

    # if not os.path.isfile(args.SW_PATH):
    #     print("dependency file SwitchNetConfig is not valid! \nuse -h for help")
    #     exit(-1)

    qlog.info("Program start.")

    icdreader = common.IcdReader(args.APPINFO_PATH)
    qlog.info("Read icd finish.")

    appinfo_root = _build_global_info(args.APPINFO_PATH)

    # GPM ATA 号
    GPM_ATANO = getGpmClassATA(appinfo_root)[0:2]

    # RGW ATA 号
    RGW_ATANO = getRGWATA(appinfo_root)[0:2]

    _generate_partitions()

    _parse_virtuallink(args.VL_PATH)
    _generate_message_port()
    _generate_module_schedules(appinfo_root)

    if 0 == GPM_APPLICATION_NAME_SWITCH:
        apphandles = None
    else:
        apphandles = _refactor_partition(appinfo_root)
    # !if
    _save_config(args.OUT_DIR, apphandles)
    _write_xiinclude()
    write_back_ipaddress(appinfo_root)