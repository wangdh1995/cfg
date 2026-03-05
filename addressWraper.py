from x3 import x3, xml2file, xml2tree
import argparse
import os
from urllib.parse import urlparse
from urllib.request import url2pathname
from collections import defaultdict
from estools.log import logger

ACS_EPOS_dict = {
    "ACS1": "42",
    "ACS2": "138",
    "NSU1": "33",
    "NSU2": "66",
    "NSU3": "99",
    "NSU4": "132"
    }

def build(appinfoPath, topoinfoPath):
    appinfoXmlroot = x3(xml2tree(appinfoPath).getroot())
    topoinfoXmlroot = x3(xml2tree(topoinfoPath).getroot())
    applicationElems = appinfoXmlroot.selectall('.//Application')
    endsystemElems = topoinfoXmlroot.selectall('.//EndSystems/EndSystem')
    hardware_applications_table = dict()
    for elem in applicationElems:
        if not hardware_applications_table.get(elem.attrib('Hardware')):
            hardware_applications_table[elem.attrib('Hardware')] = [elem]
        else:
            hardware_applications_table[elem.attrib('Hardware')].append(elem)
        # !if
    # !for
    application_es_table = [(appElem, endsystemElem) for appElem in applicationElems for endsystemElem in endsystemElems if appElem.attrib('Hardware') == endsystemElem.attrib('Name')]
    return (hardware_applications_table, application_es_table, appinfoXmlroot, topoinfoXmlroot)


def buildGpmList(topoinfoXmlroot):
    GpmList = [endsystem.attrib("Name") for endsystem in topoinfoXmlroot.selectall(".//EndSystem") if "GPM" == endsystem.attrib("HwType")]
    return GpmList


def writeBackPartitionID(hardware_applications_table):
    for hardware, applications in hardware_applications_table.items():
        if 1 == len(applications):
            applications[0]._elem.set("PartitionId", "0")
        elif len(applications) > 1 and -1 != hardware.find('GPM'):
            for application in applications:
                application._elem.set("PartitionId", str(applications.index(application) + 1))
            # !for
        elif len(applications) > 1 and -1 != hardware.find('RDIU'):
            for application in applications:
                application._elem.set("PartitionId", str(applications.index(application)))
            # !for
        else:
            print('applications length error!')
        # !if
    # !for


def writeBackMacaddress(topoinfoXmlroot):
    i = 100
    for aesport in topoinfoXmlroot.selectall('.//EndSystem/AesPhysPorts/AesPhysPort'):
        endsystem = aesport.parent().parent()
        ata, epos = getAtaEpos(endsystem)
        
        if endsystem.attrib("HwType") in ["ACS", "ARS"]:
            root = endsystem.getroot()
            switchnodes = [switch for switch in root.selectall(".//Switches/Switch") if switch.attrib("Name") == endsystem.attrib("Name")]
            
            if 0 == len(switchnodes):
                logger.error("error in {0}, can't find corresponding switch, endsystem is {1}".format("topoinfo.xml", endsystem.attrib("Name")))
                raise Exception("")
            if len(switchnodes) > 1:
                logger.error("error in {0}, find more than one switch, endsystem is {1}".format("topoinfo.xml", endsystem.attrib("Name")))
                raise Exception("")
            switchnode = switchnodes[0]
            
            if switchnode.attrib('Network') == 'A':
                net = '20'
            elif switchnode.attrib('Network') == 'B':
                net = '40'
            else:
                raise Exception("Network is {}, illegal".format(switchnode.attrib('Network')))           
            
            if epos == '-1' or epos is None:
                if switchnode.attrib('Name') in ACS_EPOS_dict:
                    epos = ACS_EPOS_dict[switchnode.attrib('Name')]
                    endsystem._elem.set("EquipmentPosition", epos)
                else:
                    raise Exception("Switch Name should be ACS1~2 or NSU1~4!")
        else:
            if(aesport.attrib('Network') == 'A'):
                net = '20'
                i = i + 1
            else:
                net = '40'
            if epos == '-1' or epos is None:
                epos = i
                endsystem._elem.set("EquipmentPosition", str(epos))
        macaddress = '2.0.0.{:X}.{:X}.{}'.format(int(ata), int(epos), net)
        aesport._elem.set('MACAddress', macaddress)
    # !for


def writeBackFile(appinfoXmlroot, topoinfoXmlroot):
    a664msgs = appinfoXmlroot.selectall(".//A664Message")       # glzhu add, 2020-11-24, delete Tx Port when Rx Port is empty
    for msg in a664msgs:
        ports = msg.selectall("HFQueuingPort") + msg.selectall("HFSamplingPort") + \
                msg.selectall("A653SamplingPort") + msg.selectall("A653QueuingPort")
        if len(ports) == 0:
            print("delete Tx Port " + msg.parent().attrib("Name"))
            msg.parent().remove()
    
    xml2file(appinfoXmlroot._elem, url2pathname(urlparse(appinfoXmlroot._elem.base).path))
    xml2file(topoinfoXmlroot._elem, url2pathname(urlparse(topoinfoXmlroot._elem.base).path))


def buildPartition(appinfoXmlroot):
    partitionInfo = defaultdict(dict)
    for application in appinfoXmlroot.selectall(".//Application"):
        if partitionInfo[application.attrib("Hardware")].get(application.attrib("Name")) is not None:
            logger.error("Application duplicate!")
            continue
        # if application.attrib("Hardware") in gpmList:
        partitionInfo[application.attrib("Hardware")][application.attrib("Name")] = len(partitionInfo[application.attrib("Hardware")]) + 1
        # else:
            # partitionInfo[application.attrib("Hardware")][application.attrib("Name")] = len(partitionInfo[application.attrib("Hardware")])
        # !if
    for port in appinfoXmlroot.selectall(".//A664Message/HFQueuingPort") + appinfoXmlroot.selectall(".//A664Message/HFSamplingPort") + \
                appinfoXmlroot.selectall(".//A664Message/A653SamplingPort") + appinfoXmlroot.selectall(".//A664Message/A653QueuingPort"):
        if partitionInfo[port.attrib("Hardware")].get(port.attrib("PartitionName")) is not None:
            continue
        # if port.attrib("Hardware") in gpmList:
        partitionInfo[port.attrib("Hardware")][port.attrib("PartitionName")] = len(partitionInfo[port.attrib("Hardware")]) + 1
        # else:
            # partitionInfo[port.attrib("Hardware")][port.attrib("PartitionName")] = len(partitionInfo[port.attrib("Hardware")])
        # !if
    return partitionInfo


def writeBackPartition(appinfoXmlroot, partitionInfo):
    hwapps = defaultdict(list)
    hwports = defaultdict(list)
    list(hwapps[application.attrib("Hardware")].append(application) for application in appinfoXmlroot.selectall(".//Application"))
    ports = appinfoXmlroot.selectall(".//A664Message/HFQueuingPort") + appinfoXmlroot.selectall(".//A664Message/HFSamplingPort") + \
            appinfoXmlroot.selectall(".//A664Message/A653SamplingPort") + appinfoXmlroot.selectall(".//A664Message/A653QueuingPort")
    list(hwports[port.attrib("Hardware")].append(port) for port in ports)
    for hw, partitiontable in partitionInfo.items():
        if hwapps.get(hw):
            for application in hwapps.get(hw):
                application._elem.set("PartitionId", str(partitiontable[application.attrib("Name")]))
            # !for
        # !if
        if hwports.get(hw):
            for appport in hwports.get(hw):
                appport._elem.set("PartitionId", str(partitiontable[appport.attrib("PartitionName")]))
            # !for
        # !if
    # !for
    return (hwapps, hwports)


def getEndsystem(hardware, topoinfoXmlroot):
    endsystems = [endsystem for endsystem in topoinfoXmlroot.selectall(".//EndSystem") if endsystem.attrib("Name") == hardware]
    if 0 == len(endsystems):
        logger.error("Can't get {0} in topoinfo.xml".format(hardware))
        return None
    if len(endsystems) > 1:
        logger.error("find more than one endsystem {0} in topoinfo.xml".format(hardware))
    return endsystems[0]

def getSwitch(hardware, topoinfoXmlroot):
    switches = [switch for switch in topoinfoXmlroot.selectall(".//Switches/Switch") if switch.attrib("Name") == hardware]
    if 0 == len(switches):
        return None
    if len(switches) > 1:
        logger.error("find more than one endsystem {0} in topoinfo.xml".format(hardware))
    return switches[0]

# glzhu add, 2020-4-2, reset Networks if it is not constant with SW-ES
def setNetworks(elem:x3, net:str):
    print("Networks should be {0}! {1}".format(net, elem.attrib("Guid")))
    elem._elem.set("Networks", net)

def getAtaEpos(endsystem:x3):
    ata = endsystem.attrib('ATA')
    if ata == "-1" or ata is None:
        ata = 1
    else:
        ata = ata[0:2]
    epos = endsystem.attrib('EquipmentPosition')

    return (ata, epos)

def writeBackIpaddress(hwapps, hwports, topoinfoXmlroot):
    i = 34
    # appIPDict = dict()
    for hw, applications in hwapps.items():
        endsystem = getEndsystem(hw, topoinfoXmlroot)
        if endsystem is None:
            print(hw + " Not Exist![App]")
            for app in applications:        # glzhu add, 2020-11-24, delete App when Hw not in topo
                print("delete App " + app.attrib("Name"))
                app.remove()
            continue
        if i in [33, 42, 66, 99 ,132, 138]:
            i = i + 1
        
        ata, epos = getAtaEpos(endsystem)
        
        for app in applications:
            partitionid = app.attrib("PartitionId")            
            switch = getSwitch(hw, topoinfoXmlroot)
            if switch:
                a664msgs = app.selectall(".//A664Message")
                for a664msg in a664msgs:
                    if switch.attrib("Name") in ["ACS1", "NSU1", "NSU3"] and a664msg.parent().attrib("Networks") != "A":
                        setNetworks(a664msg.parent(), "A")
                    if switch.attrib("Name") in ["ACS2", "NSU2", "NSU4"] and a664msg.parent().attrib("Networks") != "B":
                        setNetworks(a664msg.parent(), "B")

                if 1 != len(applications):
                    logger.info("switch has more than one partition. only write one in topoinfo.xml!")
                
                if switch._elem.get('Name') in ACS_EPOS_dict:
                    epos = ACS_EPOS_dict[switch._elem.get('Name')]
                    
                ipaddress = "10.{}.{}.{}".format(ata, epos, partitionid)
                endsystem._elem.set("EquipmentPosition", epos)
                switch._elem.set('IpAddress', ipaddress)
                i = i - 1
                
            if epos == '-1' or epos is None:
                epos = str(i)
                endsystem._elem.set("EquipmentPosition", epos)
            
            ipaddress = "10.{}.{}.{}".format(ata, epos, partitionid)
            app._elem.set('IpAddress', ipaddress)
            # appIPDict[app.attrib('Name')] = ipaddress
        i = i + 1
    for hw, ports in hwports.items():
        endsystem = getEndsystem(hw, topoinfoXmlroot)
        if endsystem is None:
            print(hw + " Not Exist![Port]")
            for port in ports:          # glzhu add, 2020-11-24, delete Rx Port when Hw not in topo
                port.remove()
                print("delete Rx Port " + port.attrib("Name"))
            continue
        
        ata, epos = getAtaEpos(endsystem)
        
        for port in ports:
            partitionid = port.attrib("PartitionId")
            ipaddress = "10.{}.{}.{}".format(ata, epos, partitionid)

            txPort = port.parent().parent()

            # glzhu add, 2020-4-21, set RxMsgSize = TxMsgSize if RxMsgSize = -1 
            if port.attrib("MessageSize") == "-1":
                port._elem.set("MessageSize", txPort.attrib("MessageSize"))
            
            if txPort.attrib("Networks") == "A" and port.attrib("Networks") != "A":
                setNetworks(port, "A")
            if txPort.attrib("Networks") == "B" and port.attrib("Networks") != "B":
                setNetworks(port, "B")
            
            switch = getSwitch(hw, topoinfoXmlroot)
            if switch:
                if switch.attrib("Name") in ["ACS1", "NSU1", "NSU3"] and port.attrib("Networks") != "A":
                    setNetworks(port, "A")
                if switch.attrib("Name") in ["ACS2", "NSU2", "NSU4"] and port.attrib("Networks") != "B":
                    setNetworks(port, "B")

                if 1 != len(ports):
                    logger.info("switch has more than one partition. only write one in topoinfo.xml!")
                # if switch._elem.get('Name') in ACS_EPOS_dict:
                #     epos = ACS_EPOS_dict[switch._elem.get('Name')]
                # ipaddress = "10.{}.{}.{}".format(1, epos, partitionid)
                switch._elem.set('IpAddress', ipaddress)

            port._elem.set('IpAddress', ipaddress)
            # port._elem.set('IpAddress', appIPDict[port.attrib('AppName')])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description="ES generate - build on 2019-05-17 09:33:38 - last version  c1a8a14a8f")
    parser.add_argument("-a", "--APPINFO_PATH", required=True,  help="file path of appinfo.xml")
    parser.add_argument("-t", "--TOPOINFO_PATH", required=True, help="file path of topoinfo.xml")

    args = parser.parse_args()

    if not os.path.isfile(args.APPINFO_PATH):
        print("appinfo.xml is not valid! \nuse -h for help")

    if not os.path.isfile(args.TOPOINFO_PATH):
        print("topoinfo.xml is not valid! \nuse -h for help")

    appinfoXmlroot = x3(xml2tree(args.APPINFO_PATH).getroot())
    topoinfoXmlroot = x3(xml2tree(args.TOPOINFO_PATH).getroot())
    # gpmList = buildGpmList(topoinfoXmlroot)
    partitionInfo = buildPartition(appinfoXmlroot)
    hwapps, hwports = writeBackPartition(appinfoXmlroot, partitionInfo)
    writeBackIpaddress(hwapps, hwports, topoinfoXmlroot)
    writeBackMacaddress(topoinfoXmlroot)
    writeBackFile(appinfoXmlroot, topoinfoXmlroot)