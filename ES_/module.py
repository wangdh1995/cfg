import os
from typing import Dict, List, Tuple

from lxml import etree
from x3 import x3, x3_group, xml2file, xml2tree

# global variable defined here
gpm_x3s: List[Tuple[x3, x3]] = []    # x3(es), x3(module)
# {appname, (x3(icd_app_class), x3(icd_app_instance))}
gpm_app_x3s: Dict[str, Tuple[x3, x3]] = dict()
x3_classes = []
icd_instance_x3s = []

# global method


def get_icd_filenames(icddir):
    class_files = []
    no_class_files = []
    if not icddir:
        print("param error in get_icd_filenames!!!")
    if not os.path.exists(icddir):
        print("{} is not exist!!!".format(icddir))
    for (dirpath, dirnames, filenames) in os.walk(icddir):
        for filename in filenames:
            if -1 != filename.find(".xml"):
                if -1 != dirpath.find("Classes"):
                    class_files.append(os.path.join(dirpath, filename))
                else:
                    no_class_files.append(os.path.join(dirpath, filename))
    return class_files, no_class_files


def check_vl(virlkdir):
    if not virlkdir:
        print("param error in check_vl!!")
    if not os.path.exists(virlkdir):
        print("{} is not exist!!".format(virlkdir))
    if -1 == virlkdir.find("VirtualLinks"):
        print("{} is not VirtualLinks.xml!!".format(virlkdir))
    # endif


def init_xml(dirpath):
    if not dirpath:
        print("param error in check_vl!!")
    if not os.path.exists(dirpath):
        print("{} is not exist!!".format(dirpath))
    xmlfile = os.path.join(dirpath, 'module.xml')
    Module = etree.Element('Module')
    Module.append(etree.Element('CoreOS'))
    Module.append(etree.Element('Applications'))
    Module.append(etree.Element('SharedDataRegions'))
    Module.append(etree.Element('SharedLibraryRegions'))
    Module.append(etree.Element('Partitions'))
    Module.append(etree.Element('Schedules'))
    Module.append(etree.Element('Connections'))
    Module.append(etree.Element('HealthMonitor'))
    Module.append(etree.Element('Payloads'))
    xml2file(Module, xmlfile)
    return x3(Module)


def init_module_cfg(configdir):
    if not configdir:
        print("param error in get_icd_filenames!!!")
    if not os.path.exists(configdir):
        print("{} is not exist!!!".format(configdir))
    # endif
    for (dirpath, _, filenames) in os.walk(configdir):
        for filename in filenames:
            full_file_name = os.path.join(dirpath, filename)
            # print(dirname)
            if -1 == full_file_name.find('GPM') or -1 == filename.find('ES'):
                continue
            root = init_xml(dirpath)
            gpm_x3s.append((x3(xml2tree(full_file_name).getroot()), root))
        # endfor
    # endfor


def get_hw_type(hw):
    # TODO change into enumrate
    if not hw or type(hw) != type("str"):
        print("param error in get_hw_type!!!")
        return
    if -1 != hw.find("GPM"):
        return 2
    elif -1 != hw.find("CCR") or -1 != hw.find("ARS"):
        return 1
    else:
        return 3


def initGlobal(icd_class_files, icd_instance_files, virlkdir):
    # generate_escfg(virlkdir, outputdir)
    if not icd_instance_files or type(icd_instance_files) != list:
        print("param error in initGlobal!!!")
        return
    for file in icd_class_files:
        x3_classes.append(x3(xml2tree(file).getroot()))

    for file in icd_instance_files:
        x3_instance = x3(xml2tree(file).getroot())
        icd_instance_x3s.append(x3_instance)
        hw = x3_instance.attrib("Hardware")
        hw_type = get_hw_type(hw) if hw is not None else -1
        if 2 != hw_type:
            continue
        for x3_class in x3_classes:
            if x3_class.attrib('Guid') == x3_instance.attrib('GuidDef'):
                gpm_app_x3s[x3_instance.attrib('Name')] = (
                    x3_class, x3_instance)
            # endif
        # endfor
    # endfor


def get_appclass(appname):
    for x3instance in icd_instance_x3s:
        if x3instance.attrib('Name') != appname:
            continue
        guid = x3instance.attrib('GuidDef')
    for x3class in x3_classes:
        if x3class.attrib('Guid') != guid:
            continue
        return x3class
    return -1


def get_appname():
    pass


def generate_CoreOS():
    for _, gpm in gpm_x3s:
        CoreOS_son = etree.Element('xi_include')
        CoreOS_son.set('href', 'P2020careri.xml')
        gpm.select('CoreOS')._elem.append(CoreOS_son)
    # endfor


def generate_Applications():
    for es_x3, gpm_x3 in gpm_x3s:
        Applications = gpm_x3.select('Applications')
        for PartitionItem in es_x3.selectall('.//PartitionItem'):
            name = PartitionItem.attrib('Name')
            Application = etree.Element('Application')
            Application.set('Name', name)
            Application_son = etree.Element('xi_include')
            Application_son.set('href', name + '.xml')
            Application.append(Application_son)
            Applications._elem.append(Application)
        # endfor
    # endfor


def generate_SharedLibraryRegions():
    for es_x3, gpm_x3 in gpm_x3s:
        SharedLibraryRegions = gpm_x3.select('SharedLibraryRegions')
        SharedLibrary = etree.Element('SharedLibrary')
        SharedLibrary.set('Name', 'pos')
        SharedLibrary_son = etree.Element('xi_include')
        SharedLibrary_son.set('href', 'pos.xml')
        SharedLibrary.append(SharedLibrary_son)
    # endfor


def generate_Partitions(virlkdir):
    for es_x3, gpm_x3 in gpm_x3s:
        Partitions = gpm_x3.select('Partitions')
        for PartitionItem in es_x3.selectall('.//PartitionItem'):
            PartitionID = PartitionItem.attrib('PartitionID')
            Partition = etree.Element('Partition')
            Partition.set('Id', PartitionID)
            Partition.set('Name', PartitionItem.attrib('Name'))
            PartitionDescription = etree.Element('PartitionDescription')
            Application = etree.Element('Application')
            Application.set('NameRef', PartitionItem.attrib('Name'))
            SharedLibraryRegion = etree.Element('SharedLibraryRegion')
            SharedLibraryRegion.set('NameRef', 'pos')
            Settings = etree.Element('Settings')
            Settings.set('PartitionHMTable', 'part2Hm')
            Settings.set('RequiredMemorySize', '')
            Settings.set('allocDisable', '')
            Settings.set('appsIdleRelinquishEnabled', '0')
            Settings.set('appsPriority', '-1')
            Settings.set('fpExcEnable', '1')
            Settings.set('isrStackSize', '0xffffffff')
            Settings.set('maxEventQStallDuration', 'INFINITE_TIME')
            Settings.set('maxGlobalFDs', '10')
            Settings.set('numDrivers', '0xffffffff')
            Settings.set('numFiles', '0xffffffff')
            Settings.set('numLogMsgs', '0xffffffff')
            Settings.set('numStackGuardPages', '0xffffffff')
            Settings.set('numWorkerTasks', '1')
            Settings.set('selSvrQSize', '0xffffffff')
            Settings.set('syscallPermissions', '0x0007cff0')
            Settings.set('watchDogDuration', '0.0005')
            PartitionDescription.append(Application)
            PartitionDescription.append(SharedLibraryRegion)
            PartitionDescription.append(Settings)
            Partition.append(PartitionDescription)
            Partitions._elem.append(Partition)
        generate_PseudoPartition(virlkdir, es_x3, Partitions)


def generate_PseudoPartition(virlkdir, es_x3, Partitions):
    PartitionNames = [PartitionItem.attrib(
        'Name') for PartitionItem in es_x3.selectall('.//PartitionItem')]
    PseudoPartition = etree.Element('PseudoPartition')
    PseudoPartition.set('Id', '')
    PseudoPartition.set('Name', 'AfdxDriverPartition')
    PseudoPartition.set('Type', 'IO_PARTITION')
    PseudoPartitionDescription = etree.Element('PseudoPartitionDescription')
    Ports = etree.Element('Ports')
    vls = x3(xml2tree(virlkdir).getroot())
    for Port_Ref in vls.selectall('.//Port_Ref'):
        appname = Port_Ref.attrib('Name').split('.')[0]
        if appname not in PartitionNames:
            continue
        parent = Port_Ref.parent()
        appclass = get_appclass(appname)
        if 'ComPortRx' == parent.tag:
            Mode = parent.attrib('Mode')
            if Mode == 'QUEUING':
                try:
                    ports = appclass.selectall('.//A653QueuingPort')
                except:
                    print("ss", appname)
            else:
                ports = appclass.selectall('.//A653SamplingPort')
            for port in ports:
                if -1 == Port_Ref.attrib('Name').find(port.attrib('Name')):
                    continue
                Direction = port.attrib('Direction')
                MessageSize = port.attrib('MessageSize')
                QueueLength = port.attrib(
                    'QueueLength') if Mode == 'QUEUING' else '-1'
                Protocol = "RECEIVER_DISCARD" if Mode == 'QUEUING' else '-1'
        else:
            Direction = 'DESTINATION'
            vl = parent.parent()
            for TxPort_Ref in vl.selectall('.//ComPortRx/TxPort_Ref'):
                if -1 != TxPort_Ref.attrib('Name').find(parent.attrib('Name')):
                    Mode = TxPort_Ref.parent().attrib('Mode')
            if Mode == 'QUEUING':
                ports = appclass.selectall('.//A653QueuingPort')
            else:
                ports = appclass.selectall('.//A653SamplingPort')
            for port in ports:
                if -1 == Port_Ref.attrib('Name').find(port.attrib('Name')):
                    continue
                Direction = port.attrib('Direction')
                MessageSize = port.attrib('MessageSize')
                QueueLength = port.attrib(
                    'QueueLength') if Mode == 'QUEUING' else '-1'
                Protocol = "NOT_APPLICABLE" if Mode == 'QUEUING' else '-1'
        if Mode == 'QUEUING':
            Port = etree.Element('QueuingPort')
        else:
            Port = etree.Element('SamplingPort')
        Port.set('Attribute', 'PSEUDO_PORT')
        Port.set('Direction', Direction)
        Port.set('DriverName', 'a664_driver')
        Port.set('MessageSize', MessageSize)
        name = "pseudoport_a664_rx_" + \
            parent.attrib(
                'ID') if 'ComPortRx' == parent.tag else "pseudoport_a664_tx_" + parent.attrib('ID')
        Port.set('Name', name)
        if Mode == 'QUEUING':
            Port.set('Protocol', Protocol)
            Port.set('QueueLength', QueueLength)
        else:
            Port.set('RefreshRate', '')
        Ports.append(Port)
    Partitions._elem.append(PseudoPartition)
    PseudoPartition.append(PseudoPartitionDescription)
    PseudoPartitionDescription.append(Ports)


def generate_Schedules():
    pass


def generate_Connections(virlkdir):
    for es_x3, gpm_x3 in gpm_x3s:
        Connections = gpm_x3.select('Connections')
        appnames = []
        for PartitionItem in es_x3.selectall('.//PartitionItem'):
            appnames.append(PartitionItem.attrib('Name'))
        for Port_Ref in x3(xml2tree(virlkdir).getroot()).selectall('.//Port_Ref'):
            if Port_Ref.attrib('Name').split('.')[0] not in appnames:
                continue
            Channel = etree.Element('Channel')
            Channel.set('Id', '')
            Source = etree.Element('Source')
            Destination = etree.Element('Destination')
            if Port_Ref.parent().tag == 'ComPortRx':
                Source.set('PartitionNameRef', 'AfdxDriverPartition')
                Source.set('PortNameRef', 'pseudoport_a664_rx_' +
                           Port_Ref.parent().attrib('ID'))
                Destination.set('PartitionNameRef',
                                Port_Ref.attrib('Name').split('.')[0])
                Destination.set(
                    'PortNameRef', Port_Ref.attrib('Name').split('.')[1])
            else:
                Destination.set('PartitionNameRef', 'AfdxDriverPartition')
                Destination.set(
                    'PortNameRef', 'pseudoport_a664_tx_' + Port_Ref.parent().attrib('ID'))
                Source.set('PartitionNameRef',
                           Port_Ref.attrib('Name').split('.')[0])
                Source.set('PortNameRef', Port_Ref.attrib(
                    'Name').split('.')[1])
            Channel.append(Source)
            Channel.append(Destination)
            Connections._elem.append(Channel)


def generate_Payloads():
    for es_x3, gpm_x3 in gpm_x3s:
        Payloads = gpm_x3.select('Payloads')
        CoreOSPayload = etree.Element('CoreOSPayload')
        ConfigRecordPayload = etree.Element('configRecord')
        SharedLibraryPayload = etree.Element('pos')
        Payloads._elem.append(CoreOSPayload)
        Payloads._elem.append(ConfigRecordPayload)
        Payloads._elem.append(SharedLibraryPayload)
        for PartitionItem in es_x3.selectall('.//PartitionItem'):
            PartitionPayload = etree.Element('PartitionPayload')
            PartitionPayload.set('NameRef', PartitionItem.attrib('Name'))
            Payloads._elem.append(PartitionPayload)


def generate_SharedDataRegions():
    pass


def generate_HealthMonitor():
    pass


def generate_cfg(virlkdir):
    generate_CoreOS()
    generate_Applications()
    generate_SharedDataRegions()
    generate_SharedLibraryRegions()
    generate_Partitions(virlkdir)
    generate_Schedules()
    generate_Connections(virlkdir)
    generate_HealthMonitor()
    generate_Payloads()


def save_cfg(outputdir):
    for es_x3, gpm_x3 in gpm_x3s:
        xml2file(gpm_x3._elem, os.path.join(outputdir, es_x3.select(
            './/EndSystemTable').attrib('Name'), 'module.xml'))


if __name__ == "__main__":

    icddir = "C:/Users/xuhaiming/Desktop/Files/BP4.4_v1.4_b/BP"
    configdir = "C:/Users/xuhaiming/Desktop/ES"
    virlkdir = os.path.join(icddir, "VirtualLinks.xml")
    outputdir = "C:/Users/xuhaiming/Desktop/ES"
    icd_class_files, icd_instance_files = get_icd_filenames(icddir)
    check_vl(virlkdir)
    initGlobal(icd_class_files, icd_instance_files, virlkdir)

    # generate_escfg(virlkdir, outputdir)
    init_module_cfg(configdir)
    generate_cfg(virlkdir)
    save_cfg(outputdir)

    print("end")
