from x3 import x3, xml2file, xml2tree
import argparse
import os
from urllib.parse import urlparse
from urllib.request import url2pathname
from itertools import groupby
import RGW_
from RGW_.refill import Refill
from collections import defaultdict

def init(appinfoPath):
    retval = dict()
    root = x3(xml2tree(appinfoPath).getroot())
    for port in root.selectall(".//Application/HFQueuingPort") + root.selectall(".//Application/HFSamplingPort") + root.selectall(".//Application/A653SamplingPort") + root.selectall(".//Application/A653QueuingPort"):
        retval[port.attrib("Guid")] = port.parent().attrib("Hardware")
    # !for
    for port in root.selectall(".//A664Message/HFQueuingPort") + root.selectall(".//A664Message/HFSamplingPort") + root.selectall(".//A664Message/A653SamplingPort") + root.selectall(".//A664Message/A653QueuingPort"):
        retval[port.attrib("Guid")] = port.attrib("Hardware")
    # !for
    return retval


def getHardwareName(guid, globalinfo):
    return globalinfo.get(guid)


def getComporttx(virtuallink, guid):
    for comporttx in virtuallink.selectall(".//ComPortTx"):
        if guid == comporttx.attrib("Guid"):
            return comporttx
    # !for
    return None


def writeback(vlpath, globalinfo, outpath):
    root = x3(xml2tree(vlpath).getroot())
    txPortStartId = 65533
    rxPortStartId = 55532
    rxUdpStartID = 40000
    txUdpStartID = 30720

    for comportTx in root.selectall(".//ComPortTx"):
        txPortStartId = txPortStartId - 1
        comportTx._elem.attrib["ID"] = str(txPortStartId)

    for comportRx in root.selectall(".//ComPortRx"):
        rxPortStartId = rxPortStartId - 1
        comportRx._elem.attrib["ID"] = str(rxPortStartId)

    for virtuallink in root.selectall(".//VirtualLink"):
        group = defaultdict(list)
        for comportrx in virtuallink.selectall(".//ComPortRx"):
            comportrx_txportref_guid = comportrx.select(".//TxPort_Ref").attrib("Guid")
            corresponding_comporttx = getComporttx(virtuallink, comportrx_txportref_guid)
            if not corresponding_comporttx:
                raise Exception("Error in VL, can't find corresponding comporttx!")
            group[corresponding_comporttx].append(comportrx)

        for comporttx, comportrxs in group.items():
            rx_hardwares = []
            for comportrx in comportrxs:
                if "QUEUING" == comportrx.attrib("Mode"):
                    comportrx_port_ref = comportrx.select(".//Port_Ref")
                    hardware = getHardwareName(comportrx_port_ref.attrib("Guid"), globalinfo)
                    if not hardware:
                        raise Exception("can't find corresponding port in appinfo")
                    if hardware in rx_hardwares:
                        rxUdpStartID = rxUdpStartID + 1
                    else:
                        rx_hardwares.append(hardware)
                    comportrx._elem.attrib['UdpDstId'] = str(rxUdpStartID)
                elif "SAMPLING" == comportrx.attrib("Mode"):
                    for comportrx_port_ref in comportrx.selectall(".//Port_Ref"):
                        hardware = getHardwareName(comportrx_port_ref.attrib("Guid"), globalinfo)
                        if not hardware:
                            raise Exception("can't find corresponding port in appinfo")
                        if hardware in rx_hardwares:
                            rxUdpStartID = rxUdpStartID + 1
                            break
                        else:
                            rx_hardwares.append(hardware)
                    # !for
                    comportrx._elem.attrib['UdpDstId'] = str(rxUdpStartID)
                else:
                    raise Exception("Error in VL")
                # !if
            rxUdpStartID = rxUdpStartID + 1

    comportTxs = sorted(root.selectall(".//ComPortTx"), key=lambda x: globalinfo[x.select(".//Port_Ref").attrib("Guid")])
    for key, txports in groupby(comportTxs, lambda x: globalinfo[x.select(".//Port_Ref").attrib("Guid")]):
        for index, txport in enumerate(txports):
            txport._elem.attrib["UdpSrcId"] = str(txUdpStartID + index)
        # !for
    # !for
    xml2file(root._elem, outpath)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description="ES generate - build on 2019-05-17 09:33:38 - last version  c1a8a14a8f")
    parser.add_argument("-a", "--APPINFO_PATH", required=True,  help="file path of appinfo.xml")
    parser.add_argument("-v", "--VIRTUALLINK_PATH", required=True, help="file path of virtualLinks.xml")
    parser.add_argument("-t", "--TOPOINFO_PATH", required=True, help="file path of topoinfo.xml")

    args = parser.parse_args()

    if not os.path.isfile(args.APPINFO_PATH):
        print("appinfo.xml is not valid! \nuse -h for help")
        exit(-1)

    if not os.path.isfile(args.VIRTUALLINK_PATH):
        print("virtuallinks.xml is not valid! \nuse -h for help")
        exit(-1)

    if not os.path.isfile(args.TOPOINFO_PATH):
        print("topoinfo.xml is not valid! \nuse -h for help")
        exit(-1)


    globalinfo = init(args.APPINFO_PATH)
    writeback(args.VIRTUALLINK_PATH, globalinfo, args.VIRTUALLINK_PATH)

    topo_root: x3 = x3(xml2tree(args.TOPOINFO_PATH).getroot())

    refill = Refill(args.APPINFO_PATH,topo_root,"",args.VIRTUALLINK_PATH,"")
    refill.refill_appinfo()