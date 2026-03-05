import argparse
import os
from typing import Dict
from uuid import uuid4

from lxml import etree
from quixote.core import qlog
from x3 import x3, xml2file, xml2tree

import common
from ES_.eselemdefs import *

SWITCH_HARDWARE_LIST = ['ARS_1A', 'ARS_1B', 'ARS_2A', 'ARS_2B',
                        'CCR_LEFT.ACS_LA', 'CCR_LEFT.ACS_LB', 'CCR_RIGHT.ACS_RA', 'CCR_RIGHT.ACS_RB']
hardware_instance_handels: Dict[str, x3] = dict()
es_handels: Dict[str, x3] = dict()
switch_ip_dict: Dict[str, str] = dict()


def init_global(outputdir):
    if not os.path.isdir(outputdir):
        qlog.info('{} is not exists'.format(outputdir))
    CUR_DIR = os.path.join(outputdir, 'ACS')
    if not os.path.isdir(CUR_DIR):
        os.makedirs(CUR_DIR)
    else:
        for root, dirs, files in os.walk(CUR_DIR):
            for file in files:
                os.remove(os.path.join(root, file))
    return CUR_DIR


def init_hardware_instance(icddir, outputdir):
    for root, dirs, files in os.walk(icddir):
        for file in files:
            filepath = os.path.join(root, file)
            if -1 != filepath.find('Hardware') and -1 != filepath.find('Instances') and -1 != filepath.find('.xml'):
                hardware_instance_handel = x3(xml2tree(filepath).getroot())
                hardware_instance_handels[hardware_instance_handel.attrib(
                    'Name')] = hardware_instance_handel
            # endif
        # endfor
    # endfor
    for root, dirs, files in os.walk(outputdir):
        for file in files:
            filepath = os.path.join(root, file)
            if -1 != filepath.find('ES.xml'):
                es_handel = x3(xml2tree(filepath).getroot())
                es_handels[es_handel.select(
                    './/EndSystemTable').attrib('Name')] = es_handel
    for root, dirs, files in os.walk(icddir):
        for file in files:
            filepath = os.path.join(root, file)
            switch_handle = x3(xml2tree(filepath).getroot())
            if switch_handle.tag != 'SwitchApplication':
                continue
            switch_ip_dict[switch_handle.attrib(
                'Hardware')] = switch_handle.attrib('IpAddress')


def get_sourcepartitionid(port_ref):
    tx_guid = port_ref.attrib('Guid')
    hardware = icdreader.getelem(
        tx_guid).getroottree().getroot().attrib['Hardware']
    app = port_ref.attrib('Name').split('.')[0]
    if hardware in SWITCH_HARDWARE_LIST:
        # TODO Critical: switch loopback
        return '0'
    return [PartitionItem.attrib('PartitionID') for PartitionItem in es_handels[hardware].selectall('.//PartitionItem') if PartitionItem.attrib('Name') == app][0]


def get_macaddress(port_ref):
    tx_guid = port_ref.parent().select('TxPort_Ref').attrib('Guid')
    clselem = icdreader.getclselem(
        icdreader.getelem(tx_guid).attrib['GuidDef'])
    try:
        atano = clselem.getroottree().getroot().attrib['ATA'][0:2]
    except:
        # TODO Critical: switch loopback defined 0
        atano = '00'
        EquipmentPosition = '0'
    hardware = icdreader.getelem(
        tx_guid).getroottree().getroot().attrib['Hardware']
    for hardwarename, hardware_instance_handel in hardware_instance_handels.items():
        if hardwarename == hardware:
            EquipmentPosition = hardware_instance_handel.attrib(
                'EquipmentPosition')
            break
        # endif
    # endfor
    if -1 != hardware.find('CCR_LEFT.GPM'):
        gpm_device = hardware.split('.')[1]
        EquipmentPosition = [gpm.attrib('EquipmentPosition') for gpm in hardware_instance_handels['CCR_LEFT'].selectall(
            './/GPM') if gpm.attrib('Name') == gpm_device][0]
    if -1 != hardware.find('CCR_RIGHT.GPM'):
        gpm_device = hardware.split('.')[1]
        EquipmentPosition = [gpm.attrib('EquipmentPosition') for gpm in hardware_instance_handels['CCR_RIGHT'].selectall(
            './/GPM') if gpm.attrib('Name') == gpm_device][0]
    try:
        macaddress = '2.0.0.' + atano + '.' + EquipmentPosition + '.' + \
            '20' if 'A' == port_ref.parent().attrib('Network') else '2.0.0.' + \
            atano + '.' + EquipmentPosition + '.' + '40'
    except:
        print('sss')
    return macaddress


def generate_endsystem(sw_cfg):
    # TODO 把 Name 替换成 Guid
    # es_cfg = [es.select('.//AesPhysPorts/AesPhysPort') for es in sw_cfg.getroot().selectall('.//EndSystems/EndSystem') if es.attrib('Guid') == sw_cfg.attrib('Guid')][0]
    # TODO 由于SwitchNetConfig.xml暂时不完整，暂用以下代码 ---
    es_cfg = [aswphysport for aswphysport in sw_cfg.selectall(
        './/AswPhysPort') if '0' == aswphysport.attrib('Name')][0]
    # ------------------------------------------------------
    endsystem = EndSystem()
    endsystem.ExtGuid = '123'
    endsystem.Guid = sw_cfg.attrib('Guid')
    # endsystem.IpAddress = sw_cfg.attrib('IpAddress')
    endsystem.IpAddress = switch_ip_dict[sw_cfg.attrib('Name')]
    endsystem.Name = sw_cfg.attrib('Name')
    endsystem.SchedulingModel = 'No Contention'
    endsystem_elem = etree.Element(
        EndSystem.__name__, endsystem.toOrderedDict())
    aespyhsport = AesPhysPort()
    aespyhsport.ExtGuid = es_cfg.attrib('ExtGuid')
    aespyhsport.Guid = str(uuid4())
    aespyhsport.Medium = es_cfg.attrib('Medium')
    aespyhsport.Name = sw_cfg.attrib('Name')
    aespyhsport.Speed = es_cfg.attrib('Speed')
    aespyhsport_elem = etree.Element(
        AesPhysPort.__name__, aespyhsport.toOrderedDict())
    endsystem_elem.append(aespyhsport_elem)
    return endsystem_elem


def generate_vls(sw_cfg, VL_PATH, icdreader):
    vls = etree.Element('VLs')
    tx_port_refs = x3(xml2tree(VL_PATH).getroot()
                      ).selectall('.//ComPortTx/Port_Ref')
    rx_port_refs = x3(xml2tree(VL_PATH).getroot()
                      ).selectall('.//ComPortRx/Port_Ref')
    for port_ref in tx_port_refs:
        hardware = icdreader.getelem(port_ref.attrib(
            'Guid')).getroottree().getroot().attrib['Hardware']
        virtuallink = port_ref.parent().parent()
        # TODO 修改判定条件，使用GUID索引
        if sw_cfg.attrib('Name') != hardware:
            continue
        if hardware not in SWITCH_HARDWARE_LIST:
            continue
        clselem = icdreader.getclselem(icdreader.getelem(
            port_ref.attrib('Guid')).attrib['GuidDef'])
        txvl = TxVL()
        txvl.BAG = str(int(float(virtuallink.attrib('BAG'))))
        txvl.ExtGuid = '123'
        txvl.Guid = virtuallink.attrib('Guid')
        txvl.HighIntegrity = 'False'
        txvl.MaxFrameSize = virtuallink.attrib('MaxFrameSize')
        txvl.MinFrameSize = virtuallink.attrib('MinFrameSize')
        txvl.Name = virtuallink.attrib('Name')
        txvl.NetworkInterface = virtuallink.attrib('Networks')
        txvl.VLID = virtuallink.attrib('ID')
        txvl_elem = etree.Element(TxVL.__name__, txvl.toOrderedDict())
        srccomport = SrcComPort()
        srccomport.DestTransportID = port_ref.parent().attrib('UdpSrcId')
        srccomport.Guid = port_ref.attrib('Guid')
        srccomport.HighIntegrityMethod = 'None'
        srccomport.IpDestAddress = icdreader.getelem(port_ref.attrib(
            'Guid')).getroottree().getroot().attrib['IpAddress']
        srccomport.IpDestAddressMethod = 'SAP' if -1 != port_ref.attrib('Name').find(
            'ICMP_ECHO_RESPONSE_TX') or -1 != port_ref.attrib('Name').find('ATE_MIB_RESPONSE_TX') else 'Static'
        srccomport.MaxMessageSize = clselem.attrib['MessageSize']
        srccomport.MessagePeriod = '9'
        srccomport.PortType = 'Queuing' if clselem.tag.find(
            'Queuing') else 'Sampling'
        srccomport.QueueDepth = clselem.get('QueueLength', '1')
        srccomport.SourcePartitionID = get_sourcepartitionid(port_ref)
        srccomport.SrcComPortID = port_ref.parent().attrib('UdpSrcId')
        srccomport.SrcTransportID = port_ref.parent().attrib('UdpSrcId')
        srccomport.SubVLID = port_ref.parent().attrib('SubVLID')
        srccomport.TransportProtocol = '17'
        srccomport_elem = etree.Element(
            SrcComPort.__name__, srccomport.toOrderedDict())
        txvl_elem.append(srccomport_elem)
        vls.append(txvl_elem)
    for port_ref in rx_port_refs:
        hardware = icdreader.getelem(port_ref.attrib(
            'Guid')).getroottree().getroot().attrib['Hardware']
        virtuallink = port_ref.parent().parent()

        # TODO 修改判定条件，使用GUID索引
        if sw_cfg.attrib('Name') != hardware:
            continue
        if hardware not in SWITCH_HARDWARE_LIST:
            continue
        clselem = icdreader.getclselem(icdreader.getelem(
            port_ref.attrib('Guid')).attrib['GuidDef'])
        rxvl = RxVL()
        rxvl.ExtGuid = '123'
        rxvl.Guid = virtuallink.attrib('Guid')
        rxvl.HighIntegrity = 'False'
        rxvl.MaxFrameSize = virtuallink.attrib('MaxFrameSize')
        rxvl.MinFrameSize = virtuallink.attrib('MinFrameSize')
        rxvl.Name = virtuallink.attrib('Name')
        rxvl.NetworkInterface = virtuallink.attrib('Networks')
        rxvl.SrcMACAddress = get_macaddress(port_ref)
        rxvl.SrcMACValidationEnabled = 'False'
        rxvl.VLID = virtuallink.attrib('ID')
        rxvl_elem = etree.Element(RxVL.__name__, rxvl.toOrderedDict())
        destcomport = DestComPort()
        destcomport.DestComPortID = port_ref.parent().attrib('UdpDstId')
        destcomport.DestTransportID = port_ref.parent().attrib('UdpDstId')
        destcomport.ExtGuid = '123'
        destcomport.Guid = port_ref.attrib('Guid')
        destcomport.HighIntegrityMethod = 'None'
        destcomport.IpDestAddress = icdreader.getelem(port_ref.parent().select(
            './/TxPort_Ref').attrib('Guid')).getroottree().getroot().attrib['IpAddress']
        destcomport.MaxMessageSize = clselem.attrib['MessageSize']
        destcomport.MessagePeriod = '6'
        destcomport.NetworkID = clselem.attrib['Networks']
        destcomport.PortType = 'Queuing' if clselem.tag.find(
            'Queuing') else 'Sampling'
        destcomport.QueueDepth = clselem.get('QueueLength', '1')
        destcomport.TransportProtocol = '17'
        destcomport_elem = etree.Element(
            DestComPort.__name__, destcomport.toOrderedDict())
        rxvl_elem.append(destcomport_elem)
        vls.append(rxvl_elem)
    return vls


def generate_applicationports(sw_cfg, VL_PATH, icdreader):
    applicationport_elems = etree.Element('ApplicationPorts')
    Port_Refs = x3(xml2tree(VL_PATH).getroot()).selectall('.//Port_Ref')
    applicationport_guids = set()
    for Port_Ref in Port_Refs:
        hardware = icdreader.getelem(Port_Ref.attrib(
            'Guid')).getroottree().getroot().attrib['Hardware']
        if hardware not in SWITCH_HARDWARE_LIST:
            continue
        clselem = icdreader.getclselem(icdreader.getelem(
            Port_Ref.attrib('Guid')).attrib['GuidDef'])
        if clselem.attrib['Guid'] in applicationport_guids:
            continue
        # TODO 修改判定条件，使用GUID索引
        if sw_cfg.attrib('Name') != icdreader.getelem(Port_Ref.attrib('Guid')).getroottree().getroot().attrib['Hardware']:
            continue
        applicationport_guids.add(clselem.attrib['Guid'])
        applicationport = ApplicationPort()
        applicationport.ApplicationPortDirection = 'Transmit' if clselem.attrib[
            'Direction'] == 'Source' else 'Receive'
        applicationport.ApplicationPortMessageSize = clselem.attrib['MessageSize']
        applicationport.ApplicationPortName = clselem.attrib['Name']
        applicationport.ApplicationPortQueueDepth = clselem.get(
            'QueueLength', '1')
        applicationport.ApplicationPortType = 'Sampling' if - \
            1 != clselem.tag.find('Sampling') else 'Queuing'
        applicationport.COMPortID = Port_Ref.parent().attrib('ID')
        applicationport.ExtGuid = '123'
        applicationport.Guid = Port_Ref.attrib('Guid')
        applicationport_elem = etree.Element(
            ApplicationPort.__name__, applicationport.toOrderedDict())
        applicationport_elems.append(applicationport_elem)
    return applicationport_elems


def generate_bindings(sw_cfg, VL_PATH):
    icmpbindings = etree.Element('ICMPBindings')
    snmpbindings = etree.Element('SNMPBindings')
    icmp_portpair = etree.Element('PortPair')
    snmp_portpair = etree.Element('PortPair')
    Port_Refs = x3(xml2tree(VL_PATH).getroot()).selectall('.//Port_Ref')
    for Port_Ref in Port_Refs:
        hardware = icdreader.getelem(Port_Ref.attrib(
            'Guid')).getroottree().getroot().attrib['Hardware']
        # TODO 修改判定条件，使用GUID索引
        if sw_cfg.attrib('Name') != hardware:
            continue
        # TODO 这里条件是否可以如此判定呢, 顺序如何，是否写反了
        if -1 != Port_Ref.attrib('Name').find('ICMP_ECHO_REQUEST_RX'):
            icmp_portpair.set('DestComPortID', Port_Ref.parent().attrib('ID'))
        # endif
        if -1 != Port_Ref.attrib('Name').find('ICMP_ECHO_RESPONSE_TX'):
            icmp_portpair.set('SrcComPortID', Port_Ref.parent().attrib('ID'))
        # endif
        if -1 != Port_Ref.attrib('Name').find('ATE_MIB_REQUEST_RX'):
            snmp_portpair.set('DestComPortID', Port_Ref.parent().attrib('ID'))
        # endif
        if -1 != Port_Ref.attrib('Name').find('ATE_MIB_RESPONSE_TX'):
            snmp_portpair.set('SrcComPortID', Port_Ref.parent().attrib('ID'))
        # endif
    icmpbindings.append(icmp_portpair)
    snmpbindings.append(snmp_portpair)
    return (icmpbindings, snmpbindings)


def generate_sw_cfg(VL_PATH, SW_PATH, icdreader, CUR_DIR):
    for switch in x3(xml2tree(SW_PATH).getroot()).selectall('.//Switches/Switch'):
        switch_endsystem_configuration = etree.Element(
            'SwitchEndSystemConfiguration')
        switch_endsystem_configuration.set('XsdVersion', '1002545-002')
        switch_endsystem_configuration.set('InputCRC32', '244D14E3')
        switch_endsystem_configuration.set('ESLoadPN', 'ABC')
        switch_endsystem_configuration.append(generate_endsystem(switch))
        switch_endsystem_configuration.append(
            generate_vls(switch, VL_PATH, icdreader))
        [switch_endsystem_configuration.append(
            binding) for binding in generate_bindings(switch, VL_PATH)]
        switch_endsystem_configuration.append(
            generate_applicationports(switch, VL_PATH, icdreader))
        filename = os.path.join(
            CUR_DIR, 'SwitchESConfig_' + switch.attrib('Name') + '.xml')
        xml2file(switch_endsystem_configuration, filename)


if __name__ == '__main__':

    parser = argparse.ArgumentParser(
        description="ES generate - build on 2019-02-26 10:49:31 - last version 93184a6d62")

    parser.add_argument("-i", "--ICD_DIR", required=True,
                        help="folder location of ICD which contains both ICD and RGW")
    parser.add_argument("-v", "--VL_PATH", required=True,
                        help="file path of VirtualLinks")
    parser.add_argument("-s", "--SW_PATH", required=True,
                        help="file path of SwitchNetConfig")
    parser.add_argument("-o", "--OUT_DIR", required=True, help="output folder")
    args = parser.parse_args()

    if not os.path.isdir(args.ICD_DIR):
        print("ICD folder is not valid! \nuse -h for help")
        exit(-1)

    if not os.path.isdir(os.path.dirname(args.OUT_DIR)):
        print("output file path is not valid! \nuse -h for help")
        exit(-1)

    if not os.path.isfile(args.VL_PATH):
        print("dependency file VirtualLinks is not valid! \nuse -h for help")
        exit(-1)

    if not os.path.isfile(args.SW_PATH):
        print("dependency file SwitchNetConfig is not valid! \nuse -h for help")
        exit(-1)

    qlog.info("Program start.")

    icdreader = common.IcdReader(args.ICD_DIR)
    qlog.info("Read icd finish.")

    CUR_DIR = init_global(args.OUT_DIR)
    init_hardware_instance(args.ICD_DIR, args.OUT_DIR)
    generate_sw_cfg(args.VL_PATH, args.SW_PATH, icdreader, CUR_DIR)
