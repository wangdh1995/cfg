from x3 import x3, xml2tree
import argparse
import os
import glob
from estools.log import logger
from collections import defaultdict
from itertools import chain, groupby
from typing import Dict, List, Tuple
from estools.ESGenerator import ESBuilder
from estools.ModuleGenerate import GpmBuilder
from estools.SWGenerate import SwitchBuilder
from estools.GpmAppGenerator import GpmApplicationBuilder
from lxml import etree

# -i="D:\Developer\generate\Model System Elements" -v="D:\Developer\generate\vl.xml" -o="D:\Developer\generate\OUT" -x="D:\Developer\generate\pos.xml" -y="D:\Developer\generate\pos-api.xml" -z="D:\Developer\generate\P2020careri.xml"
# -a="D:\Developer\generate\AppInfoNew.xml" -t="D:\Developer\generate\ToPo.xml" -s="D:\Developer\generate\ScheDule.xml" -v="D:\Developer\generate\vl.xml" -o="D:\Developer\generate\OUT2" -x="D:\Developer\generate\pos.xml" -y="D:\Developer\generate\pos-api.xml" -z="D:\Developer\generate\P2020careri.xml"
ICD = 1
INTERMEDIATR_FILES = 2

# switchList = ["ARS_1A", "ARS_1B", "ARS_2A", "ARS_2B", "CCR_LEFT.ACS_LA", "CCR_LEFT.ACS_LB", "CCR_RIGHT.ACS_RA", "CCR_RIGHT.ACS_RB"]
# gpmList = ["CCR_LEFT.GPM_L1", "CCR_LEFT.GPM_L2", "CCR_LEFT.GPM_L3", "CCR_LEFT.GPM_L4", "CCR_LEFT.GPM_L5", "CCR_LEFT.GPM_L6", "CCR_RIGHT.GPM_R1", "CCR_RIGHT.GPM_R2", "CCR_RIGHT.GPM_R3", "CCR_RIGHT.GPM_R4", "CCR_RIGHT.GPM_R5", "CCR_RIGHT.GPM_R6"]
switchList = []
gpmList = []


def fetchHardware(guid, appinfoRoot):
    pass

def generateModuleRoot():
    xsi = "http://www.w3.org/2001/XMLSchema-instance"
    xmlns = 'http://www.windriver.com/vxWorks653/ConfigRecord'
    xi = 'http://www.w3.org/2001/XInclude'
    NSMAP = {'xi': xi}
    module = etree.Element('Module', nsmap=NSMAP)
    module.set('xmlns', xmlns)
    module.set('{' + xsi + '}schemaLocation',
                      'http://www.windriver.com/vxWorks653/ConfigRecord ../xml/cleanschema/Module.xsd')
    # return etree.Element("Module")
    return module

# def build(vlroot, appinfoRoot):
#     hw_portref_table = defaultdict(list)
#     highSpeedPorts = appinfoRoot.selectall('/AppInfo/Application/HFQueuingPort') + appinfoRoot.selectall('/AppInfo/Application/HFSamplingPort') \
#                      + appinfoRoot.selectall('/AppInfo/Application/A653QueuingPort') + appinfoRoot.selectall('/AppInfo/Application/A653SamplingPort')
#     for k, v in (highSpeedPort.parent().attrib('Hardware'), txport_ref for txport_ref in vlroot.selectall('/VirtualLinks/VirtualLink/ComPortTx/Port_Ref') for highSpeedPort in highSpeedPorts if txport_ref.attrib('Guid') == highSpeedPort.attrib('Guid')):
#         hw_portref_table[k].append(v)


# 加上对于RxPort的ES处理, 这里应该首先生成ES分区配置，供其他模块使用
def initFolder(outdir, appinfoRoot):
    retval = defaultdict(list)
    hardwares1 = [application.attrib('Hardware') for application in appinfoRoot.selectall('/AppInfo/Application')]
    highSpeedPorts = appinfoRoot.selectall('.//A664Message/HFQueuingPort') + appinfoRoot.selectall('.//A664Message/HFSamplingPort') \
                     + appinfoRoot.selectall('.//A664Message/A653QueuingPort') + appinfoRoot.selectall('.//A664Message/A653SamplingPort')
    hardwares2 = [highSpeedPort.attrib('Hardware') for highSpeedPort in highSpeedPorts]
    # for
    for hardware in set(hardwares1).union(set(hardwares2)):
        hardwareBaseFolder = "ACS" if hardware in switchList else hardware
        hardwareFolder = os.path.join(outdir, hardwareBaseFolder)
        try:
            os.mkdir(hardwareFolder)
        except FileExistsError:
            logger.info("{} is already exist".format(hardwareFolder))
        if hardware in switchList:
            xmlroot = etree.Element("SwitchEndSystemConfiguration")
            filepath = os.path.join(hardwareFolder, "SwitchESConfig_" + hardware + ".xml")
            retval[hardware].append((xmlroot, filepath))
        elif hardware in gpmList:
            esxmlroot = etree.Element("CfgFileGlobal")
            modulexmlroot = generateModuleRoot()
            esfilepath = os.path.join(hardwareFolder, "ES.xml")
            modulefilepath = os.path.join(hardwareFolder, "module.xml")
            retval[hardware].append((esxmlroot, esfilepath, modulexmlroot, modulefilepath))
        else:
            xmlroot = etree.Element("CfgFileGlobal")
            filepath = os.path.join(hardwareFolder, "ES.xml")
            retval[hardware].append((xmlroot, filepath))
    return retval


def buildInfo(appinfoRoot, vlroot):
    txGlobalMap: Dict[str, List[Tuple[x3, x3]]] = defaultdict(list)
    rxGlobalMap: Dict[str, List[Tuple[x3, x3]]] = defaultdict(list)
    txGlobalGuidMap: Dict[str, List[Tuple[x3, x3]]] = defaultdict(list)
    rxGlobalGuidMap: Dict[str, List[Tuple[x3, x3]]] = defaultdict(list)
    guidPorts: Dict[str, List[Tuple[x3, x3]]] = defaultdict()
    txhighSpeedPorts = {port.attrib("Guid"):port for port in appinfoRoot.selectall('/AppInfo/Application/HFQueuingPort') + appinfoRoot.selectall('/AppInfo/Application/HFSamplingPort') \
                     + appinfoRoot.selectall('/AppInfo/Application/A653QueuingPort') + appinfoRoot.selectall('/AppInfo/Application/A653SamplingPort')}

    rxhighSpeedPorts = {port.attrib("Guid"):port for port in appinfoRoot.selectall('.//A664Message/HFQueuingPort') + appinfoRoot.selectall('.//A664Message/HFSamplingPort') \
                       + appinfoRoot.selectall('.//A664Message/A653QueuingPort') + appinfoRoot.selectall('.//A664Message/A653SamplingPort')}

    for txportref in vlroot.selectall(".//ComPortTx/Port_Ref"):
        txport = txhighSpeedPorts.get(txportref.attrib("Guid"))
        if not txport:
            logger.error("cannot find txport!!")
            continue
        txGlobalMap[txport.parent().attrib("Hardware")].append((txportref, txport))
        txGlobalGuidMap[txport.attrib("Guid")].append((txportref, txport))

    for rxportref in vlroot.selectall(".//ComPortRx/Port_Ref"):
        rxport = rxhighSpeedPorts.get(rxportref.attrib("Guid"))
        if not rxport:
            logger.error("cannot find rxport!!")
            continue
        rxGlobalMap[rxport.attrib("Hardware")].append((rxportref, rxport))
        rxGlobalGuidMap[rxport.attrib("Guid")].append((rxportref, rxport))

    guidPorts.update(rxGlobalGuidMap)
    guidPorts.update(txGlobalGuidMap)
    return (txGlobalMap, rxGlobalMap, guidPorts)


def buildPartitionInfo(appinfoRoot):
    partitionInfo: Dict[str, List[x3]] = defaultdict(list)
    for application in appinfoRoot.selectall(".//Application"):
        partitionInfo[application.attrib("Hardware")].append(application)
    for port in appinfoRoot.selectall('.//A664Message/HFQueuingPort') + appinfoRoot.selectall('.//A664Message/HFSamplingPort') \
                + appinfoRoot.selectall('.//A664Message/A653QueuingPort') + appinfoRoot.selectall('.//A664Message/A653SamplingPort'):
        partitionInfo[port.attrib("Hardware")].append(port)
    return partitionInfo



def buildEndsystemCfg(txGlobalMap, rxGlobalMap, rootMap, guidPorts, partitionInfo, vlroot, toporoot):
    gpmlocationid = 1
    for hardware in set(chain(txGlobalMap.keys(), rxGlobalMap.keys())):
        if hardware in switchList:
            continue
        if not rootMap.get(hardware):
            logger.error("initFolder error, missing {}".format(hardware))
        sendInfo = txGlobalMap.get(hardware) or []
        recvInfo = rxGlobalMap.get(hardware) or []
        if hardware in gpmList:
            esbuilder = ESBuilder(rootMap[hardware][0][0], rootMap[hardware][0][1], partitionInfo.get(hardware), guidPorts, hardware, sendInfo, recvInfo, vlroot, toporoot, str(gpmlocationid))
            gpmlocationid = gpmlocationid + 1
        else:
            if 0 == len(sendInfo) and 0 == len(recvInfo):
                continue
            esbuilder = ESBuilder(rootMap[hardware][0][0], rootMap[hardware][0][1], partitionInfo.get(hardware), guidPorts, hardware, sendInfo, recvInfo, vlroot, toporoot)
        esbuilder.buildAll()
    # !for


def buildModuleCfg(txGlobalMap, rxGlobalMap, rootMap, partitionInfo, scheduleRoot, tpfiles):
    for hardware in set(chain(txGlobalMap.keys(), rxGlobalMap.keys())):
        if not rootMap.get(hardware):
            logger.error("initFolder error, missing {}".format(hardware))
        if hardware not in gpmList:
            continue
        sendInfo = txGlobalMap.get(hardware) or []
        recvInfo = rxGlobalMap.get(hardware) or []
        applications = [partition for partition in partitionInfo[hardware] if partition.tag == "Application"]
        gpmbuilder = GpmBuilder(rootMap.get(hardware)[0][2], rootMap.get(hardware)[0][3], scheduleRoot, sendInfo, recvInfo, applications, hardware, tpfiles)
        gpmbuilder.buildAll()


def buildSwitchCfg(rootMap, txGlobalMap, rxGlobalMap, partitionInfo, guidPorts, toporoot):
    for hardware in set(chain(txGlobalMap.keys(), rxGlobalMap.keys())):
        if not rootMap.get(hardware):
            logger.error("initFolder error, missing {}".format(hardware))
        if hardware not in switchList:
            continue
        sendInfo = txGlobalMap.get(hardware) or []
        recvInfo = rxGlobalMap.get(hardware) or []
        switchbuilder = SwitchBuilder(rootMap[hardware][0][0], rootMap[hardware][0][1], partitionInfo.get(hardware), guidPorts, hardware, sendInfo, recvInfo, toporoot)
        switchbuilder.buildAll()
    # !for

def buildGpmAppCfg(rootMap, txGlobalMap, rxGlobalMap, partitionInfo):
    for hardware in set(chain(txGlobalMap.keys(), rxGlobalMap.keys())):
        if not rootMap.get(hardware):
            logger.error("initFolder error, missing {}".format(hardware))
        if hardware not in gpmList:
            continue
        sendInfo = txGlobalMap.get(hardware) or []
        recvInfo = rxGlobalMap.get(hardware) or []
        applications = [partition for partition in partitionInfo[hardware] if partition.tag == "Application"]
        for appname, applications in groupby(applications, key=lambda x: x.attrib("Name")):
            filepath = os.path.join(os.path.dirname(rootMap.get(hardware)[0][1]), appname + ".xml")
            def filterApp(x):
                if x[1].parent().tag == "Application" and x[1].parent().attrib("Name") == appname:
                    return True
                elif x[1].parent().tag != "Application" and x[1].attrib("PartitionName") == appname:
                    return True
                else:
                    return False
            sends = list(filter(filterApp, sendInfo))
            recvs = list(filter(filterApp, recvInfo))
            appBuilder = GpmApplicationBuilder(filepath, hardware, sends, recvs, list(applications)[0])
            appBuilder.buildAll()


def buildScheduleRoot(icdFolder):
    xmlList = glob.glob("{}/**/CCR_**.xml".format(icdFolder), recursive=True)
    scheduleRoot = etree.Element("GPMSchedule")
    for xmlpath in xmlList:
        root = x3(xml2tree(xmlpath).getroot())
        for gpm in root.selectall(".//GPM"):
            gpm._elem.attrib["Name"] = root.attrib("Name") + "." + gpm.attrib("Name")
        scheduleRoot.append(root._elem)
    # !for
    return scheduleRoot


def addressWraper(appinfoRoot, toporoot):
    from addressWraper import buildPartition, writeBackPartition, writeBackIpaddress, writeBackMacaddress
    partitionInfo = buildPartition(appinfoRoot, gpmList)
    hwapps, hwports = writeBackPartition(appinfoRoot, partitionInfo)
    writeBackIpaddress(hwapps, hwports, toporoot)
    writeBackMacaddress(toporoot)


def buildDeviceList(toporoot):
    global switchList, gpmList
    for endsystem in toporoot.selectall(".//EndSystem"):
        if endsystem.attrib("HwType") == "GPM":
            gpmList.append(endsystem.attrib("Name"))
        elif endsystem.attrib("HwType") == "ACS" or endsystem.attrib("HwType") == "ARS":
            switchList.append(endsystem.attrib("Name"))
        else:
            pass
    # !for




if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description="ES generate - build on 2019-05-20 10:21:29 - last version  c1a8a14a8f")
    parser.add_argument("-a", "--APPINFO_PATH",  help="file path of appinfo.xml")
    parser.add_argument("-t", "--TOPO_PATH", help="file path of topoinfo.xml")
    parser.add_argument("-s", "--SCHEDULE_PATH", help="file path of schedule.xml")
    parser.add_argument("-i", "--ICD_FOLDER", help="folder path of ICD")
    parser.add_argument("-v", "--VIRTUALLINK_PATH", required=True, help="file path of virtualLinks.xml")
    parser.add_argument("-o", "--OUTPUT_DIR", required=True, help="config output dir")
    parser.add_argument("-x", "--TEMPLATE_PATH_P2020careri", help="P2020careri.xml")
    parser.add_argument("-y", "--TEMPLATE_PATH_pos", help="pos.xml")
    parser.add_argument("-z", "--TEMPLATE_PATH_posAPI", help="pos-api.xml")
    parser.add_argument("-w", "--WRITEBACK", help="write back to icd optional")

    args = parser.parse_args()

    inputType = -1

    if args.ICD_FOLDER:
        if not os.path.isdir(args.ICD_FOLDER):
            print("icd is not valid! \nuse -h for help")
            exit(-1)
        inputType = ICD
    elif args.APPINFO_PATH and args.TOPO_PATH and args.SCHEDULE_PATH:
        if not os.path.isfile(args.APPINFO_PATH):
            print("appinfo.xml is not valid! \nuse -h for help")
            exit(-1)
        if not os.path.isfile(args.SCHEDULE_PATH):
            print("schedule.xml is not valid! \nuse -h for help")
            exit(-1)
        if not os.path.isfile(args.TOPO_PATH):
            print("topoinfo.xml is not valid! \nuse -h for help")
            exit(-1)
        inputType = INTERMEDIATR_FILES
    else:
        print("args error, must indice icdfolder or intermediate files")
        exit(-1)

    if not os.path.isfile(args.VIRTUALLINK_PATH):
        print("virtualLinks.xml is not valid! \nuse -h for help")
        exit(-1)

    if not os.path.isdir(args.OUTPUT_DIR):
        try:
            os.mkdir(args.OUTPUT_DIR)
        except FileNotFoundError:
            print("outputDir is not valid! \nuse -h for help")
            exit(-1)

    posFileExist = True

    if not os.path.isfile(args.TEMPLATE_PATH_P2020careri):
        print("P2020careri.xml is not Exist! \nuse -h for help")
        posFileExist = False

    if not os.path.isfile(args.TEMPLATE_PATH_pos):
        print("pos.xml is not Exist! \nuse -h for help")
        posFileExist = False

    if not os.path.isfile(args.TEMPLATE_PATH_posAPI):
        print("pos-api.xml is not Exist! \nuse -h for help")
        posFileExist = False

    if posFileExist == True:
        tpfiles = [args.TEMPLATE_PATH_P2020careri, args.TEMPLATE_PATH_pos, args.TEMPLATE_PATH_posAPI]
    else:
        tpfiles = None

    if inputType == ICD:
        from ConverICD import appinfo
        from ConverICD import neteworktopo
        appinfoRoot = x3(appinfo.buld_appinfo(args.ICD_FOLDER))
        toporoot = x3(neteworktopo.buid_networktopo(args.ICD_FOLDER))
        addressWraper(appinfoRoot, toporoot)
        scheduleRoot = x3(buildScheduleRoot(args.ICD_FOLDER))
    elif inputType == INTERMEDIATR_FILES:
        appinfoRoot = x3(xml2tree(args.APPINFO_PATH).getroot())
        scheduleRoot = x3(xml2tree(args.SCHEDULE_PATH).getroot())
        toporoot = x3(xml2tree(args.TOPO_PATH).getroot())
    else:
        logger.error("it is impossible here!!")

    buildDeviceList(toporoot)
    vlroot = x3(xml2tree(args.VIRTUALLINK_PATH).getroot())
    rootMap = initFolder(args.OUTPUT_DIR, appinfoRoot)
    txGlobalMap, rxGlobalMap, guidPorts = buildInfo(appinfoRoot, vlroot)
    partitionInfo = buildPartitionInfo(appinfoRoot)
    buildEndsystemCfg(txGlobalMap, rxGlobalMap, rootMap, guidPorts, partitionInfo, vlroot, toporoot)
    buildSwitchCfg(rootMap, txGlobalMap, rxGlobalMap, partitionInfo, guidPorts, toporoot)
    buildModuleCfg(txGlobalMap, rxGlobalMap, rootMap, partitionInfo, scheduleRoot, tpfiles)
    buildGpmAppCfg(rootMap, txGlobalMap, rxGlobalMap, partitionInfo)

    if args.WRITEBACK:
        from writeICD import buildAddressInfo, readIpAddress, readMacAddress, writeBackAddress, writeBackVL
        ipicdinfo, switchMacInfo, esMacInfo, filetable = buildAddressInfo(args.ICD_FOLDER)
        ips = readIpAddress(appinfoRoot)
        macs = readMacAddress(toporoot)
        writeBackAddress(ipicdinfo, switchMacInfo, esMacInfo, filetable, ips, macs)
        # writeBackVL(args.ICD_FOLDER, args.VIRTUALLINK_PATH)