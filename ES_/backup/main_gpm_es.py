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

module_handles = dict()
GPM_LOCATION_ID = 0

ourpurdir = r'C:\Users\J\Desktop\rrrrr\CARERI-RGW\ES'
hardware_instance_handels = dict()
partition_hw_partition_dict = dict()


def init_global(icddir):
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


def is_gpm_application(icdreader, port_ref):
    try:
        hardware = icdreader.getelem(port_ref.attrib(
            'Guid')).getroottree().getroot().attrib['Hardware']
    except:
        return False
    if -1 != hardware.find('GPM_'):
        return True
    return False


def _is_gpmapptx_exists(tx_port_ref, tx_rx_port_ref_tuple_list):
    for (tx, rx) in tx_rx_port_ref_tuple_list:
        if tx_port_ref.attrib('Guid') == tx.attrib('Guid'):
            return True
    return False


def _is_gpmapprx_exists(rx_port_ref, tx_rx_port_ref_tuple_list):
    for (tx, rx) in tx_rx_port_ref_tuple_list:
        if rx_port_ref.attrib('Guid') == rx.attrib('Guid'):
            return True
    return False


def _build_vl_gpm_connection(vldir):
    vl_gpm_connection = dict()
    vl_root_handle = x3(xml2tree(vldir).getroot())
    for virtuallink in vl_root_handle.selectall('.//VirtualLink'):
        vlid = virtuallink.attrib('ID')
        if vlid == '10080':
            qlog.critical('ss')
        for rx_port_ref in virtuallink.selectall('.//ComPortRx/Port_Ref'):
            try:
                tx_port_ref = [tx_ptref for tx_ptref in virtuallink.selectall(
                    './/ComPortTx/Port_Ref') if tx_ptref.attrib('Guid') == rx_port_ref.parent().select('.//TxPort_Ref').attrib('Guid')][0]
            except:
                qlog.critical('ss')
            if is_gpm_application(icdreader, tx_port_ref):
                hardware = icdreader.getelem(tx_port_ref.attrib(
                    'Guid')).getroottree().getroot().attrib['Hardware']
                if vl_gpm_connection.get(hardware) is None:
                    vl_gpm_connection[hardware] = list()
                if not _is_gpmapptx_exists(tx_port_ref, vl_gpm_connection[hardware]):
                    vl_gpm_connection[hardware].append(
                        (tx_port_ref, rx_port_ref))
            if is_gpm_application(icdreader, rx_port_ref):
                hardware = icdreader.getelem(rx_port_ref.attrib(
                    'Guid')).getroottree().getroot().attrib['Hardware']
                if vl_gpm_connection.get(hardware) is None:
                    vl_gpm_connection[hardware] = list()
                if not _is_gpmapprx_exists(rx_port_ref, vl_gpm_connection[hardware]):
                    vl_gpm_connection[hardware].append(
                        (tx_port_ref, rx_port_ref))
    return vl_gpm_connection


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


def generate_es_template(outputdir, icddir):
    for hardwarename, gpm_info in vl_gpm_connection.items():
        root = generate_es_cfgFileGlobal()
        root.append(generate_es_endSystemTable(hardwarename))
        module_handles[hardwarename] = x3(root)
        gpmdir = os.path.join(outputdir, hardwarename, 'module.xml')
        generate_partition(hardwarename, gpmdir,
                           module_handles[hardwarename], icddir)


def vlid_to_ip(vlid):
    third_pos = str((vlid >> 8) & 0xff)
    fourth_pos = str(vlid & 0xff)
    return '224.224.{}.{}'.format(third_pos, fourth_pos)


def generate_sendport(tx_port_ref, module_handle):
    for sendport in module_handle.selectall('.//SendPort'):
        if tx_port_ref.parent().attrib('ID') == sendport.attrib('PortId'):
            qlog.warn("sendport {} is repeat, discard!".format(
                sendport.attrib('PortId')))
            return
    matchresult = re.match('RGW\d\d_.*_.*', tx_port_ref.attrib('Name'))
    if matchresult is None:
        clselem = icdreader.getclselem(icdreader.getelem(
            tx_port_ref.attrib('Guid')).attrib['GuidDef'])
    else:
        clselem = icdreader.getelem(tx_port_ref.attrib('Guid'))
    virtuallink = tx_port_ref.parent().parent()
    appname = tx_port_ref.attrib('Name').split('.')[0]
    sendport = SendPort()
    sendport.BufferNum = '1' if - \
        1 != clselem.tag.find('Sampling') else clselem.attrib['QueueLength']
    sendport.DstIP = icdreader.getelem(tx_port_ref.attrib('Guid')).getroottree().getroot().attrib['IpAddress'] if tx_port_ref.parent(
    ).attrib('IPDestAddrFormat') != 'MULTICAST' else vlid_to_ip(int(tx_port_ref.parent().attrib('ID')))
    sendport.FragmentationAllowed = '1' if int(
        clselem.attrib['MessageSize']) > int(virtuallink.attrib('MTU')) else '0'
    sendport.MessageLength = clselem.attrib['MessageSize']
    sendport.SamplingFrequency = '1' if - \
        1 != clselem.tag.find('Sampling') else clselem.attrib['QueueLength']
    sendport.DstUDP = tx_port_ref.parent().attrib('UdpSrcId')
    sendport.LoaderID = '0'
    sendport.PartitionId = [PartitionItem.attrib('PartitionID') for PartitionItem in module_handle.selectall(
        './/PartitionItem') if PartitionItem.attrib('Name') == appname][0]
    sendport.PortId = tx_port_ref.parent().attrib('ID')
    sendport.PortType = '0'
    sendport.ServiceType = '0' if -1 != clselem.tag.find('Sampling') else '1'
    sendport.SnmpID = '0'
    sendport.SrcUDP = tx_port_ref.parent().attrib('UdpSrcId')
    sendport.TxSubvlId = tx_port_ref.parent().attrib('SubVLID')
    sendport.TxVlId = virtuallink.attrib('ID')
    sendport_elem = etree.Element(SendPort.__name__, sendport.toOrderedDict())
    module_handle.select('.//EndSystemTable')._elem.append(sendport_elem)


def generate_sendvl(tx_port_ref, module_handle):
    virtuallink = tx_port_ref.parent().parent()
    for sendvl in module_handle.selectall('.//ES_SndVL'):
        if sendvl.attrib('VLID') == virtuallink.attrib('ID'):
            return
    matchresult = re.match('RGW\d\d_.*_.*', tx_port_ref.attrib('Name'))
    if matchresult is None:
        clselem = icdreader.getclselem(icdreader.getelem(
            tx_port_ref.attrib('Guid')).attrib['GuidDef'])
    else:
        clselem = icdreader.getelem(tx_port_ref.attrib('Guid'))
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
        if rxPort_Ref.parent().select('.//TxPort_Ref').attrib('Guid') == tx_port_ref.attrib('Guid'):
            try:
                hardware_set.add(
                    icdreader.getelem(rxPort_Ref.attrib('Guid')).getroottree().getroot().attrib['Hardware'])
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
    module_handle.select('.//EndSystemTable')._elem.append(sendvl_elem)


def generate_tx_es_detail(tx_port_ref, module_handle):
    for sendport in module_handle.selectall('.//SendPort '):
        if sendport.attrib('PortId') == tx_port_ref.attrib('ID'):
            return
    generate_sendport(tx_port_ref, module_handle)
    generate_sendvl(tx_port_ref, module_handle)


def generate_recvport(rx_port_ref, module_handle):
    for recvport in module_handle.selectall('.//ReceivePort'):
        if rx_port_ref.parent().attrib('ID') == recvport.attrib('PortId'):
            qlog.warn("recvport {} is repeat, discard!".format(
                recvport.attrib('PortId')))
            return
    virtuallink = rx_port_ref.parent().parent()
    matchresult = re.match('RGW\d\d_.*_.*', rx_port_ref.attrib('Name'))
    if matchresult is None:
        clselem = icdreader.getclselem(icdreader.getelem(
            rx_port_ref.attrib('Guid')).attrib['GuidDef'])
    else:
        clselem = icdreader.getelem(rx_port_ref.attrib('Guid'))
    receivePort = ReceivePort()
    receivePort.BufferNum = '1' if - \
        1 != clselem.tag.find('Sampling') else clselem.attrib['QueueLength']
    receivePort.DstIP = icdreader.getelem(rx_port_ref.attrib(
        'Guid')).getroottree().getroot().attrib['IpAddress']
    receivePort.DstUDP = rx_port_ref.parent().attrib('UdpDstId')
    receivePort.FragmentationAllowed = '1' if int(
        clselem.attrib['MessageSize']) > int(virtuallink.attrib('MTU')) else '0'
    receivePort.LoaderID = '0'
    receivePort.MessageLength = clselem.attrib['MessageSize']
    comport_tx = [comport_tx for comport_tx in virtuallink.selectall('.//ComPortTx') if comport_tx.select(
        './/Port_Ref').attrib('Guid') == rx_port_ref.parent().select('.//TxPort_Ref').attrib('Guid')][0]
    tx_port_ref = comport_tx.select('.//Port_Ref')
    receivePort.SrcIP = icdreader.getelem(tx_port_ref.attrib(
        'Guid')).getroottree().getroot().attrib['IpAddress']
    receivePort.PortId = rx_port_ref.parent().attrib('ID')
    receivePort.PortType = '0'
    receivePort.RxVlId = virtuallink.attrib('ID')
    receivePort.SamplingFrequency = '1' if - \
        1 != clselem.tag.find('Sampling') else clselem.attrib['QueueLength']
    receivePort.ServiceType = '0' if - \
        1 != clselem.tag.find('Sampling') else '1'
    receivePort.SnmpID = '0'
    receivePort.SrcUDP = rx_port_ref.parent().attrib('UdpDstId')
    receivePort_elem = etree.Element(
        'ReceivePort', receivePort.toOrderedDict())
    module_handle.select('.//EndSystemTable')._elem.append(receivePort_elem)


def generate_recvvl(rx_port_ref, module_handle):
    virtuallink = rx_port_ref.parent().parent()
    virtuallink._elem[:] = sorted(virtuallink._elem, key=lambda x: x.tag)
    for recvvl in module_handle.selectall('.//ES_RcvVL'):
        if recvvl.attrib('RxVlId') == virtuallink.attrib('ID'):
            return
    recvl = ES_RcvVL()
    recvl.IntegrityCheck = '1'
    recvl.Redundancy = '1'
    recvl.SWPort = '0'
    recvl.ServiceType = '0'
    recvl.SkewMax = '100'
    recvl.VLID = virtuallink.attrib('ID')
    recvl_elem = etree.Element('ES_RcvVL', recvl.toOrderedDict())
    dstESNameList = DstESNameList()
    dstESNameList.DstESName = icdreader.getelem(rx_port_ref.attrib(
        'Guid')).getroottree().getroot().attrib['Hardware']
    dstESNameList_elem = etree.Element(
        'DstESNameList', dstESNameList.toOrderedDict())
    iCDItem = ICDItem()
    iCDItem.ICDID = rx_port_ref.parent().attrib('ID')
    iCDItem_elem = etree.Element('ICDItem', iCDItem.toOrderedDict())
    recvl_elem.append(dstESNameList_elem)
    recvl_elem.append(iCDItem_elem)
    module_handle.select('.//EndSystemTable')._elem.append(recvl_elem)


def generate_rx_es_detail(rx_port_ref, module_handle):
    for recvport in module_handle.selectall('.//ReceivePort '):
        if recvport.attrib('PortId') == rx_port_ref.attrib('ID'):
            return
    generate_recvport(rx_port_ref, module_handle)
    generate_recvvl(rx_port_ref, module_handle)


def generate_es(vl_gpm_connection):
    for hardwarename, gpm_info in vl_gpm_connection.items():
        module_handle = module_handles[hardwarename]
        for tx_port_ref, rx_port_ref in gpm_info:
            if is_gpm_application(icdreader, tx_port_ref) and is_gpm_application(icdreader, rx_port_ref) and icdreader.getelem(tx_port_ref.attrib('Guid')).getroottree().getroot().attrib['Hardware'] == icdreader.getelem(rx_port_ref.attrib('Guid')).getroottree().getroot().attrib['Hardware']:
                generate_tx_es_detail(tx_port_ref, module_handle)
                generate_rx_es_detail(rx_port_ref, module_handle)
            elif is_gpm_application(icdreader, tx_port_ref) and hardwarename == icdreader.getelem(tx_port_ref.attrib('Guid')).getroottree().getroot().attrib['Hardware']:
                generate_tx_es_detail(tx_port_ref, module_handle)
            elif is_gpm_application(icdreader, rx_port_ref) and hardwarename == icdreader.getelem(rx_port_ref.attrib('Guid')).getroottree().getroot().attrib['Hardware']:
                generate_rx_es_detail(rx_port_ref, module_handle)

    for hardware, module_handle in module_handles.items():
        filepath = os.path.join(ourpurdir, hardware, 'ES.xml')
        P_DICT = {
            "PartitionItem": 1,
            "SendPort": 2,
            "ReceivePort": 3,
            "ES_SndVL": 4,
            "ES_RcvVL": 5
        }
        module_handle[0]._elem[:] = sorted(
            module_handle[0]._elem, key=lambda x: P_DICT[x.tag])
        xml2file(module_handle.getroot()._elem, filepath)


def getGpmClassATA(icddir):
    for root, dirs, files in os.walk(icddir):
        for file in files:
            fpath = os.path.join(root, file)
            if -1 != fpath.find('GPMClass.xml'):
                ata = xml2tree(fpath).getroot().attrib['ATA']
                return ata


def refactor_ipaddress(partition, icdreader, partitionid, icddir):
    appelem = partition._elem
    hardware = appelem.attrib['Hardware']
    if hardware.find('GPM'):
        atano = getGpmClassATA(icddir)[0:2]
    else:
        atano = icdreader.getclselem(
            partition.attrib('GuidDef')).attrib['ATA'][0:2]
    pos = hardware_instance_handels[hardware].attrib('EquipmentPosition')
    ipaddress = '10.{}.{}.{}'.format(atano, pos, partitionid)
    return ipaddress


def generate_partition(hardwarename, gpmdir, module_handle, icddir):
    gpm_handel = x3(xml2tree(gpmdir).getroot())
    for partition in gpm_handel.selectall('.//Partitions/Partition'):
        partitionItem = PartitionItem()
        partitionItem.Name = partition.attrib('Name')
        partitionItem.PartitionID = partition.attrib('Id')
        for param in partition_hw_partition_dict[hardwarename]:
            if param.attrib('Name') == partitionItem.Name:
                pa = param
        partitionItem.IPAddress = refactor_ipaddress(
            pa, icdreader, partitionItem.PartitionID, icddir)
        partitionItem_elem = etree.Element(
            PartitionItem.__name__, partitionItem.toOrderedDict())
        module_handle.select(
            './/EndSystemTable')._elem.append(partitionItem_elem)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description="ES generate - build on 2019-02-28 04:53:56 - last version 93184a6d62")
    parser.add_argument("-i", "--ICD_DIR", required=True,
                        help="folder location of ICD which contains both ICD and RGW")
    parser.add_argument("-v", "--VL_PATH", required=True,
                        help="file path of VirtualLinks")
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

    init_global(args.ICD_DIR)

    qlog.info("Program start.")

    icdreader = common.IcdReader(args.ICD_DIR)
    qlog.info("Read icd finish.")

    vl_gpm_connection = _build_vl_gpm_connection(args.VL_PATH)
    generate_es_template(args.OUT_DIR, args.ICD_DIR)
    generate_es(vl_gpm_connection)
