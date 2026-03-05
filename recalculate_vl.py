import argparse
import os
from x3 import x3, xml2file,xml2tree
from typing import Dict, List, Any
from math import ceil
from common.ngraph import NetworkGraph
from common.icdfiles import IcdReader, NetworkTopo
from common.prime import lcmm
UD = 'Undefined'

def roundto(num, base, upper=True):
    if num % base == 0:
        return num
    if upper:
        return (num // base + 1) * base
    else:
        return (num // base) * base

def SubVL_BufferSize(txport, vl_bag) -> int:
    a664message = txport.select("A664Message")
    MessagePeriod = float(txport.attrib("RefreshPeriod"))
    if MessagePeriod == 0.0:
        print("Tx RefreshPeriod is Zero! Will cause BAG calculation error, port: %s" % txport.attrib("Guid"))
        return 0
    MessageSize = int(a664message.attrib("MessageSize"))
    NumVLFragments = ceil(MessageSize / 1518)
    NumMsgCopies = ceil((NumVLFragments * vl_bag) / MessagePeriod)
    MaxMessageSize = MessageSize  # Since we only have one message in on SubVL
    QueueLengthAttr = txport.attrib("QueueLength")
    if QueueLengthAttr is None:
        QueueLength = 1
    else:
        QueueLength = int(QueueLengthAttr)
    BufferSize = NumMsgCopies * \
        (roundto(MessageSize, 8) + 16) + \
        QueueLength * roundto(MaxMessageSize, 8)
    return BufferSize


def recalculate_bag(vl_root:x3):
    for vllinks in vl_root.selectall(".//VirtualLink"):
        bag = None
        vltx_refreshperiod_list: List[int] = []
        per_msg_priod_list: List[int] = []
        per_msg_fragment_count_list: List[int] = []
        vl_MTU = int(vllinks.attrib("MTU"))
        for portref in vllinks.selectall("ComPortTx/Port_Ref"):
            txport_icd = x3(icdreader.getelem(portref.attrib("Guid")))

            # RefreshPeriod = txport_icd.attrib("RefreshPeriod",UD)
            # vltx_refreshperiod_list.append(int(float(RefreshPeriod)))
            # if bag is None:
            #     bag = float(RefreshPeriod)
            # else:
            #     bag = (bag*float(RefreshPeriod)) / (bag+float(RefreshPeriod))
        #!for

            a664message: x3 = txport_icd.select("A664Message")
            msg_priod: int = int(float(txport_icd.attrib("RefreshPeriod")))
            vltx_refreshperiod_list.append(msg_priod)
            if msg_priod == 0:
                print("Tx RefreshPeriod is Zero! Will cause BAG calculation error, port: %s" % txport_icd.attrib("Guid"))
                return 0  # BAG
            msg_fragment_count: int = ceil(
                int(a664message.attrib("MessageSize")) / (vl_MTU - 47))
            per_msg_priod_list.append(msg_priod)
            per_msg_fragment_count_list.append(msg_fragment_count)
        #!for

        # Least Common Multiple of Message Periods for messages in VL
        lcmm_msgpriod = lcmm(*per_msg_priod_list)
        # total # of frames needed to be sent in the Least Common Multiple period
        total_fragment_count: int = 0
        for i in range(len(per_msg_priod_list)):
            total_fragment_count += (lcmm_msgpriod /
                                    per_msg_priod_list[i]) * per_msg_fragment_count_list[i]
        #!for
        bag = (lcmm_msgpriod / total_fragment_count) / 1.05
        bag = (int(bag * 10) - int(bag * 10) % 5) / 10

        if bag >  128:
            bag = 128.0
        elif  bag <  0.5:
            bag = 0.5

        # bag = (int(bag * 10) - int(bag * 10) % 5) / 10

        vllinks["BAG"] = str("%.1f" % (bag))
        vllinks["AesJitter"] = str("%.2f" % (bag / 2))        
        vllinks["MaxMessagePeriod"] = str(max(vltx_refreshperiod_list))
    
    for vllinks in vl_root.selectall(".//VirtualLink"):
        comtx_subvlid_txport:Dict[str,x3] = dict()
        for ComPortTx in vllinks.selectall("ComPortTx"):
            comtx_subvlid_txport[ComPortTx.attrib("SubVLID")] = ComPortTx.select("Port_Ref")

        for SubVL in vllinks.selectall("SubVL"):
            txport = comtx_subvlid_txport[SubVL.attrib("SubVLID")]
            txport_icd = icdreader.getelem(txport.attrib("Guid"))
            SubVL["BufferSize"] = str(SubVL_BufferSize(x3(txport_icd), float(vllinks.attrib("BAG"))))

            MaxMsgSize = int(x3(txport_icd).attrib("MessageSize")) + 16
            MaxMsgSize = max(min(MaxMsgSize, 8208), 17)
            SubVL["MaxMsgSize"] = str(MaxMsgSize)

def recalculate_MTU(vl_root:x3):

    for vllinks in vl_root.selectall(".//VirtualLink"):

        MTU = 0

        queuingport_set = frozenset(['HFQueuingPort', 'A653QueuingPort'])
        samplingport_set = frozenset(['HFSamplingPort', 'A653SamplingPort'])

        samplingport_list: List[x3] = []
        queuingport_list: List[x3] = []
        txPort_Refs = vllinks.selectall("ComPortTx/Port_Ref")
        for portref in txPort_Refs:
            txport = x3(icdreader.getelem(portref.attrib("Guid")))
            if txport.tag in samplingport_set:
                samplingport_list.append(txport)
            elif txport.tag in queuingport_set:
                queuingport_list.append(txport)
            else:
                raise Exception("Type not supported!! BUG %s" % txport.tag)
        #!for

        loopback_state: int = 0  # 0- NO LOOPBACK UNICAST;
        # 1 - LOOPBACK UNICAST NOT BY SWITCHAPPICATION
        # 2 - LOOPBACK UNICAST BY SWITCHAPPICATION
        for portref in txPort_Refs:
            txport = x3(icdreader.getelem(portref.attrib("Guid")))
            a664message: x3 = txport.select("A664Message")
            msgdataprotocoltype: str = a664message.attrib("MsgDataProtocolType")
            if msgdataprotocoltype == "Loopback Unicast":
                if nettopo.is_switch(icdreader.tx_app(a664message).attrib("Hardware")):
                    loopback_state = 2
                else:
                    loopback_state = 1
                break
        #!for
        if 2 == loopback_state:  # LOOPBACK UNICAST BY SWITCHAPPICATION
            MTU = 64
        elif 1 == loopback_state:  # LOOPBACK UNICAST NOT BY SWITCHAPPICATION
            msg_size_list: List[int] = [int( port.attrib("MessageSize") )
                                        for port in samplingport_list + queuingport_list]
            MTU = max(msg_size_list) - 4
        elif 0 == loopback_state:
            if len(samplingport_list) == len(txPort_Refs):
                # All Sampling Ports
                msg_size_list: List[int] = [int(sport.attrib("MessageSize"))
                                            for sport in samplingport_list]
                MTU = max(msg_size_list) + 47
            elif len(queuingport_list) == len(txPort_Refs):
                msg_size_list: List[int] = [int(qport.attrib("MessageSize"))
                                            for qport in queuingport_list]
                MTU = min(max(msg_size_list) + 47, 1518)
            else:
                # Mixed Queuing Ports and Sampling Ports
                qmsg_size_list: List[int] = [int(qport.attrib("MessageSize"))
                                            for qport in queuingport_list]
                smsg_size_list: List[int] = [int(sport.attrib("MessageSize"))
                                            for sport in samplingport_list]
                MTU = max(min(max(qmsg_size_list) + 47, 1518),
                        max(smsg_size_list) + 47)
        else:
            raise Exception("Logic Error")

        MTU = max(min(MTU, 1518), 64)
        vllinks["MTU"] = str(MTU)
        vllinks["MaxFrameSize"] = str(MTU + 20)

        for ComPortRx in vllinks.selectall("ComPortRx"):
            rxport_MessageSize_list: List[int] = []
            Port_Refs = ComPortRx.selectall("Port_Ref")
            if ComPortRx.attrib("Mode") == "SAMPLING":
                for Port_Ref in Port_Refs:
                    rxport = x3(icdreader.getelem(Port_Ref.attrib("Guid")))
                    rxMessageSize = int(rxport.attrib("MessageSize","500"))
                    if -1 == rxMessageSize:
                        rxMessageSize = int(rxport.parent().attrib("MessageSize"))
                    rxport_MessageSize_list.append(rxMessageSize)
                ComPortRx["BufferSize"] = str(roundto(max(rxport_MessageSize_list),8))
            elif ComPortRx.attrib("Mode") == "QUEUING":
                rxport = x3(icdreader.getelem(Port_Refs[0].attrib("Guid")))
                rxMessageSize = int(rxport.attrib("MessageSize"))
                rxQueueLength = int(rxport.attrib("QueueLength"))
                if -1 == rxMessageSize:
                    rxMessageSize = int(rxport.parent().attrib("MessageSize"))
                BufferSize = roundto(int(rxQueueLength * rxMessageSize), 8)
                ComPortRx["BufferSize"] = str(BufferSize)

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="VirtualLinks param recalculate")
    parser.add_argument("-a", "--APPINFO_PATH",
                        help="AppInfo file path")
    parser.add_argument("-t", "--TOPO_PATH", 
                        help="NetworkTopo file path")
    parser.add_argument("-v", "--VL_PATH",
                        help="VirtualLinks file")
    args = parser.parse_args()
        
    if not os.path.isfile(args.APPINFO_PATH):
        print("APPINFO_PATH  is not valid! \nuse -h for help")
    if not os.path.isfile(args.TOPO_PATH):
        print("TOPO_PATH  is not valid! \nuse -h for help")
    if not os.path.isfile(args.VL_PATH):
        print("VL_PATH  is not valid! \nuse -h for help")

    networkkgraph = NetworkGraph()
    graph = networkkgraph.build_physgraph(args.TOPO_PATH)
    icdreader = IcdReader(args.APPINFO_PATH)
    topo_root: x3 = x3(xml2tree(args.TOPO_PATH).getroot())
    vl_root: x3 = x3(xml2tree(args.VL_PATH).getroot())

    # setup networkx graph
    nettopo = NetworkTopo(graph,topo_root)

    recalculate_MTU(vl_root)
    recalculate_bag(vl_root)
    xml2file(vl_root._elem, args.VL_PATH)