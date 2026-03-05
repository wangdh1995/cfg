import argparse
import os
import glob
from x3 import x3, xml2tree, xml2file
from typing import Dict
from collections import defaultdict
from urllib.parse import urlparse
from urllib.request import url2pathname
import RGW_
from RGW_.refill import Refill
# RGW回写ip地址


def writeBackAddress(ipicdinfo, switchMacInfo, esMacInfo, filetable, ips, macs):
    for hardware, info in ipicdinfo.items():
        for name, handle in info.items():
            if not ips.get(hardware):
                continue
            if not ips[hardware].get(name):
                continue
            handle._elem.attrib["IpAddress"] = ips[hardware][name]
            # !if
        # !for
    # !for
    for hardware, handle in switchMacInfo.items():
        if not macs.get(hardware):
            continue
        handle._elem.attrib["MACAddress"] = macs[hardware]["INTERNAL"]
        # !if
    # !for
    for hardware, info in esMacInfo.items():
        for hardwareport, handle in info.items():
            if not macs.get(hardware):
                continue
            handle._elem.attrib["MACAddress"] = macs[hardware][hardwareport]
            # !if
        # !for
    # !for
    for file, root in filetable.items():
        xml2file(root, url2pathname(urlparse(file).path))
    # !for


def buildAddressInfo(icdFolder):
    ipicdinfo = defaultdict(dict)
    xmlList = glob.glob("{}/**/*.xml".format(icdFolder), recursive=True)
    ipRelatedTags = ["A653ApplicationComponent", "RIUApplication", "SwitchApplication", "HostedFunction", "RemoteGateway"]
    macRelatedTags = ["RIU", "CCR", "ARS", "LRU"]
    switchMacInfo = dict()
    esMacInfo = defaultdict(dict)
    applications = []
    filetable = dict()
    for xmlfile in xmlList:
        root = x3(xml2tree(xmlfile).getroot())
        if root.tag in ipRelatedTags:
            filetable[root._elem.base] = root._elem
            applications.append(root)
    for application in applications:
        if application is None:
            continue
        ipicdinfo[application.attrib("Hardware")][application.attrib("Name")] = application
    for xmlfile in xmlList:
        root = x3(xml2tree(xmlfile).getroot())
        if root.tag not in macRelatedTags:
            continue
        filetable[root._elem.base] = root._elem
        if root.tag == "RIU":
            ports = root.selectall(".//AesPhysPort")
            for port in ports:
                esMacInfo[port.getroot().attrib("Name")][port.attrib("Name")] = port
            # !for
        if root.tag == "LRU":
            ports = root.selectall(".//AesPhysPort")
            for port in ports:
                esMacInfo[port.getroot().attrib("Name")][port.attrib("Name")] = port
            # !for
        if root.tag == "CCR":
            for port in root.selectall(".//GPM/AesPhysPort"):
                esMacInfo[port.getroot().attrib("Name") + "." + port.parent().attrib("Name")][port.attrib("Name")] = port
            # !for
            for port in root.selectall(".//ACS"):
                switchMacInfo[port.parent().attrib("Name") + "." + port.attrib("Name")] = port
            # !for
        if root.tag == "ARS":
            switchMacInfo[root.attrib("Name")] = root
        # !if
    # !for
    return [ipicdinfo, switchMacInfo, esMacInfo, filetable]


def readIpAddress(appinfoRoot):
    ips: Dict[str, Dict[str, str]] = defaultdict(dict)
    applications = appinfoRoot.selectall(".//Application")
    afdxPorts = appinfoRoot.selectall(".//A664Message/HFQueuingPort") + appinfoRoot.selectall(".//A664Message/HFSamplingPort") + appinfoRoot.selectall(".//A664Message/A653SamplingPort") + appinfoRoot.selectall(".//A664Message/A653QueuingPort")
    for elem in applications:
        ips[elem.attrib("Hardware")][elem.attrib("Name")] = elem.attrib("IpAddress")
    for elem in afdxPorts:
        ips[elem.attrib("Hardware")][elem.attrib("PartitionName")] = elem.attrib("IpAddress")
    return ips


def readMacAddress(topoinfoRoot):
    macs: Dict[str, Dict[str, str]] = defaultdict(dict)
    for elem in topoinfoRoot.selectall(".//AesPhysPorts/AesPhysPort"):
        macs[elem.parent().parent().attrib("Name")][elem.attrib("Name")] = elem.attrib("MACAddress")
        # !for
    return macs


def writeBackVL(icdFolder, vlpath):
    xmlList = glob.glob("{}/**/*.xml".format(icdFolder), recursive=True)
    vlinfo = {txportRef.attrib("Guid"): txportRef for txportRef in x3(xml2tree(vlpath).getroot()).selectall(".//ComPortTx/Port_Ref")}
    filetable = dict()
    for xmlfile in xmlList:
        root = x3(xml2tree(xmlfile).getroot())
        ports = root.selectall(".//HFQueuingPort") + root.selectall(".//HFSamplingPort") + root.selectall(".//A653SamplingPort") + root.selectall(".//A653QueuingPort")
        messageElems = (port.select(".//A664Message") for port in ports)
        for messageElem in messageElems:
            if not messageElem:
                continue
            txportRef = vlinfo.get(messageElem.parent().attrib("Guid"))
            if not txportRef:
                continue
            messageElem._elem.attrib["VLID"] = txportRef.parent().parent().attrib("ID")
            messageElem._elem.attrib["SubVLID"] = txportRef.parent().attrib("SubVLID")
            filetable[messageElem.getroot()._elem.base] = messageElem.getroot()
    for filepath, root in filetable.items():
        xml2file(root._elem, url2pathname(urlparse(filepath).path))



if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="writeBackICD - build on 2019-05-27 10:52:47 - last version  c1a8a14a8f")
    parser.add_argument("-a", "--APPINFO_PATH", required=True, help="file path of appinfo.xml")
    parser.add_argument("-i", "--ICD_DIR", required=True, help="ICD PATH")
    parser.add_argument("-r", "--RGW_DIR", required=True, help=" RGW DIR")
    parser.add_argument("-t", "--TOPOINFO_PATH", required=True, help="file path of topoinfo.xml")
    parser.add_argument("-v", "--VL_PATH", required=True, help="file path of VirtualLinks.xml")

    args = parser.parse_args()

    if not os.path.isfile(args.APPINFO_PATH):
        print("appinfo.xml is not valid! \nuse -h for help")
        exit(-1)

    if not os.path.isdir(args.ICD_DIR):
        print("virtuallinks.xml is not valid! \nuse -h for help")
        exit(-1)
    
    if not os.path.isdir(args.RGW_DIR):
        print("RGW DIR is not valid! \nuse -h for help")
        exit(-1)

    if not os.path.isfile(args.TOPOINFO_PATH):
        print("topoinfo.xml is not valid! \nuse -h for help")
        exit(-1)

    if not os.path.isfile(args.VL_PATH):
        print("topoinfo.xml is not valid! \nuse -h for help")
        exit(-1)

    icdDir = args.ICD_DIR
    appinfoPath = args.APPINFO_PATH
    topoinfoPath = args.TOPOINFO_PATH
    vlpath = args.VL_PATH

    appinfoRoot =  x3(xml2tree(appinfoPath).getroot())
    topoinfoRoot = x3(xml2tree(topoinfoPath).getroot())

    ipicdinfo, switchMacInfo, esMacInfo, filetable = buildAddressInfo(args.ICD_DIR)
    ips = readIpAddress(appinfoRoot)
    macs = readMacAddress(topoinfoRoot)
    writeBackAddress(ipicdinfo, switchMacInfo, esMacInfo, filetable, ips, macs)
    # writeBackVL(icdDir, vlpath)
    refill = Refill(args.APPINFO_PATH, topoinfoRoot,args.RGW_DIR, args.VL_PATH,args.ICD_DIR)
    refill.refill_icd()
    refill.refill_rgw()
