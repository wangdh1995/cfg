import argparse
import copy
import os
from typing import Dict, Tuple

from lxml import etree
from quixote.core import qlog
from x3 import x3, xml2file, xml2tree

import common
from ES_.eselemdefs import *

qlog = common.utility.NonVervoseLogger(qlog)

module_handels: Dict[str, Tuple[x3, x3]] = dict()
es_handles: Dict[str, x3] = dict()
partition_hw_partition_dict = dict()


def init_global(icddir):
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


# TODO   Any better solution ??
def get_connected_switch_cfg(hardwarename, icddir):
    switchname = hardwarename.split('.')[0] + '.xml'
    for root, dirs, files in os.walk(icddir):
        filenames = list(
            filter(lambda filename: filename == switchname, files))
        if 0 == len(filenames):
            continue
        # endif
        switch_file = os.path.join(root, filenames[0])
        break
    return x3(xml2tree(switch_file).getroot())


def generate_coreos(module_handel):
    xi_include = etree.Element('xi_include')
    xi_include.set('href', 'P2020careri.xml')
    module_handel.select('CoreOS')._elem.append(xi_include)


def generate_applications(hardware, icdreader, module_handel):
    # if hardware in [application.attrib('Name') for application in module_handel.selectall('.//Applications/Application')]:
    #     return
    partition_sets = partition_hw_partition_dict[hardware]
    for partition in partition_sets:
        application = etree.Element('Application')
        application.set('Name', partition.attrib('Name'))
        xi_include = etree.Element('xi_include')
        xi_include.set('href', partition.attrib('Name') + '.xml')
        application.append(xi_include)
        module_handel.select('Applications')._elem.append(application)


def generate_sharedlibraryregions(module_handel):
    sharedlibrary = etree.Element('SharedLibrary')
    sharedlibrary.set('Name', 'pos')
    include = etree.Element('xi_include')
    include.set('href', 'pos.xml')
    sharedlibrary.append(include)
    module_handel.select('SharedLibraryRegions')._elem.append(sharedlibrary)


def generate_partitions(hardware, icdreader, module_handel):
    partition_sets = partition_hw_partition_dict[hardware]
    for partitionitem in partition_sets:
        partition = etree.Element('Partition')
        clsemel = icdreader.getclselem(partitionitem.attrib('GuidDef'))
        partition.set(
            'Id', str(len(module_handel.selectall('//Partitions/Partition')) + 1))
        partition.set('Name', partitionitem.attrib('Name'))
        partitiondescription = etree.Element('PartitionDescription')
        application = etree.Element('Application')
        application.set('NameRef', partitionitem.attrib('Name'))
        sharedlibraryregion = etree.Element('SharedLibraryRegion')
        sharedlibraryregion.set('NameRef', 'pos')
        settings = Settings()
        if clsemel.getroottree().getroot().attrib['RequiredMemorySize'] != "-1":
            settings.RequiredMemorySize = '0x{:08X}'.format(
                int(clsemel.getroottree().getroot().attrib['RequiredMemorySize']))
        else:
            settings.RequiredMemorySize = "0x00633000"
        settings.watchDogDuration = '0.0005'
        settings.syscallPermissions = '0xffffffff'
        settings.selSvrQSize = '0xffffffff'
        settings.numWorkerTasks = '1'
        settings.numStackGuardPages = '0xffffffff'
        settings.numLogMsgs = '0xffffffff'
        settings.numFiles = '0xffffffff'
        settings.numDrivers = '0xffffffff'
        settings.maxGlobalFDs = '10'
        settings.maxEventQStallDuration = 'INFINITE_TIME'
        settings.isrStackSize = '0xffffffff'
        settings.fpExcEnable = '1'
        settings.appsPriority = '-1'
        settings.appsIdleRelinquishEnabled = '0'
        settings.allocDisable = 'true'
        # settings.RequiredMemorySize = 'Undefined'
        settings.PartitionHMTable = 'part2Hm'
        settings_elem = etree.Element(
            Settings.__name__, settings.toOrderedDict())
        partitiondescription.append(application)
        partitiondescription.append(sharedlibraryregion)
        partitiondescription.append(settings_elem)
        partition.append(partitiondescription)
        module_handel.select('.//Partitions')._elem.insert(len(module_handel.selectall('.//Partitions/Partition')),
                                                           partition)


def generate_pseudopartition(module_handel):
    pseudopartition = PseudoPartition()
    pseudopartition.Id = '255'
    pseudopartition.Name = 'AfdxDriverPartition'
    pseudopartition.Type = 'IO_PARTITION'
    pseudopartition_elem = etree.Element(
        PseudoPartition.__name__, pseudopartition.toOrderedDict())
    pseudopartitiondescription = etree.Element('PseudoPartitionDescription')
    ports = etree.Element('Ports')
    pseudopartitiondescription.append(ports)
    pseudopartition_elem.append(pseudopartitiondescription)
    module_handel.select('.//Partitions')._elem.append(pseudopartition_elem)


def generate_schedules(hardware, module_handel, ICD_DIR):
    gpmname = hardware.split('.')[1]
    schedules_elem = module_handel.select('.//Schedules')._elem
    sw_cfg = get_connected_switch_cfg(hardware, ICD_DIR)
    gpmschedules = list(filter(lambda x: x.attrib(
        'Name') == gpmname, sw_cfg.selectall('.//GPM')))[0].selectall('.//GPMSchedule')
    gpmschedules = sorted(gpmschedules, key=lambda x: x.attrib('ScheduleID'))
    for gpmschedule in gpmschedules:
        schedule = etree.Element('Schedule')
        schedule.set('Id', gpmschedule.attrib('ScheduleID'))
        for schedulewindow in gpmschedule.selectall('.//ScheduleWindow'):
            partitionwindow = etree.Element('PartitionWindow')
            partitionwindow.set('Duration', str(
                float(schedulewindow.attrib('WindowDuration'))/1000))
            partitionwindow.set('PartitionNameRef',
                                schedulewindow.attrib('Name'))
            partitionwindow.set('ReleasePoint', '1')
            schedule.append(partitionwindow)
        # endfor
        schedules_elem.append(schedule)
    # endfor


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
        for rx_port_ref in virtuallink.selectall('.//ComPortRx/Port_Ref'):
            try:
                tx_port_ref = [tx_ptref for tx_ptref in virtuallink.selectall(
                    './/ComPortTx/Port_Ref') if tx_ptref.attrib('Guid') == rx_port_ref.parent().select('.//TxPort_Ref').attrib('Guid')][0]
            except:
                qlog.warn('ss')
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


def generate_pseudopartition_ports(vl_gpm_connection, hardwarename, icdreader, module_handel, es_handle):
    for hardware, tx_rx_tuple_list in vl_gpm_connection.items():
        for (tx_port_ref, rx_port_ref) in tx_rx_tuple_list:
            if tx_port_ref.attrib('Guid') == 'ad4f51310-d1a7-41eb-b200-91b6c40133eea' and hardwarename == 'CCR_LEFT.GPM_L1':
                qlog.warn('ss')
            if hardwarename != hardware:
                continue
            if is_gpm_application(icdreader, tx_port_ref) and is_gpm_application(icdreader, rx_port_ref) and icdreader.getelem(tx_port_ref.attrib('Guid')).getroottree().getroot().attrib['Hardware'] == icdreader.getelem(rx_port_ref.attrib('Guid')).getroottree().getroot().attrib['Hardware']:
                tx_clselem = icdreader.getclselem(icdreader.getelem(
                    tx_port_ref.attrib('Guid')).attrib['GuidDef'])
                rx_clselem = icdreader.getclselem(icdreader.getelem(
                    rx_port_ref.attrib('Guid')).attrib['GuidDef'])
                generate_pseudopartition_ports_detail(
                    tx_clselem, tx_port_ref, module_handel, icdreader, es_handle)
                generate_pseudopartition_ports_detail(
                    rx_clselem, rx_port_ref, module_handel, icdreader, es_handle)
            elif is_gpm_application(icdreader, tx_port_ref) and hardwarename == icdreader.getelem(tx_port_ref.attrib('Guid')).getroottree().getroot().attrib['Hardware']:
                port_ref = tx_port_ref
                clselem = icdreader.getclselem(icdreader.getelem(
                    tx_port_ref.attrib('Guid')).attrib['GuidDef'])
                generate_pseudopartition_ports_detail(
                    clselem, port_ref, module_handel, icdreader, es_handle)
            elif is_gpm_application(icdreader, rx_port_ref) and hardwarename == icdreader.getelem(rx_port_ref.attrib('Guid')).getroottree().getroot().attrib['Hardware']:
                port_ref = rx_port_ref
                clselem = icdreader.getclselem(icdreader.getelem(
                    rx_port_ref.attrib('Guid')).attrib['GuidDef'])
                generate_pseudopartition_ports_detail(
                    clselem, port_ref, module_handel, icdreader, es_handle)


def generate_pseudopartition_ports_detail(clselem, port_ref, module_handel, icdreader, es_handle):
    if port_ref.parent().tag == 'ComPortRx':
        name = 'pseudoport_a664_rx_' + port_ref.parent().attrib('ID')
    else:
        name = 'pseudoport_a664_tx_' + port_ref.parent().attrib('ID')
    for samplingport in module_handel.selectall('.//SamplingPort'):
        if samplingport.attrib('Name') == name:
            return
    for queuingport in module_handel.selectall('.//QueuingPort'):
        if queuingport.attrib('Name') == name:
            return
    if -1 != clselem.tag.find('Sampling'):
        port = SamplingPort()
        port.RefreshRate = str(int(clselem.attrib['RefreshPeriod']) / 1000)
    elif -1 != clselem.tag.find('Queuing'):
        port = QueuingPort()
        port.Protocol = "RECEIVER_DISCARD" if clselem.attrib[
            'Direction'] == 'Destination' else 'NOT_APPLICABLE'
        port.QueueLength = clselem.attrib['QueueLength']
    port.Attribute = 'PSEUDO_PORT'
    port.DriverName = 'a664_driver'
    port.Direction = 'SOURCE' if clselem.attrib['Direction'] == 'Destination' else 'DESTINATION'
    # port.Direction = 'DESTINATION'
    port.MessageSize = clselem.attrib['MessageSize']
    # port.Name = 'pseudoport_a664_rx_' + tx_port_ref.parent().attrib('ID')
    port.Name = 'pseudoport_a664_rx_' + port_ref.parent().attrib(
        'ID') if port_ref.parent().tag == 'ComPortRx' else 'pseudoport_a664_tx_' + port_ref.parent().attrib(
        'ID')
    if -1 != clselem.tag.find('Sampling'):
        port_elem = etree.Element(SamplingPort.__name__, port.toOrderedDict())
        module_handel.select(
            './/PseudoPartition/PseudoPartitionDescription/Ports')._elem.append(port_elem)
    elif -1 != clselem.tag.find('Queuing'):
        port_elem = etree.Element(QueuingPort.__name__, port.toOrderedDict())
        module_handel.select('.//PseudoPartition/PseudoPartitionDescription/Ports')._elem.insert(
            len(module_handel.selectall('.//PseudoPartitionDescription/Ports/QueuingPort')), port_elem)
    # generate_es_port(clselem, port_ref, icdreader, es_handle)


def generate_es_port(clselem, port_ref, icdreaderes_handle):
    if port_ref.parent().tag == 'ComPortTx':
        sendport = SendPort()
        sendport.BufferNum = '1' if - \
            1 != clselem.tag.find('Sampling') else clselem.attrib['QueueLength']
        sendport.DstIP = icdreader.getelem(port_ref.attrib('Guid')).getroottree().getroot().attrib[
            'IpAddress'] if Port_Ref.parent().attrib('IPDestAddrFormat') != 'MULTICAST' else vlid_to_ip(
            int(virtuallink.attrib('ID')))
        # sendport.DstIP = icdreader.getelem(Port_Ref.attrib('Guid')).getroottree().getroot().attrib['IpAddress']
        sendport.FragmentationAllowed = '1' if int(clselem.attrib['MessageSize']) > int(
            virtuallink.attrib('MTU')) else '0'
        sendport.MessageLength = clselem.attrib['MessageSize']
        sendport.SamplingFrequency = '1' if - \
            1 != clselem.tag.find('Sampling') else clselem.attrib['QueueLength']
        sendport.DstUDP = Port_Ref.parent().attrib('UdpSrcId')
        sendport.LoaderID = '0'

    port.Name = 'pseudoport_a664_rx_' + port_ref.parent().attrib('ID') if port_ref.parent(
    ).tag == 'ComPortRx' else 'pseudoport_a664_tx_' + port_ref.parent().attrib('ID')


def generate_connections(vl_gpm_connection, hardwarename, icdreader, module_handel):
    for hardware, tx_rx_tuple_list in vl_gpm_connection.items():
        for (tx_port_ref, rx_port_ref) in tx_rx_tuple_list:
            if hardwarename != hardware:
                continue
            if is_gpm_application(icdreader, tx_port_ref) and is_gpm_application(icdreader, rx_port_ref) and \
                    icdreader.getelem(tx_port_ref.attrib('Guid')).getroottree().getroot().attrib['Hardware'] == \
                    icdreader.getelem(rx_port_ref.attrib('Guid')).getroottree().getroot().attrib['Hardware']:
                tx_clselem = icdreader.getclselem(icdreader.getelem(
                    tx_port_ref.attrib('Guid')).attrib['GuidDef'])
                rx_clselem = icdreader.getclselem(icdreader.getelem(
                    rx_port_ref.attrib('Guid')).attrib['GuidDef'])
                generate_connections_detail(
                    tx_clselem, tx_port_ref, module_handel)
                generate_connections_detail(
                    rx_clselem, rx_port_ref, module_handel)
            elif is_gpm_application(icdreader, tx_port_ref) and hardwarename == icdreader.getelem(tx_port_ref.attrib('Guid')).getroottree().getroot().attrib['Hardware']:
                port_ref = tx_port_ref
                clselem = icdreader.getclselem(icdreader.getelem(
                    tx_port_ref.attrib('Guid')).attrib['GuidDef'])
                generate_connections_detail(clselem, port_ref, module_handel)
            elif is_gpm_application(icdreader, rx_port_ref) and hardwarename == icdreader.getelem(rx_port_ref.attrib('Guid')).getroottree().getroot().attrib['Hardware']:
                port_ref = rx_port_ref
                clselem = icdreader.getclselem(icdreader.getelem(
                    rx_port_ref.attrib('Guid')).attrib['GuidDef'])
                generate_connections_detail(clselem, port_ref, module_handel)


def generate_connections_detail(clselem, port_ref, module_handel):
    if port_ref.parent().tag == 'ComPortRx':
        name = 'pseudoport_a664_rx_' + port_ref.parent().attrib('ID')
        for source in module_handel.selectall('.//Channel/Source'):
            if source.attrib('PortNameRef') == name:
                return
    else:
        name = 'pseudoport_a664_tx_' + port_ref.parent().attrib('ID')
        for destination in module_handel.selectall('.//Channel/Destination'):
            if destination.attrib('PortNameRef') == name:
                return
    channel = etree.Element('Channel')
    channel.set('Id', str(len(module_handel.selectall(
        './/Connections/Channel')._group) + 1))
    source = etree.Element('Source')
    destination = etree.Element('Destination')
    for Channel_x3 in module_handel.selectall('.//Connections/Channel'):
        if Channel_x3.select('Source').attrib('PartitionNameRef') == icdreader.getelem(port_ref.attrib('Guid')).getroottree().getroot().attrib['Name'] and Channel_x3.select('Source').attrib('PortNameRef') == clselem.attrib['Name']:
            if -1 != port_ref.parent().select('.//TxPort_Ref').attrib('Name').find('Session'):
                return
        if Channel_x3.select('Destination').attrib('PartitionNameRef') == icdreader.getelem(port_ref.attrib('Guid')).getroottree().getroot().attrib['Name'] and Channel_x3.select('Destination').attrib('PortNameRef') == clselem.attrib['Name']:
            if -1 != port_ref.parent().select('.//TxPort_Ref').attrib('Name').find('Session'):
                return
    if 'Destination' == clselem.attrib['Direction']:
        # tx_port_ref = [Port_Ref for Port_Ref in port_ref.parent().parent().selectall('.//ComPortTx/Port_Ref') if
        #                Port_Ref.attrib('Guid') == port_ref.parent().select('.//TxPort_Ref').attrib('Guid')][0]
        source.set('PartitionNameRef', 'AfdxDriverPartition')
        source.set('PortNameRef', 'pseudoport_a664_rx_' +
                   port_ref.parent().attrib('ID'))
        destination.set('PartitionNameRef',
                        icdreader.getelem(port_ref.attrib('Guid')).getroottree().getroot().attrib['Name'])
        destination.set('PortNameRef', clselem.attrib['Name'])
    elif 'Source' == clselem.attrib['Direction']:
        source.set('PartitionNameRef',
                   icdreader.getelem(port_ref.attrib('Guid')).getroottree().getroot().attrib['Name'])
        source.set('PortNameRef', clselem.attrib['Name'])
        destination.set('PartitionNameRef', 'AfdxDriverPartition')
        destination.set('PortNameRef', 'pseudoport_a664_tx_' +
                        port_ref.parent().attrib('ID'))
    channel.append(source)
    channel.append(destination)
    module_handel.select('.//Connections')._elem.append(channel)


def generate_healthmonitor(module_handel):
    healthmonitor_elem = module_handel.select('.//HealthMonitor')._elem
    healthmonitor_elem.append(generate_systemhmtable())
    modulehmtable_partitionhmtable_tuple = generate_modulehmtable_partitionhmtable()
    healthmonitor_elem.append(modulehmtable_partitionhmtable_tuple[0])
    healthmonitor_elem.append(modulehmtable_partitionhmtable_tuple[1])


def generate_systemhmtable():
    systemhmtable = etree.Element('SystemHMTable')
    systemhmtable.set('Name', 'systemHm')
    systemstates = [etree.Element('SystemState') for i in range(3)]
    erroridlevels = [etree.Element('ErrorIDLevel') for i in range(3)]
    systemstates[0].set('SystemState', 'HM_PARTITION_MODE')
    erroridlevels[0].set('ErrorIdentifier', 'HME_DEFAULT')
    erroridlevels[0].set('ErrorLevel', 'HM_PARTITION_LVL')
    systemstates[1].set('SystemState', 'HM_MODULE_MODE')
    erroridlevels[1].set('ErrorIdentifier', 'HME_DEFAULT')
    erroridlevels[1].set('ErrorLevel', 'HM_MODULE_LVL')
    systemstates[2].set('SystemState', 'HM_PROCESS_MODE')
    erroridlevels[2].set('ErrorIdentifier', 'HME_DEFAULT')
    erroridlevels[2].set('ErrorLevel', 'HM_PROCESS_LVL')
    for i in range(3):
        systemstates[i].append(erroridlevels[i])
        systemhmtable.append(systemstates[i])
    # endfor
    return systemhmtable


def generate_modulehmtable_partitionhmtable():
    modulehmtable = etree.Element('ModuleHMTable')
    modulehmtable.set('Name', 'moduleHm')
    partitionhmtable = etree.Element('PartitionHMTable')
    partitionhmtable.set('Name', 'part2Hm')
    systemstate = etree.Element('SystemState')
    erroridactions = [etree.Element('ErrorIDAction') for i in range(18)]
    erroridactions[0].set('ErrorAction', 'hmDefaultHandler')
    erroridactions[0].set('ErrorIdentifier', 'HME_UNKNOWN')
    erroridactions[1].set('ErrorAction', '')
    erroridactions[1].set('ErrorIdentifier', 'HME_NUMERIC_ERROR')
    erroridactions[2].set('ErrorAction', 'hmDH_HME_POWER_FAIL')
    erroridactions[2].set('ErrorIdentifier', 'HME_POWER_FAIL')
    erroridactions[3].set('ErrorAction', 'hmDH_HME_KERNEL')
    erroridactions[3].set('ErrorIdentifier', 'HME_KERNEL')
    erroridactions[4].set('ErrorAction', 'hmDH_EventLog')
    erroridactions[4].set('ErrorIdentifier', 'HME_CONFIG_ERROR')
    erroridactions[5].set('ErrorAction', 'hmDH_HME_INIT_ERROR')
    erroridactions[5].set('ErrorIdentifier', 'HME_INIT_ERROR')
    erroridactions[6].set('ErrorAction', 'hmDefaultHandler')
    erroridactions[6].set('ErrorIdentifier', 'HME_PARTITION_OVERFLOW')
    erroridactions[7].set('ErrorAction', 'hmDH_HME_PARTITION_MODE_SET')
    erroridactions[7].set('ErrorIdentifier', 'HME_PARTITION_MODE_SET')
    erroridactions[8].set('ErrorAction', 'hmDefaultHandler')
    erroridactions[8].set('ErrorIdentifier', 'HME_APEX_INTERNAL_ERROR')
    erroridactions[9].set('ErrorAction', 'hmDefaultHandler')
    erroridactions[9].set('ErrorIdentifier', 'HME_HM_INTERNAL_ERROR')
    erroridactions[10].set('ErrorAction', 'hmDefaultHandler')
    erroridactions[10].set('ErrorIdentifier', 'HME_PORT_INTERNAL_ERROR')
    erroridactions[11].set('ErrorAction', 'hmDH_HME_LOST_TICKS')
    erroridactions[11].set('ErrorIdentifier', 'HME_LOST_TICKS')
    erroridactions[12].set('ErrorAction', 'hmDefaultHandler')
    erroridactions[12].set('ErrorIdentifier', 'HME_HM_ERROR')
    erroridactions[13].set('ErrorAction', 'hmDefaultHandler')
    erroridactions[13].set('ErrorIdentifier', 'HME_HMQ_OVERFLOW')
    erroridactions[14].set('ErrorAction', '')
    erroridactions[14].set('ErrorIdentifier', 'HME_DATA_LOSS')
    erroridactions[15].set('ErrorAction', 'hmDefaultHandler')
    erroridactions[15].set('ErrorIdentifier', 'HME_HM_DEADLINE_MISSED')
    erroridactions[16].set('ErrorAction', 'hmDH_EventLog')
    erroridactions[16].set('ErrorIdentifier', 'HM_MSG')
    erroridactions[17].set('ErrorAction', 'hmDefaultHandler')
    erroridactions[17].set('ErrorIdentifier', 'HME_DEFAULT')
    [systemstate.append(erroridactions[i]) for i in range(18)]
    module_settings = etree.Element('Settings')
    module_settings.set('attributeMask', '0x00000001')
    module_settings.set('errorHandlerQueueThreshold', '0')
    module_settings.set('eventFilterMask', '0x00000000')
    module_settings.set('logEntriesThreshold', '98')
    module_settings.set('maxErrorHandlerQueueDepth', '0')
    module_settings.set('maxLogEntries', '100')
    module_settings.set('maxQueueDepth', '34')
    module_settings.set('notifMaxQueueDepth', '0')
    module_settings.set('notificationHandler', '')
    module_settings.set('queueThreshold', '32')
    module_settings.set('stackSize', '16384')
    modulehmtable.append(systemstate)
    modulehmtable.append(module_settings)
    partitionhmtable.append(copy.deepcopy(systemstate))
    settings = etree.Element('Settings')
    settings.set('attributeMask', '0x00000001')
    settings.set('errorHandlerQueueThreshold', '126')
    settings.set('eventFilterMask', '0xFFFFFFFF')
    settings.set('logEntriesThreshold', '98')
    settings.set('maxErrorHandlerQueueDepth', '128')
    settings.set('maxLogEntries', '100')
    settings.set('maxQueueDepth', '34')
    settings.set('notifMaxQueueDepth', '0')
    settings.set('notificationHandler', '')
    settings.set('queueThreshold', '32')
    settings.set('stackSize', '16384')
    partitionhmtable.append(settings)
    return (modulehmtable, partitionhmtable)


def generate_payloads(module_handel):
    coreospayload = etree.Element('CoreOSPayload')
    configrecordpayload = etree.Element('ConfigRecordPayload')
    sharedlibrarypayload = etree.Element('SharedLibraryPayload')
    configrecordpayload.set('NameRef', 'configRecord')
    sharedlibrarypayload.set('NameRef', 'pos')
    module_handel.select('.//Payloads')._elem.append(coreospayload)
    module_handel.select('.//Payloads')._elem.append(configrecordpayload)
    module_handel.select('.//Payloads')._elem.append(sharedlibrarypayload)
    for application in module_handel.selectall('.//Applications/Application'):
        partitionpayload = etree.Element('PartitionPayload')
        partitionpayload.set('NameRef', application.attrib('Name'))
        module_handel.select('.//Payloads')._elem.append(partitionpayload)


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


def generate_module(VL_PATH, icdreader, ICD_DIR):
    port_refs = [port_ref for port_ref in x3(xml2tree(VL_PATH).getroot()).selectall(
        './/Port_Ref') if is_gpm_application(icdreader, port_ref)]
    for port_ref in port_refs:
        hardware = icdreader.getelem(port_ref.attrib(
            'Guid')).getroottree().getroot().attrib['Hardware']
        if hardware in module_handels:
            module_handel = module_handels[hardware]
            # generate_applications(hardware, icdreader, module_handel)
        else:
            # xsi = "http://www.w3.org/2001/XMLSchema-instance"
            # xmlns = 'http://www.windriver.com/vxWorks653/ConfigRecord'
            # xi = 'http://www.w3.org/2001/XInclude'
            # NSMAP = {'xi' : xi}
            # Module = etree.Element('Module', nsmap=NSMAP)
            # Module.set('xmlns', xmlns)
            # Module.set('{' + xsi + '}schemaLocation', 'http://www.windriver.com/vxWorks653/ConfigRecord ../xml/cleanschema/Module.xsd')
            Module = etree.Element('Module')
            CfgFileGlobal_elem = generate_es_cfgFileGlobal()
            module_handel = x3(Module)
            es_handle = x3(CfgFileGlobal_elem)
            module_handels[hardware] = module_handel, CfgFileGlobal_elem
            module_handel._elem.append(etree.Element('CoreOS'))
            module_handel._elem.append(etree.Element('Applications'))
            module_handel._elem.append(etree.Element('SharedDataRegions'))
            module_handel._elem.append(etree.Element('SharedLibraryRegions'))
            module_handel._elem.append(etree.Element('Partitions'))
            module_handel._elem.append(etree.Element('Schedules'))
            module_handel._elem.append(etree.Element('Connections'))
            module_handel._elem.append(etree.Element('HealthMonitor'))
            module_handel._elem.append(etree.Element('Payloads'))
            generate_coreos(module_handel)
            generate_sharedlibraryregions(module_handel)
            generate_pseudopartition(module_handel)
            generate_schedules(hardware, module_handel, ICD_DIR)
            generate_healthmonitor(module_handel)
        # endif
    vl_gpm_connection = _build_vl_gpm_connection(VL_PATH)

    for hardwarename, (module_handel, es_handle) in module_handels.items():
        generate_pseudopartition_ports(
            vl_gpm_connection, hardwarename, icdreader, module_handel, es_handle)
        generate_connections(vl_gpm_connection, hardwarename,
                             icdreader, module_handel)
        generate_partitions(hardwarename, icdreader, module_handel)
        generate_applications(hardwarename, icdreader, module_handel)
        generate_payloads(module_handel)


def save_cfg(outputdir, icdreader):
    for hardware_name, (module_handel, _) in module_handels.items():
        hardware_folder = os.path.join(outputdir, hardware_name)
        if not os.path.isdir(hardware_folder):
            os.mkdir(hardware_folder)
        # endif
        xml_path = os.path.join(hardware_folder, 'module.xml')
        if os.path.isfile(xml_path):
            os.remove(xml_path)
        # endif
        # -i = "Files/Model System Elements" - v = "./ES/VirtualLinks.xml" - o = "./ES" - s = "./ES/SwitchNetConfig.xml"
        xml2file(module_handel._elem, xml_path)
        lines = None
        with open(xml_path, 'r') as file:
            lines = file.readlines()
            for i, line in enumerate(lines):
                pass
                # lines[i] = line.replace('xi_include', 'xi:include')
        with open(xml_path, 'w') as file:
            file.writelines(lines)

    # endfor


if __name__ == '__main__':

    parser = argparse.ArgumentParser(
        description="ES generate - build on 2019-02-28 04:02:35 - last version 93184a6d62")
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

    qlog.info("Program start.")

    icdreader = common.IcdReader(args.ICD_DIR)
    qlog.info("Read icd finish.")

    init_global(args.ICD_DIR)
    generate_module(args.VL_PATH, icdreader, args.ICD_DIR)
    save_cfg(args.OUT_DIR, icdreader)
