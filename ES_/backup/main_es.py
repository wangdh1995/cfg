import argparse
import os
import re
import shutil
from typing import Dict, List, Set
from urllib.parse import urlparse
from urllib.request import url2pathname

from lxml import etree
from quixote.core import qlog
from x3 import x3, xml2file, xml2tree

import common
from ES_.eselemdefs import *

qlog = common.utility.NonVervoseLogger(qlog)

es_handels: Dict[str, x3] = dict()
hardware_instance_handels: Dict[str, x3] = dict()
rgw_hardware_ip_dict: Dict[str, List[x3]] = dict()
partition_hw_partition_dict: Dict[str, Set[x3]] = dict()
# 用于查看是否ip地址已经生成
appnameelems = set()
GPM_LOCATION_ID = 0
SWITCH_HARDWARE_LIST = ['ARS_1A', 'ARS_1B', 'ARS_2A', 'ARS_2B',
                        'CCR_LEFT.ACS_LA', 'CCR_LEFT.ACS_LB', 'CCR_RIGHT.ACS_RA', 'CCR_RIGHT.ACS_RB']


def init_global(outputdir, icddir):
    if not os.path.isdir(outputdir):
        qlog.info('{} is not exist!'.format(outputdir))
    for root, dirs, files in os.walk(outputdir):
        for file in files:
            if -1 != os.path.join(root, file).find('module.xml'):
                continue
            if os.path.basename(os.path.dirname(os.path.join(root, file))) == os.path.basename(os.path.dirname(outputdir)):
                continue
            if -1 != os.path.join(root, file).find('VirtualLinks.xml') or -1 != os.path.join(root, file).find('SwitchNetConfig.xml'):
                continue
            os.remove(os.path.join(root, file))
        # endfor
    # endfor
    for root, dirs, files in os.walk(icddir):
        for file in files:
            filepath = os.path.join(root, file)
            if -1 != filepath.find('Hardware') and -1 != filepath.find('Instances') and -1 != filepath.find('.xml'):
                hardware_instance_handel = x3(xml2tree(filepath).getroot())
                hardware_instance_handels[hardware_instance_handel.attrib(
                    'Name')] = hardware_instance_handel
            # endif
            if file == 'CCR_LEFT.xml' or file == 'CCR_RIGHT.xml':
                for gpmdevice in x3(xml2tree(filepath).getroot()).selectall('.//GPM'):
                    hardware_instance_handels[file.split(
                        '.')[0] + '.' + gpmdevice.attrib('Name')] = gpmdevice
                # endfor
            # endif
        # endfor
    # endfor
    for fpath in icdreader.xmltype_fpathlist_dict["RemoteGateway"]:
        rgw_root = x3(xml2tree(fpath).getroot())
        if not rgw_hardware_ip_dict.get(rgw_root.attrib('Hardware')):
            rgw_hardware_ip_dict[rgw_root.attrib('Hardware')] = list()
            rgw_hardware_ip_dict[rgw_root.attrib('Hardware')].append(rgw_root)
        else:
            rgw_hardware_ip_dict[rgw_root.attrib('Hardware')].append(rgw_root)
    for root, dirs, files in os.walk(icddir):
        for file in files:
            handle = x3(xml2tree(os.path.join(root, file)).getroot())
            if not handle.attrib('Hardware'):
                continue
            if handle.tag == 'A653ApplicationComponent' or handle.tag == 'HostedFunction' or handle.tag == 'RIUApplication':
                if not partition_hw_partition_dict.get(handle.attrib('Hardware')):
                    partition_hw_partition_dict[handle.attrib(
                        'Hardware')] = set()
                partition_hw_partition_dict[handle.attrib(
                    'Hardware')].add(handle)
            # endif
        # endfor
    # endfor


def get_hw_name(guid, icdreader):
    if not guid or not icdreader:
        qlog.warn('param error in get_hw_name')
    try:
        return icdreader.getelem(guid).getroottree().getroot().attrib['Hardware']
    except:
        qlog.warn('ss')


def is_switch(hardware):
    if hardware in ['ARS_1A', 'ARS_1B', 'ARS_2A', 'ARS_2B', 'CCR_LEFT.ACS_LA', 'CCR_LEFT.ACS_LB', 'CCR_RIGHT.ACS_RA', 'CCR_RIGHT.ACS_RB']:
        return True
    return False


def generate_partition_cfg(hardware, icdreader, hardware_folder, vl_portref_name_set):
    if -1 == hardware.find('GPM_'):
        return
    if not partition_hw_partition_dict.get(hardware):
        qlog.warn("error in generate_partition_cfg")
        return
    partitions = partition_hw_partition_dict[hardware]
    for partition in partitions:
        appfile = os.path.join(
            hardware_folder, partition.attrib('Name') + '.xml')
        if os.path.isfile(appfile):
            return
        clselemroot = icdreader.getclselem(partition.attrib('GuidDef'))
        xmlns = 'http://www.windriver.com/vxWorks653/ConfigRecord'
        xsi = 'http://www.w3.org/2001/XMLSchema-instance'
        schemaLocation = 'http://www.windriver.com/vxWorks653/ConfigRecord target/config/xml/cleanschema/Application.xsd'
        applicationdescription = etree.Element('ApplicationDescription')
        applicationdescription.set('xmlns', xmlns)
        applicationdescription.set(
            '{' + xsi + '}schemaLocation', schemaLocation)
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
        applicationdescription.append(memorysize_elem)
        ports_elem = etree.Element('Ports')
        for a653queuingport in x3(clselemroot).selectall('.//A653QueuingPort'):
            if partition.attrib('Name') + '.' + a653queuingport.attrib('Name') not in vl_portref_name_set:
                continue
            queuingport = AppQueuingPort()
            queuingport.Direction = a653queuingport.attrib('Direction').upper()
            queuingport.MessageSize = a653queuingport.attrib('MessageSize')
            queuingport.Name = a653queuingport.attrib('Name')
            queuingport.Protocol = 'NOT_APPLICABLE' if 'DESTINATION' == queuingport.Direction else 'RECEIVER_DISCARD'
            queuingport.QueueLength = a653queuingport.attrib('QueueLength')
            queuingport_elem = etree.Element(
                'QueuingPort', queuingport.toOrderedDict())
            ports_elem.append(queuingport_elem)
        # endfor
        for a653samplingport in x3(clselemroot).selectall('.//A653SamplingPort'):
            # if not a653samplingport.select('Dataflow_Ref'):
            #     continue
            if partition.attrib('Name') + '.' + a653samplingport.attrib('Name') not in vl_portref_name_set:
                continue
            samplingport = AppSampingPort()
            samplingport.Direction = a653samplingport.attrib(
                'Direction').upper()
            # TODO
            samplingport.MessageSize = a653samplingport.attrib(
                'MessageSize') if a653samplingport.attrib('MessageSize') is not None else 'Undefined'
            samplingport.Name = a653samplingport.attrib('Name')
            samplingport.RefreshRate = str(
                int(a653samplingport.attrib('RefreshPeriod'))/1000)
            samplingport_elem = etree.Element(
                'SamplingPort', samplingport.toOrderedDict())
            ports_elem.append(samplingport_elem)
        # endfor
        applicationdescription.append(ports_elem)
        xml2file(applicationdescription, appfile)
    # endfor


def generate_es_cfgFileGlobal():
    cfgFileGlobal = CfgFileGlobal()
    cfgFileGlobal.CfgFileNo = '1'
    cfgFileGlobal.CfgTableCount = '4'
    cfgFileGlobal.SWPartNum = 'ACT4A-DY20-0003'
    cfgFileGlobal.Date = '20190212'
    cfgFileGlobal.Version = 'v1.2'
    CfgFileGlobal_elem = etree.Element(
        'CfgFileGlobal', cfgFileGlobal.toOrderedDict())
    return CfgFileGlobal_elem


def generate_es_endSystemTable(hardware):
    global GPM_LOCATION_ID
    endSystemTable = EndSystemTable()
    endSystemTable.Arinc615A = '1'
    endSystemTable.DomainID = '1'
    endSystemTable.IcmpMode = '0'
    endSystemTable.LocationID = str(
        GPM_LOCATION_ID + 1) if -1 != hardware.find('GPM') else ''
    if -1 != hardware.find('GPM'):
        GPM_LOCATION_ID = GPM_LOCATION_ID + 1
    endSystemTable.PortSpeed = '100'
    endSystemTable.SideID = '2'
    endSystemTable.SnmpMode = '1'
    endSystemTable.Name = hardware
    EndSystemTable_elem = etree.Element(
        'EndSystemTable', endSystemTable.toOrderedDict())
    return EndSystemTable_elem


def getGpmClassATA(icddir):
    for root, dirs, files in os.walk(icddir):
        for file in files:
            fpath = os.path.join(root, file)
            if -1 != fpath.find('GPMClass.xml'):
                ata = xml2tree(fpath).getroot().attrib['ATA']
                return ata


def refactor_ipaddress(partition, icdreader, partitionid, swnetcfgpath, icddir):
    appelem = partition._elem
    hardware = appelem.attrib['Hardware']
    if hardware.find('GPM'):
        atano = getGpmClassATA(icddir)[0:2]
    else:
        atano = icdreader.getclselem(
            partition.attrib('GuidDef')).attrib['ATA'][0:2]
    pos = hardware_instance_handels[hardware].attrib('EquipmentPosition')
    ipaddress = '10.{}.{}.{}'.format(atano, pos, partitionid)
    if appelem.attrib['Name'] not in appnameelems:
        appelem.attrib['IpAddress'] = ipaddress
        path = url2pathname(urlparse(appelem.base).path)
        xml2file(appelem, path)
        print("write to file: %s" % path)
    if rgw_hardware_ip_dict.get(hardware) and appelem.attrib['Name'] not in appnameelems:
        for rgw in rgw_hardware_ip_dict.get(hardware):
            rgw._elem.attrib['IpAddress'] = ipaddress
            path = url2pathname(urlparse(rgw._elem.base).path)
            xml2file(rgw.getroot()._elem, path)
            print("write to file: %s" % path)
    if hardware in SWITCH_HARDWARE_LIST and appelem.attrib['Name'] not in appnameelems:
        switch_handle = x3(xml2tree(swnetcfgpath).getroot())
        [switch._elem.set('IpAddress', ipaddress) for switch in switch_handle.selectall(
            './Switch') if switch.attrib('Name') == hardware]
        xml2file(switch_handle._elem, swnetcfgpath)
        print("write to file: %s" % swnetcfgpath)

    appnameelems.add(appelem.attrib['Name'])
    return ipaddress


# def generate_es_partitionItem(Port_Ref, length, icdreader, hardware, swnetcfgpath):
#     partitionItem = PartitionItem()
#     partitionItem.Name = Port_Ref.attrib('Name').split('.')[0]
#     partitionItem.PartitionID = str(length + 1) if -1 != hardware.find('GPM') else '0'
#     # partitionItem.IpAddress = icdreader.getelem(Port_Ref.attrib('Guid')).getroottree().getroot().attrib['IpAddress']
#     partitionItem.IpAddress = refactor_ipaddress(Port_Ref, icdreader, partitionItem.PartitionID, swnetcfgpath)
#     partitionItem_elem = etree.Element(PartitionItem.__name__, partitionItem.toOrderedDict())
#     return partitionItem_elem
def generate_es_partitionItem_wrap(hardware, swnetcfgpath, PartitionItem_elems, icddir):
    if hardware == 'CCR_LEFT.GPM_L1':
        qlog.warn('ss')
    partition_sets = partition_hw_partition_dict[hardware]
    PartitionID_startvalue = 0
    for partition in partition_sets:
        partitionItem = PartitionItem()
        partitionItem.Name = partition.attrib('Name')
        partitionItem.PartitionID = str(
            PartitionID_startvalue + 1) if -1 != hardware.find('GPM') else str(PartitionID_startvalue)
        PartitionID_startvalue = PartitionID_startvalue + 1
        partitionItem.IPAddress = refactor_ipaddress(
            partition, icdreader, partitionItem.PartitionID, swnetcfgpath, icddir)
        partitionItem_elem = etree.Element(
            PartitionItem.__name__, partitionItem.toOrderedDict())
        if not PartitionItem_elems.get(hardware):
            PartitionItem_elems[hardware] = list()
        PartitionItem_elems[hardware].append(partitionItem_elem)
    # endfor


def vlid_to_ip(vlid):
    third_pos = str((vlid >> 8) & 0xff)
    fourth_pos = str(vlid & 0xff)
    return '224.224.{}.{}'.format(third_pos, fourth_pos)


def generate_es_sendport(Port_Ref, icdreader, PartitionItem_elems):
    virtuallink = Port_Ref.parent().parent()
    matchresult = re.match('RGW\d\d_.*_.*', Port_Ref.attrib('Name'))
    if matchresult is None:
        clselem = icdreader.getclselem(icdreader.getelem(
            Port_Ref.attrib('Guid')).attrib['GuidDef'])
    else:
        clselem = icdreader.getelem(Port_Ref.attrib('Guid'))
    sendport = SendPort()
    sendport.BufferNum = '1' if - \
        1 != clselem.tag.find('Sampling') else clselem.attrib['QueueLength']
    sendport.DstIP = icdreader.getelem(Port_Ref.attrib('Guid')).getroottree().getroot().attrib['IpAddress'] if Port_Ref.parent(
    ).attrib('IPDestAddrFormat') != 'MULTICAST' else vlid_to_ip(int(virtuallink.attrib('ID')))
    # sendport.DstIP = icdreader.getelem(Port_Ref.attrib('Guid')).getroottree().getroot().attrib['IpAddress']
    sendport.FragmentationAllowed = '1' if int(
        clselem.attrib['MessageSize']) > int(virtuallink.attrib('MTU')) else '0'
    sendport.MessageLength = clselem.attrib['MessageSize']
    sendport.SamplingFrequency = '1' if - \
        1 != clselem.tag.find('Sampling') else clselem.attrib['QueueLength']
    sendport.DstUDP = Port_Ref.parent().attrib('UdpSrcId')
    sendport.LoaderID = '0'
    # sendport.PartitionId = [PartitionItem_elem.attrib['PartitionID'] for PartitionItem_elem in PartitionItem_elems[icdreader.getelem(Port_Ref.attrib('Guid')).getroottree().getroot().attrib['Hardware']] if -1 != Port_Ref.attrib('Name').find(PartitionItem_elem.attrib['Name'])][0]
    for PartitionItem_elem in PartitionItem_elems[icdreader.getelem(Port_Ref.attrib('Guid')).getroottree().getroot().attrib['Hardware']]:
        if -1 != Port_Ref.attrib('Name').find(PartitionItem_elem.attrib['Name']):
            sendport.PartitionId = PartitionItem_elem.attrib['PartitionID']
            break
        # TODO QUICK FIX
        elif -1 != PartitionItem_elem.attrib['Name'].find('RGW_'):
            sendport.PartitionId = '0'
            break
        # endif
    # endfor
    sendport.PortId = Port_Ref.parent().attrib('ID')
    sendport.PortType = '0'
    sendport.ServiceType = '0' if -1 != clselem.tag.find('Sampling') else '1'
    sendport.SnmpID = '0'
    sendport.SrcUDP = Port_Ref.parent().attrib('UdpSrcId')
    sendport.TxSubvlId = Port_Ref.parent().attrib('SubVLID')
    sendport.TxVlId = virtuallink.attrib('ID')
    sendport_elem = etree.Element('SendPort', sendport.toOrderedDict())
    return sendport_elem


def generate_es_receivePort(Port_Ref, icdreader):
    virtuallink = Port_Ref.parent().parent()
    matchresult = re.match('RGW\d\d_.*_.*', Port_Ref.attrib('Name'))
    if matchresult is None:
        clselem = icdreader.getclselem(icdreader.getelem(
            Port_Ref.attrib('Guid')).attrib['GuidDef'])
    else:
        clselem = icdreader.getelem(Port_Ref.attrib('Guid'))
    receivePort = ReceivePort()
    receivePort.BufferNum = '1' if - \
        1 != clselem.tag.find('Sampling') else clselem.attrib['QueueLength']
    receivePort.DstIP = icdreader.getelem(Port_Ref.attrib(
        'Guid')).getroottree().getroot().attrib['IpAddress']
    receivePort.DstUDP = Port_Ref.parent().attrib('UdpDstId')
    receivePort.FragmentationAllowed = '1' if int(
        clselem.attrib['MessageSize']) > int(virtuallink.attrib('MTU')) else '0'
    receivePort.LoaderID = '0'
    receivePort.MessageLength = clselem.attrib['MessageSize']
    comport_tx = [comport_tx for comport_tx in virtuallink.selectall('.//ComPortTx') if comport_tx.select(
        './/Port_Ref').attrib('Guid') == Port_Ref.parent().select('.//TxPort_Ref').attrib('Guid')][0]
    tx_port_ref = comport_tx.select('.//Port_Ref')
    receivePort.SrcIP = icdreader.getelem(tx_port_ref.attrib(
        'Guid')).getroottree().getroot().attrib['IpAddress']
    #receivePort.SrcIP = [icdreader.getelem(comport_tx.select('.//Port_Ref').attrib('Guid')).getroottree().getroot().attrib['IpAddress'] if matchresult is None else 'Undefined' for comport_tx in virtuallink.selectall('.//ComPortTx') if comport_tx.select('.//Port_Ref').attrib('Guid') == Port_Ref.parent().select('.//TxPort_Ref').attrib('Guid')][0]
    receivePort.PortId = Port_Ref.parent().attrib('ID')
    receivePort.PortType = '0'
    receivePort.RxVlId = virtuallink.attrib('ID')
    receivePort.SamplingFrequency = '1' if - \
        1 != clselem.tag.find('Sampling') else clselem.attrib['QueueLength']
    receivePort.ServiceType = '0' if - \
        1 != clselem.tag.find('Sampling') else '1'
    receivePort.SnmpID = '0'
    receivePort.SrcUDP = Port_Ref.parent().attrib('UdpDstId')
    receivePort_elem = etree.Element(
        'ReceivePort', receivePort.toOrderedDict())
    return receivePort_elem


def generate_es_sendvl(Port_Ref):
    virtuallink = Port_Ref.parent().parent()
    matchresult = re.match('RGW\d\d_.*_.*', Port_Ref.attrib('Name'))
    if matchresult is None:
        clselem = icdreader.getclselem(icdreader.getelem(
            Port_Ref.attrib('Guid')).attrib['GuidDef'])
    else:
        clselem = icdreader.getelem(Port_Ref.attrib('Guid'))
    sendvl = ES_SndVL()
    sendvl.BAG = str(int(float(virtuallink.attrib('BAG'))))
    sendvl.Jitter = virtuallink.attrib('AesJitter')
    sendvl.Lmax = virtuallink.attrib('MaxFrameSize')
    sendvl.Lmin = virtuallink.attrib('MinFrameSize')
    sendvl.SamplingFrequency = '1' if - \
        1 != clselem.tag.find('Sampling') else clselem.attrib['QueueLength']
    sendvl.ServiceType = '0' if -1 != clselem.tag.find('Sampling') else '1'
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
    for rxPort_Ref in virtuallink.selectall('.//ComPortRx/Port_Ref'):
        if rxPort_Ref.parent().select('.//TxPort_Ref').attrib('Guid') == Port_Ref.attrib('Guid'):
            try:
                hardware_set.add(icdreader.getelem(rxPort_Ref.attrib(
                    'Guid')).getroottree().getroot().attrib['Hardware'])
            except:
                qlog.warn('{} is not exists!'.format(
                    rxPort_Ref.attrib('Name')))
    for hardware in hardware_set:
        dstESNameList = DstESNameList()
        dstESNameList.DstESName = hardware
        dstESNameList_elem = etree.Element(
            'DstESNameList', dstESNameList.toOrderedDict())
        sendvl_elem.append(dstESNameList_elem)
    for comport_tx in virtuallink.selectall('.//ComPortTx'):
        iCDItem = ICDItem()
        iCDItem.ICDID = comport_tx.attrib('ID')
        iCDItem_elem = etree.Element('ICDItem', iCDItem.toOrderedDict())
        sendvl_elem.append(iCDItem_elem)
    return sendvl_elem


def generate_es_recvl(Port_Ref):
    virtuallink = Port_Ref.parent().parent()
    recvl = ES_RcvVL()
    recvl.IntegrityCheck = '1'
    recvl.Redundancy = '1'
    recvl.SWPort = '0'
    recvl.ServiceType = '0'
    recvl.SkewMax = '100'
    recvl.VLID = virtuallink.attrib('ID')
    recvl_elem = etree.Element('ES_RcvVL', recvl.toOrderedDict())
    dstESNameList = DstESNameList()
    dstESNameList.DstESName = icdreader.getelem(Port_Ref.attrib(
        'Guid')).getroottree().getroot().attrib['Hardware']
    dstESNameList_elem = etree.Element(
        'DstESNameList', dstESNameList.toOrderedDict())
    iCDItem = ICDItem()
    iCDItem.ICDID = Port_Ref.parent().attrib('ID')
    iCDItem_elem = etree.Element('ICDItem', iCDItem.toOrderedDict())
    recvl_elem.append(dstESNameList_elem)
    recvl_elem.append(iCDItem_elem)
    return recvl_elem


def generate_es_global(icddir, outputdir):
    hardwares = set()
    for root, dirs, files in os.walk(icddir):
        for file in files:
            handle = x3(xml2tree(os.path.join(root, file)).getroot())
            if not handle.attrib('Hardware'):
                continue
            hardwares.add(handle.attrib('Hardware'))
        # endfor
    # endfor
    for hardware in hardwares:
        folder = os.path.join(outputdir, hardware)
        if not os.path.isdir(folder):
            os.mkdir(folder)
        if not es_handels.get(hardware):
            CfgFileGlobal_elem = generate_es_cfgFileGlobal()
            EndSystemTable_elem = generate_es_endSystemTable(hardware)
            CfgFileGlobal_elem.append(EndSystemTable_elem)
            es_handels[hardware] = x3(CfgFileGlobal_elem)
            generate_pos_P2020careri(folder) if - \
                1 != hardware.find('GPM') else '0'
    # endfor


def generate_es_cfg(vlpath, icdreader, OUT_DIR, swnetcfgpath, icddir):
    Port_Refs = x3(xml2tree(vlpath).getroot()).selectall(".//Port_Ref")
    Tx_Port_Refs = x3(xml2tree(vlpath).getroot()).selectall(
        ".//ComPortTx/Port_Ref")
    Rx_Port_Refs = x3(xml2tree(vlpath).getroot()).selectall(
        ".//ComPortRx/Port_Ref")
    PartitionItem_elems: Dict[str, list[etree.Element()]] = dict()
    SendPort_elems: Dict[str, list[etree.Element()]] = dict()
    ReceivePort_elems: Dict[str, list[etree.Element()]] = dict()
    ES_SndVL_elems: Dict[str, list[etree.Element()]] = dict()
    ES_RcvVL_elems: Dict[str, list[etree.Element()]] = dict()
    # generate_es_global(icddir, outputdir)
    vl_portref_name_set = set()
    for Port_Ref in Port_Refs:
        vl_portref_name_set.add(Port_Ref.attrib('Name'))
    for Port_Ref in Port_Refs:
        # remove portref related to rgw
        if -1 != Port_Ref.attrib('Name').find('RGW'):
            continue
        # -----------------------------
        hardware = get_hw_name(Port_Ref.attrib('Guid'), icdreader)
        if not hardware:
            qlog.warn('{} is not exist!'.format(Port_Ref.attrib('Name')))
            continue
        if is_switch(hardware):
            continue
        hardware_folder = os.path.join(OUT_DIR, hardware)
        # es_xmlpath = os.path.join(hardware_folder, 'ES.xml')
        if not os.path.exists(hardware_folder):
            os.mkdir(hardware_folder)
        if not es_handels.get(hardware):
            CfgFileGlobal_elem = generate_es_cfgFileGlobal()
            EndSystemTable_elem = generate_es_endSystemTable(hardware)
            CfgFileGlobal_elem.append(EndSystemTable_elem)
            es_handels[hardware] = x3(CfgFileGlobal_elem)
            # generate_pos_P2020careri(hardware_folder) if -1 != hardware.find('GPM') else '0'
            generate_es_partitionItem_wrap(
                hardware, swnetcfgpath, PartitionItem_elems, icddir)
            generate_partition_cfg(hardware, icdreader,
                                   hardware_folder, vl_portref_name_set)
        # endif
        # if hardware not in PartitionItem_elems:
        #     PartitionItem_elems[hardware] = list()
        # partitionItem = generate_es_partitionItem(Port_Ref, len(PartitionItem_elems[hardware]), icdreader, hardware, swnetcfgpath)
        # generate_partition_cfg(Port_Ref, icdreader, hardware_folder)
        # if partitionItem.attrib['Name'] not in [partition.attrib['Name'] for partition in PartitionItem_elems[hardware]]:
        #     PartitionItem_elems[hardware].append(partitionItem)
        # endif
    # endfor

    for Port_Ref in Tx_Port_Refs:
        hardware = get_hw_name(Port_Ref.attrib('Guid'), icdreader)
        if not hardware:
            qlog.warn('{} is not exist!'.format(Port_Ref.attrib('Name')))
            continue
        if is_switch(hardware):
            continue
        if re.match('RGW\d\d_.*_.*', Port_Ref.attrib('Name')) is not None:
            continue
        if icdreader.getclselem(icdreader.getelem(Port_Ref.attrib('Guid')).attrib['GuidDef']).tag == 'A429Port':
            continue
        sendPort_elem = generate_es_sendport(
            Port_Ref, icdreader, PartitionItem_elems)
        sendvl_elem = generate_es_sendvl(Port_Ref)
        if hardware not in SendPort_elems:
            SendPort_elems[hardware] = list()
        # endif
        if sendPort_elem.attrib['TxVlId'] not in [SendPort_elem.attrib['TxVlId'] for SendPort_elem in SendPort_elems[hardware]]:
            SendPort_elems[hardware].append(sendPort_elem)
        # endif

        if hardware not in ES_SndVL_elems:
            ES_SndVL_elems[hardware] = list()
        # endif
        if sendvl_elem.attrib['VLID'] not in [ES_SndVL_elem.attrib['VLID'] for ES_SndVL_elem in ES_SndVL_elems[hardware]]:
            ES_SndVL_elems[hardware].append(sendvl_elem)
        # endif
    # endfor

    for Port_Ref in Rx_Port_Refs:
        hardware = get_hw_name(Port_Ref.attrib('Guid'), icdreader)
        if not hardware:
            qlog.warn('{} is not exist!'.format(Port_Ref.attrib('Name')))
            continue
        hardware = get_hw_name(Port_Ref.attrib('Guid'), icdreader)
        if is_switch(hardware):
            continue
        if re.match('RGW\d\d_.*_.*', Port_Ref.attrib('Name')) is not None:
            continue
        if icdreader.getclselem(icdreader.getelem(Port_Ref.attrib('Guid')).attrib['GuidDef']).tag == 'A429Port':
            continue

        try:
            receivePort_elem = generate_es_receivePort(Port_Ref, icdreader)
        except:
            continue
        recvl_elem = generate_es_recvl(Port_Ref)
        if hardware not in ReceivePort_elems:
            ReceivePort_elems[hardware] = list()
        # endif
        if receivePort_elem.attrib['RxVlId'] not in [ReceivePort_elem.attrib['RxVlId'] for ReceivePort_elem in ReceivePort_elems[hardware]]:
            ReceivePort_elems[hardware].append(receivePort_elem)
        # endif

        if hardware not in ES_RcvVL_elems:
            ES_RcvVL_elems[hardware] = list()
        # endif
        if recvl_elem.attrib['VLID'] not in [ES_RcvVL_elem.attrib['VLID'] for ES_RcvVL_elem in ES_RcvVL_elems[hardware]]:
            ES_RcvVL_elems[hardware].append(recvl_elem)
        # endif
    # endfor

    for hardware, es_handel in es_handels.items():
        for hardware_partition, partition_elems in PartitionItem_elems.items():
            if hardware != hardware_partition:
                continue
            # endif
            for partition_elem in partition_elems:
                es_handel.select(
                    './/EndSystemTable')._elem.append(partition_elem)
            # endfor
        # endfor
        for hardware_sendport, sendPort_elems in SendPort_elems.items():
            if hardware != hardware_sendport:
                continue
            # endif
            for sendPort_elem in sendPort_elems:
                es_handel.select(
                    './/EndSystemTable')._elem.append(sendPort_elem)
            # endfor
        # endfor
        for hardware_recvport, receivePort_elems in ReceivePort_elems.items():
            if hardware != hardware_recvport:
                continue
            # endif
            for receivePort_elem in receivePort_elems:
                es_handel.select(
                    './/EndSystemTable')._elem.append(receivePort_elem)
            # endfor
        # endfor
        for hardware_sendvl, sendvl_elems in ES_SndVL_elems.items():
            if hardware != hardware_sendvl:
                continue
            # endif
            for sendvl_elem in sendvl_elems:
                es_handel.select('.//EndSystemTable')._elem.append(sendvl_elem)
            # endfor
        # endfor
        for hardware_recvl, recvl_elems in ES_RcvVL_elems.items():
            if hardware != hardware_recvl:
                continue
            # endif
            for recvl_elem in recvl_elems:
                es_handel.select('.//EndSystemTable')._elem.append(recvl_elem)
            # endfor
        # endfor
        hardware_folder = os.path.join(OUT_DIR, hardware)
        hardware_path = os.path.join(hardware_folder, 'ES.xml')
        xml2file(es_handel._elem, hardware_path)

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


if __name__ == '__main__':

    parser = argparse.ArgumentParser(
        description="ES generate - build on 2019-02-26 10:36:11 - last version df5e649a9a")
    parser.add_argument("-i", "--ICD_DIR", required=True,
                        help="folder location of ICD which contains both ICD and RGW")
    parser.add_argument("-v", "--VL_PATH", required=True,
                        help="file path of VirtualLinks")
    parser.add_argument("-o", "--OUT_DIR", required=True, help="output folder")
    parser.add_argument("-s", "--SW_PATH", required=True, help="output folder")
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

    init_global(args.OUT_DIR, args.ICD_DIR)
    generate_es_cfg(args.VL_PATH, icdreader, args.OUT_DIR,
                    args.SW_PATH, args.ICD_DIR)

    for root, dirs, files in os.walk(args.OUT_DIR):
        for file in files:
            if -1 != os.path.join(root, file).find('GPM'):
                hardware_folder = os.path.dirname(os.path.join(root, file))
                generate_pos_P2020careri(hardware_folder)
