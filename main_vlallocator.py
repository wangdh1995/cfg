import argparse
import os
import re
from collections import namedtuple, defaultdict
from copy import deepcopy
from itertools import zip_longest
from math import ceil
from sys import exit
from typing import Any, Dict, List, Optional, Set, Tuple, Union
from uuid import uuid4

from lxml import etree
from quixote.core import QNode, qlog, qtimer
from x3 import x3, xml2file,xml2tree

import common
from common.math import roundto
from common.modules.rpdptracer import RgwRPDPTracer, RPDPTracer
from common.operation import recursive_parent
from common.prime import lcmm
from VL_.vlelemdefs import *
from common.ngraph import NetworkGraph
 
import RGW_
from RGW_.refill import Refill

SWITCH_LIST_ENUM = ['ARS_1A', 'ARS_1B', 'ARS_2A', 'ARS_2B','CCR_LEFT.ACS_LA', 'CCR_LEFT.ACS_LB', 'CCR_RIGHT.ACS_RA', 'CCR_RIGHT.ACS_RB']

def x3_print(self):
    return "<{0} Name=\"{1}\" Guid=\"{2}\">".format(self.tag, self.attrib("Name"), self.attrib("Guid"))


x3.__repr__ = x3_print


qlog = common.utility.NonVervoseLogger(qlog)
A664Message = namedtuple("A664Message", "publisher subscriber")

a664message_list: List[A664Message] = []
a664port_tags = frozenset(
    ['HFQueuingPort', 'HFSamplingPort', 'A653SamplingPort', 'A653QueuingPort'])
queuingport_set = frozenset(['HFQueuingPort', 'A653QueuingPort'])
samplingport_set = frozenset(['HFSamplingPort', 'A653SamplingPort'])
SAMPLING = 1
QUEUING = 2
        
def get_hw_name(dport):
    src_hw: str = icdreader.tx_app(dport).attrib("Hardware")
    if nettopo.is_gpm_riu(src_hw):  # GPM按照应用区分     # glzhu modify, 2020-8-24, RDIU software use A653
        dport_app = icdreader.tx_app(dport).attrib("Name")
        src_hw = src_hw + "." + dport_app
    return src_hw
        
def port_type(tag: str):
    if tag in samplingport_set:
        port_type = SAMPLING
    elif tag in queuingport_set:
        port_type = QUEUING
    return port_type

def recalculate_bag(vl_root:x3):
    for vllinks in vl_root.selectall(".//VirtualLink"):
        bag = None
        for portref in vllinks.selectall("ComPortTx/Port_Ref"):
            txport_icd = x3(icdreader.getelem(portref.attrib("Guid")))
            RefreshPeriod = txport_icd.attrib("RefreshPeriod",UD) if  txport_icd.attrib("RefreshPeriod",UD) != UD else \
                            txport_icd.select("A664Message").attrib("TransmissionIntervalMinimum","-1") 
            if bag is None:
                bag = float(RefreshPeriod)
            else:
                bag = (bag*float(RefreshPeriod)) / (bag+float(RefreshPeriod))
        #!for
        if bag >  128:
            bag = 128.0
        elif  bag <  0.5:
            bag = 0.5

        bag = (int(bag * 10) - int(bag * 10) % 5) / 10

        vllinks["BAG"] = str("%.1f" % (bag))
        vllinks["AesJitter"] = str("%.2f" % (bag / 2))
    
    for vllinks in vl_root.selectall(".//VirtualLink"):
        comtx_subvlid_txport:Dict[str,x3] = dict()
        for ComPortTx in vllinks.selectall("ComPortTx"):
            comtx_subvlid_txport[ComPortTx.attrib("SubVLID")] = ComPortTx.select("Port_Ref")

        for SubVL in vllinks.selectall("SubVL"):
            txport = comtx_subvlid_txport[SubVL.attrib("SubVLID")]
            txport_icd = icdreader.getelem(txport.attrib("Guid"))
            SubVL["BufferSize"] = str(SubVL_BufferSize(
                x3(txport_icd), float(vllinks.attrib("BAG"))))
            

# Just for qualify
def qualify():
    for dpe, rpe_list in rpdptracer.qout.dpe_rp_table.items():
        dport: x3 = recursive_parent(dpe, tags=a664port_tags)
        dport_tag: str = dport.tag
        dport_type = port_type(dport_tag)
        a664message: Optional[x3] = recursive_parent(
            dpe, tags=frozenset(["A664Message"]))
        if a664message is None:
            qlog.warn("A664Message is not found - {}".format({
                "Publisher": dport_tag,
                "Subscriber": rport_tag,
                "info": dpe.getsourcefile()
            }))
            continue
        #!for

        for rpe in rpe_list:
            rport = recursive_parent(rpe, tags=a664port_tags)
            rport_tag: str = rport.tag

            if dport_type != port_type(rport_tag):
                basename, lineno = rpe.getsourcefile()
                basename = os.path.split(basename)[-1]
                qlog.error("Message is not valid - {}".format({
                    "Publisher": dport_tag,
                    "Subscriber": rport_tag,
                    "info": (basename, lineno)
                }))
                continue
            #!if

            a664message_list.append(A664Message(a664message, rport))
        #!for


'''
def BAG(vl_info: List[Dict[str, Any]], vl_MTU: int) -> float:
    per_msg_priod_list: List[int] = []
    per_msg_fragment_count_list: List[int] = []
    for subvl_info in vl_info:
        txport: x3 = subvl_info["TX"]
        a664message: x3 = txport.select("A664Message")
        msg_priod: int = int(
            float(txport.attrib("RefreshPeriod")))
        if msg_priod == 0:
            qlog.error(
                "Tx RefreshPeriod is Zero! Will cause BAG calculation error, port: %s" % txport)
            return 0  # BAG
        msg_fragment_count: int = ceil(
            int(a664message.attrib("MessageSize")) / vl_MTU)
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
    return bag
    '''
# def BAG(vl_info: List[Dict[str, Any]], vl_MTU: int) -> float:
#     per_msg_priod_list: List[int] = []
#     per_msg_fragment_count_list: List[int] = []
#     total = 0
#     for subvl_info in vl_info:
#         txport: x3 = subvl_info["TX"]
#         a664message: x3 = txport.select("A664Message")
#         msg_priod: int = int(
#             float(txport.attrib("RefreshPeriod")))
#         if msg_priod == 0:
#             qlog.error(
#                 "Tx RefreshPeriod is Zero! Will cause BAG calculation error, port: %s" % txport)
#             return 0  # BAG
#         total = total + 1/msg_priod
#     #!for

#     bag = 1 / total
#     bag = (int(bag * 10) - int(bag * 10) % 5) / 10
#     return bag


def Networks(vl_info: List[Dict[str, Any]]) -> str:
    tx_port_network_list: List[str] = []
    for subvl_info in vl_info:
        txport: x3 = subvl_info["TX"]
        networks: str = txport.attrib("Networks")
        tx_port_network_list.append(networks)
    #!for
    networks_set: Set[str] = set(tx_port_network_list)
    if "Both" in networks_set:
        return "Both"
    elif "A" in networks_set and "B" in networks_set:
        return "Both"
    elif "A" in networks_set:
        return "A"
    elif "B" in networks_set:
        return "B"
    else:
        raise Exception("Logic Error")


def MaxMessagePeriod(vl_info: List[Dict[str, Any]]) -> int:
    vltx_refreshperiod_list: List[int] = []
    for subvl_info in vl_info:
        txport: x3 = subvl_info["TX"]
        refresh_period: int = int(
            float(txport.attrib("RefreshPeriod")))
        vltx_refreshperiod_list.append(refresh_period)
    #!for
    return max(vltx_refreshperiod_list)


def MTU(vlinfo: List[Dict[str, Any]]) -> int:

    MTU = 0

    queuingport_set = frozenset(['HFQueuingPort', 'A653QueuingPort'])
    samplingport_set = frozenset(['HFSamplingPort', 'A653SamplingPort'])

    samplingport_list: List[x3] = []
    queuingport_list: List[x3] = []
    for subvl_info in vl_info:
        txport: x3 = subvl_info["TX"]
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
    for subvl_info in vl_info:
        txport: x3 = subvl_info["TX"]
        a664message: x3 = txport.select("A664Message")
        msgdataprotocoltype: str = a664message.attrib("MsgDataProtocolType")
        if msgdataprotocoltype == "Loopback Unicast":
            if icdreader.tx_app(a664message).attrib("Hardware") in SWITCH_LIST_ENUM:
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
        if len(samplingport_list) == len(vlinfo):
            # All Sampling Ports
            msg_size_list: List[int] = [int(sport.attrib("MessageSize"))
                                        for sport in samplingport_list]
            MTU = max(msg_size_list) + 47
        elif len(queuingport_list) == len(vlinfo):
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

    return max(min(MTU, 1518), 64)

#獲取終端的硬件類型
def fetch_endsystem_hwtype(topo_root:x3):
    es_hwtype_dict:Dict[str,str] = dict()
    for es in topo_root.selectall(".//EndSystem"):
        es_hwtype_dict[es.attrib("Name")] = es.attrib("HwType")
    return es_hwtype_dict

# def fix_sw_cfg(virtualLink):
#     for subvl_count, subvl_info in enumerate(vl_info):
#         txport: x3 = subvl_info["TX"]
#         if icdreader.getelem(txport.attrib('Guid')).getroottree().getroot().attrib['Hardware'] in ['ARS_2A', 'CCR_RIGHT.ACS_RA']:
#             return True
#     return False


def SubVL_BufferSize(txport, vl_bag) -> int:
    a664message = txport.select("A664Message")
    MessagePeriod = float(txport.attrib("RefreshPeriod"))
    if MessagePeriod == 0.0:
        qlog.error(
            "Tx RefreshPeriod is Zero! Will cause BAG calculation error, port: %s" % txport)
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


# Principles
# {
#     1. 同一个Src Hardware的在一个VL中  需求号ID: A-T5R-DFT-642
#     2. 一条VL不能超过4个SUBVL；即ComPortTx，ComPortRx无限制
#     3. ComPortRx为QUEUING时，Port_Ref按目的终端设备放在同一个ComPortRx中
#     4. ComPortRx为SAMPLING时，Port_Ref按ComPortTx放在同一个ComPortRx中
#     5. 若VL包含 Loopback Unicast，那仅能包含  Loopback Unicast 需求号ID :  A-T5R-DFT-979
#     6. 若VL包含 ICMP, 那仅能包含 ICMP               需求号ID :  A-T5R-DFT-252
#     7. 若VL包含 ARINC 615A, 那仅能包含 ARINC 615A   需求号ID :  A-T5R-DFT-264
#     8. ComPortRx分A,B网，同一个ComPortRx下不能出现不同网络的消息
# }


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="VirtualLinks generate - build on 2019-04-17 10:40 - last version  c1a8a14a8f")
    parser.add_argument("-a", "--APPINFO_PATH",
                        help="folder location of ICD which contains both ICD and RGW")
    parser.add_argument("-t", "--TOPO_PATH", 
                        help="NetworkTopo file path")
    parser.add_argument("-i", "--ICD_DIR", 
                        help="icd dir file path")
    parser.add_argument("-o", "--OUT_PATH", required=True,
                        help="output file path - VirtualLinks")

    parser.add_argument("-s", "--STRUCTED", action="store_true",
                        help="[debug only] output both VirtualLinks file and VirtualLinks structed")
    args = parser.parse_args()

    if not os.path.isdir(os.path.dirname(args.OUT_PATH)):
        try:
            os.mkdir(os.path.dirname(args.OUT_PATH))
        except FileNotFoundError:
            print("OUT_PATH  is not valid! \nuse -h for help")
            exit(-1)

    if args.ICD_DIR:
        if not os.path.isdir(args.ICD_DIR):
            print("ICD_DIR  is not valid! \nuse -h for help")
            exit(-1)
    else:
        if not os.path.isfile(args.APPINFO_PATH):
            print("APPINFO_PATH  is not valid! \nuse -h for help")
            exit(-1)
        if not os.path.isfile(args.TOPO_PATH):
            print("TOPO_PATH  is not valid! \nuse -h for help")
            exit(-1)

    qtimer.mark("Program start.")
    networkkgraph = NetworkGraph()
    
    if args.ICD_DIR:
        icdreader = common.IcdReader(args.ICD_DIR)
        graph = networkkgraph.build_physgraph(x3(icdreader._topo_root))
        app_info_root: x3 = x3(icdreader._appinfo_root)
        topo_root: x3 = x3(icdreader._topo_root)
        
    else:
        graph = networkkgraph.build_physgraph(args.TOPO_PATH)
        icdreader = common.IcdReader(args.APPINFO_PATH)
        app_info_root: x3 = x3(xml2tree(args.APPINFO_PATH).getroot())
        topo_root: x3 = x3(xml2tree(args.TOPO_PATH).getroot())

    # setup networkx graph
    nettopo = common.NetworkTopo(graph,topo_root)
    qtimer.mark("Read physical graph finish")

    es_hwtype_dict = fetch_endsystem_hwtype(topo_root)

    all_dport_rport_table: Dict[x3,List[x3]] = dict()
    for a664msg in  app_info_root.selectall(".//A664Message"):
        dport = a664msg.parent()
        rxports = a664msg.selectall("HFQueuingPort") +  a664msg.selectall("A653QueuingPort")+\
            a664msg.selectall("HFSamplingPort") +  a664msg.selectall("A653SamplingPort")
        for rxport in  rxports:
            if dport not in all_dport_rport_table:
                all_dport_rport_table[dport] = list()
            all_dport_rport_table[dport].append(rxport)

    qlog.info("All DPort RPort ------")
    qlog.info("dport number: %d" % len(all_dport_rport_table))
    qlog.info("rport number: %d" % sum(
        [len(rport_list) for dport, rport_list in all_dport_rport_table.items()]))


    ############### remove Repeated rxport zhual add
    # rport_guid_list = dict()
    # rport_remove_list = dict()
    # for dport, rport_list in all_dport_rport_table.items():
    #     for rport in rport_list:
    #         guid = rport.attrib("Guid")
    #         if guid in rport_guid_list:
    #             if dport not in rport_remove_list:
    #                 rport_remove_list[dport] = []
    #             rport_remove_list[dport].append(rport)
    #             continue
    #         rport_guid_list[guid] = rport

    # for dport, rport_list in rport_remove_list.items():
    #     for rport in rport_list:
    #         all_dport_rport_table[dport].remove(rport)

    structed_root: etree._Element = etree.Element("VirtualLinks")
    ######################
    '''
    inv_tl = [(rport, dport) for dport, rport_list in all_dport_rport_table.items()
              for rport in rport_list]
    inverse_table = common.operation.fold_tuplelist(inv_tl)
    more_than_one = {k: v for k, v in inverse_table.items() if len(v) > 1}
    with open("more_than_one.txt", "w") as file:
        # 一个 RP 下有多个 Pub_Ref
        """
        <HFQueuingPort Name="SWITCH_DL_WKS_RX" Guid="abc8ddd86-8947-4ac6-8f25-c6a189fd472da" NameDef="SWITCH_APP_B_NETWORK_CLASS.SWITCH_DL_WKS_RX" GuidDef="ad2d7c769-7ed7-43e7-8668-d073a306e9fba" PathName="VLPath1">
            <RP Name="ODLF_DATA_LOAD_Init" Guid="a81fe0c68-1255-40dc-976a-aae0eaeb3498a" NameDef="SWITCH_APP_B_NETWORK_CLASS.ODLF_DATA_LOAD_Init" GuidDef="af6ff1ad4-070d-4e7b-bf1e-8d2323e0b027a">
                <Pub_Ref SrcName="HF_AHMUINSTANCE.DL_Session_4H_Tx1.DL_Session_4H_Tx1_DS.DL_Session_4H_Tx1_Data" SrcGuid="aef8cd15c-86b9-4103-a0dd-5efc8abc97e1a" />
                <Pub_Ref SrcName="HF_AHMUINSTANCE.DL_Status_4H_Tx2.DL_Status_4H_Tx2_DS.DL_Status_4H_Tx2_Data" SrcGuid="ace5fd18c-e633-4c9b-83a4-9554f8ec339fa" />
            </RP>
            <Dataflow_Ref SrcName="HF_AHMUINSTANCE.poDL_Session_4H_Tx1_Port" SrcGuid="adcea8eb0-8c8b-4db4-a546-7536d337ebd8a" />
            <Dataflow_Ref SrcName="HF_AHMUINSTANCE.poDL_Status_4H_Tx2_Port" SrcGuid="a1a1aa5dd-4662-4281-b417-cddd988afe34a" />
        </HFQueuingPort>
        """
        from pprint import pprint
        pprint(more_than_one, stream=file)
        pprint(more_than_one)
        print("Write to file: more_than_one.txt")

    # BUG REMAINS QUICKFIX(2019-02-26 10:16:06):
    # When Rx has multiple Tx Dataflow , just keep the first one.
    # Ensure: ONE RX HAS AND ONLY HAS ONE TX
    def BUG_2019_08_26_10_16_06(all_dport_rport_table, more_than_one):
        from copy import copy
        the_all_dport_rport_table = {
            k: copy(v) for k, v in all_dport_rport_table.items()}
        for rx, tx_list in more_than_one.items():
            for tx in tx_list[1:]:
                the_all_dport_rport_table[tx].remove(rx)
            #!for
        #!for
        return the_all_dport_rport_table

    all_dport_rport_table = BUG_2019_08_26_10_16_06(
        all_dport_rport_table, more_than_one)
    #!BUG
    '''
    def group_by_dphardware() -> Dict[str, Dict[x3, List[x3]]]:
        # hw_dport_rport_table semantic structure like below:
        # Notice: all ports mentioned are application ports!
        # { (GPM_L1, GPM_R4): {
        #       "po664_s": ["GPM_R4.pi664_a", "GPM_R4.pi664_b"],
        #       "po664_d": ["GPM_R4.pi664_a", "GPM_L4.pi664_c"],
        #   }
        # }
        hw_dport_rport_table: Dict[str, Dict[x3, List[x3]]] = {}
        for dport, rport_list in all_dport_rport_table.items():
            dport_hw = get_hw_name(dport)
            if dport_hw not in hw_dport_rport_table:
                hw_dport_rport_table[dport_hw] = {}
            hw_dport_rport_table[dport_hw][dport] = rport_list
        #!for
        return hw_dport_rport_table

    def group_by_txhw_rxhw() -> Dict[str, Dict[x3, List[x3]]]:
        hw_dport_rport_table: Dict[str, Dict[x3, List[x3]]] = dict()
        #splite TxHw/Txport->RxHw/Rxports  !!!!! Vl every Txport
        for dport, rport_list in all_dport_rport_table.items():
            dport_hw: str = icdreader.tx_app(dport).attrib("Hardware")
            if dport_hw not in hw_dport_rport_table:
                hw_dport_rport_table[dport_hw] = dict()
            rhw_rport_dict = dict()
            for rport in rport_list:
                if rport.attrib("Hardware") not in rhw_rport_dict:
                    rhw_rport_dict[rport.attrib("Hardware")] = []
                rhw_rport_dict[rport.attrib("Hardware")].append(rport)
            hw_dport_rport_table[dport_hw][dport] = rhw_rport_dict
        #!for
        
        #!!!!!optimizate Vl (merge txport under same Txhw to same Rx Hardward ,subVl every Txport
        dport_rports_dict:Dict[str, Dict[int,List[x3]]] = dict()
        for txhw,dport_rxhw_rxports in hw_dport_rport_table.items():
            rxhw_rports_dport_dict = dict()
            splite_vl_index:int = 0
            for dport, rxhw_rxports in dport_rxhw_rxports.items():
                rxhws = ""
                rxhw_rxports = sorted(rxhw_rxports.items(), key=lambda e:e[0], reverse=True)
                for rxhw in rxhw_rxports:
                    rxhws += rxhw[0]+";"

                if rxhws not in rxhw_rports_dport_dict:
                    rxhw_rports_dport_dict[rxhws] = []
                else:
                    a:int=0
                rxhw_rports_dport_dict[rxhws].append(dport)
            for rxhws,dports in rxhw_rports_dport_dict.items():
                for dport in dports:
                    if txhw not in dport_rports_dict:
                        dport_rports_dict[txhw] = dict()
                    if splite_vl_index not in dport_rports_dict[txhw]:
                        dport_rports_dict[txhw][splite_vl_index] = []
                    dport_rports_dict[txhw][splite_vl_index].append(dport)
                splite_vl_index += 1
            #!for
        #!for
        return dport_rports_dict

    def group_by_MsgDataProtocolType(dport_rport_table: Dict[x3, List[x3]]) -> Dict[str, List[Tuple[x3, List[x3]]]]:
        msgtyped_table: Dict[str, List[Tuple[x3, List[x3]]]] = {
            "Loopback Unicast": [],
            "ICMP": [],
            "ARINC 615A": [],
            "Others": []
        }
        for dport, rport_list in dport_rport_table.items():
            msgtype = dport.select(
                "A664Message").attrib("MsgDataProtocolType")
            if msgtype in msgtyped_table:
                msgtyped_table[msgtype].append((dport, rport_list))
            else:
                msgtyped_table["Others"].append((dport, rport_list))
        #!for
        return msgtyped_table

    def path_to_str(hw_list, edge_list):
        if 0 == len(hw_list):
            qlog.info('no it is impossible')
            raise Exception('It is impossible')
        if 1 == len(hw_list):
            # qlog.info(hw_list[0] + ' loopback -> ActualPath=""')
            return ""

        pairs = list(zip(hw_list[0:-1], hw_list[1:]))
        path_list: List[str] = []
        for i, (srchw, dsthw) in enumerate(pairs):
            edge = edge_list[i]
            srcport = srchw + '.' + edge["SrcPort"]
            dstport = dsthw + '.' + edge["DstPort"]
            path_list.append(srcport + "," + dstport)
        #!for

        if nettopo.is_switch(pairs[0][0]):
            local_path = pairs[0][0] + '.INTERNAL,' + pairs[0][0] + '.0'
            path_list.insert(0, local_path)

        if nettopo.is_switch(pairs[-1][-1]):
            local_path = pairs[-1][-1] + '.0,' + pairs[-1][-1] + '.INTERNAL'
            path_list.append(local_path)

        return ";".join(path_list)

    def path_to_str2(hw_list, edge_list):
        pairs = list(zip(hw_list[0:-1], hw_list[1:]))
        path_list: List[str] = []
        for i, (srchw, dsthw) in enumerate(pairs):
            edge = edge_list[i]
            srcport = srchw + '.' + edge["SrcPort"]
            dstport = dsthw + '.' + edge["DstPort"]
            path_list.append(srcport + "," + dstport)
        #!for
        return ";".join(path_list)
        
    vlpath_count: int = 1
    def append_vlpath_lookback(rx_port: x3, tx_port: x3, vl_path: Optional):
        global vlpath_count
        src_hw: str = icdreader.tx_app(txport).attrib("Hardware")
        vlpath: VLPath = VLPath()
        vlpath.Guid = str(uuid4())
        vlpath.Destination = rx_port.attrib(
            "AppName") + '.' + rx_port.attrib("Name")
        vlpath.Name = "VLPath%d" % vlpath_count
        vlpath.MaxPhysLatency = "100.00"
        vlpath.PhysicalLatency = "20.08"
        vlpath.MaxSkew = "2.4"
        vlpath.PhysJitter = "17.52"
       
        vlpath.ActualPath = vl_path
        vlpath.ActualPathAlt = vl_path

        vlpath_elem = etree.Element(VLPath.__name__, vlpath.toOrderedDict())
        if  str(vlpath.ActualPath)  in actual_path_set:
            vlpath_elem = actual_path_set[str(vlpath.ActualPath)]
            if vlpath_elem.attrib("Destination") == vlpath.Destination:
                    return
            Destinations = vlpath_elem.attrib("Destination") + "," + vlpath.Destination
            vlpath_elem.__setitem__("Destination",Destinations)
            return
        
        vlpath_count += 1

        actual_path_set[vlpath.ActualPath] = x3(vlpath_elem)
        virtuallink_elem.append(vlpath_elem)
        structed_root[-1][-1].append(deepcopy(vlpath_elem))
    # !def
    '''
    def append_vlpath(rx_port: x3, tx_port: x3, vlpath_count: int, src_dst_set: Set[Tuple[str, str]], vl_path: Optional):
        src_hw: str = icdreader.tx_app(txport).attrib("Hardware")
        vlpath: VLPath = VLPath()
        vlpath.Guid = str(uuid4())
        vlpath.Destination = rx_port.attrib(
            "AppName") + '.' + rx_port.attrib("Name")
        vlpath.Name = "VLPath%d" % vlpath_count
        vlpath.MaxPhysLatency = "100.00"
        vlpath.PhysicalLatency = "20.08"
        vlpath.MaxSkew = "2.4"
        vlpath.PhysJitter = "17.52"
        if vl_path is None:
            # VLPATH PHYSICAL PATH ROUTE
            dst_hw: str = rx_port.attrib("Hardware")
            all_hops = nettopo.all_hops(src_hw, dst_hw)
            if len(all_hops) > 0:
                vlpath.ActualPath = path_to_str(*all_hops[0])
            if len(all_hops) == 2:
                vlpath.ActualPathAlt = path_to_str(*all_hops[1])
            else:
                vlpath.ActualPathAlt = vlpath.ActualPath
            if (src_hw, vlpath.Destination) not in src_dst_set:
                src_dst_set.add((src_hw, vlpath.Destination))
            else:
                return
        else:  # Loopback Unicast
            vlpath.ActualPath = vl_path
            vlpath.ActualPathAlt = vl_path

        vlpath_elem = etree.Element(VLPath.__name__, vlpath.toOrderedDict())
        if  str(vlpath.ActualPath)  in actual_path_set:
            vlpath_elem = actual_path_set[str(vlpath.ActualPath)]
            Destinations = vlpath_elem.attrib("Destination") + "," + vlpath.Destination
            vlpath_elem.__setitem__("Destination",Destinations)
            return
        actual_path_set[vlpath.ActualPath] = x3(vlpath_elem)
        virtuallink_elem.append(vlpath_elem)
        structed_root[-1][-1].append(deepcopy(vlpath_elem))
    # !def
    '''
    def append_vlpath_desSwit(rx_port: x3, tx_port: x3):
        src_hw: str = icdreader.tx_app(txport).attrib("Hardware")
        global vlpath_count
        # VLPATH PHYSICAL PATH ROUTE
        dst_hw: str = rx_port.attrib("Hardware")
        hop = nettopo.hops(src_hw, dst_hw)
       
       
        vlpath: VLPath = VLPath()
        vlpath.Guid = str(uuid4())
        vlpath.Destination = rx_port.attrib(
            "AppName") + '.' + rx_port.attrib("Name")
        vlpath.Name = "VLPath%d" % vlpath_count
        vlpath.MaxPhysLatency = "100.00"
        vlpath.PhysicalLatency = "20.08"
        vlpath.MaxSkew = "2.4"
        vlpath.PhysJitter = "17.52"
        # if nettopo.is_switch(dst_hw):
        #     vlpath.ActualPath = path_to_str(*hop)+";{}.0,{}.INTERNAL".format(dst_hw,dst_hw)
        # if nettopo.is_switch(src_hw):
        #     vlpath.ActualPath = "{}.INTERNAL,{}.0;".format(src_hw,src_hw)+path_to_str(*hop)
        vlpath.ActualPath = path_to_str(*hop)
        vlpath.ActualPathAlt = vlpath.ActualPath

        vlpath_elem = etree.Element(VLPath.__name__, vlpath.toOrderedDict())
        if  str(vlpath.ActualPath)  in actual_path_set:
            vlpath_elem = actual_path_set[str(vlpath.ActualPath)]
            if vlpath_elem.attrib("Destination") == vlpath.Destination:
                return
            Destinations = vlpath_elem.attrib("Destination") + "," + vlpath.Destination
            vlpath_elem.__setitem__("Destination",Destinations)
            return
        
        vlpath_count += 1

        actual_path_set[vlpath.ActualPath] = x3(vlpath_elem)
        virtuallink_elem.append(vlpath_elem)
        structed_root[-1][-1].append(deepcopy(vlpath_elem))
        #!for
    # !def

    def append_vlpath(rx_port: x3, tx_port: x3):
        src_hw: str = icdreader.tx_app(txport).attrib("Hardware")
        global vlpath_count
        # VLPATH PHYSICAL PATH ROUTE
        dst_hw: str = rx_port.attrib("Hardware")
        all_hops = nettopo.all_hops(src_hw, dst_hw)

        network_path = dict()
        network_path["A"] = dict()
        network_path["B"] = dict()
        network_path["A"]["actual"] = None
        network_path["A"]["alt"] = None
        network_path["B"]["actual"] = None
        network_path["B"]["alt"] = None

        #划分A、b网 以及各自的actualpath和altpath
        for hop in all_hops:
            if hop[1][0]["NetWork"] == "A":
                if network_path["A"]["actual"] is None:
                    network_path["A"]["actual"] = path_to_str(*hop)
                    continue
                if network_path["A"]["alt"] is None:
                    network_path["A"]["alt"] = path_to_str(*hop)
            elif hop[1][0]["NetWork"] == "B":
                if network_path["B"]["actual"] is None:
                    network_path["B"]["actual"] = path_to_str(*hop)
                    continue
                if network_path["B"]["alt"] is None:
                    network_path["B"]["alt"] = path_to_str(*hop)
            else:
                raise Exception("Unknown network!")
        
        for network in network_path:
            if network_path[network] is None:
                continue

            vlpath: VLPath = VLPath()
            vlpath.Guid = str(uuid4())
            vlpath.Destination = rx_port.attrib(
                "AppName") + '.' + rx_port.attrib("Name")
            vlpath.Name = "VLPath%d" % vlpath_count
            vlpath.MaxPhysLatency = "100.00"
            vlpath.PhysicalLatency = "20.08"
            vlpath.MaxSkew = "2.4"
            vlpath.PhysJitter = "17.52"

            if network_path[network]["actual"]:
                vlpath.ActualPath = network_path[network]["actual"]
            else:
                continue

            if network_path[network]["alt"]:
                vlpath.ActualPathAlt = network_path[network]["alt"]
            else:
                vlpath.ActualPathAlt = vlpath.ActualPath
            vlpath_elem = etree.Element(VLPath.__name__, vlpath.toOrderedDict())
 
            if  str(vlpath.ActualPath)  in actual_path_set:
                vlpath_elem = actual_path_set[str(vlpath.ActualPath)]
                if vlpath_elem.attrib("Destination") == vlpath.Destination:
                    continue
                Destinations = vlpath_elem.attrib("Destination") + "," + vlpath.Destination
                vlpath_elem.__setitem__("Destination",Destinations)
                continue
            
            vlpath_count += 1

            actual_path_set[vlpath.ActualPath] = x3(vlpath_elem)
            virtuallink_elem.append(vlpath_elem)
            structed_root[-1][-1].append(deepcopy(vlpath_elem))
        #!for
    # !def

    hw_dport_rport_table = group_by_dphardware()

    # so lets split VL now
    #     1. 同一个Src Hardware的在一个VL中
    #     2. 一条VL不能超过4个SUBVL；即ComPortTx，ComPortRx无限制
    
    vl_port_list: List[Any] = []
    for hw_name, dport_rport_table in hw_dport_rport_table.items():
        qlog.info("Allocate VL for HW <%s>" % hw_name)
        subvl_max: int = 4
        msgtyped_table: Dict[str, Any] = group_by_MsgDataProtocolType(
            dport_rport_table)
        for msgtype, mtable in msgtyped_table.items():
            subvl_count: int = -1  # 当变化消息类型时"新增"一条VL

            #BUG FIXED (2019-03-13-14-17-00) 先对SubVL排序, 尽量把相同MessageSize的消息放到一起
            # mtable = sorted(mtable, key=lambda x: int(x[0].select("A664Message").attrib("MessageSize")))
            # if len(mtable) != 0:
            #     last_msg_size:int = int(mtable[0][0].select("A664Message").attrib("MessageSize"))

            # glzhu modify, 2020-8-24, put the message with similar RefreshPeriod together
            mtable = sorted(mtable, key=lambda x: int(x[0].attrib("RefreshPeriod")))
            if len(mtable) != 0:
                last_msg_period:int = int(mtable[0][0].attrib("RefreshPeriod"))
            #!if BUG FIXED (2019-03-13-14-17-00)
            for dport, rport_list in mtable:
                #BUG FIXED (2019-03-13-14-17-00) 如果前一个消息和当前消息MessageSize差别大于阈值，那么就新分配VL
                # if abs(int(get_cls_attrib(dport.select("A664Message"), "MessageSize", icdreader)) - last_msg_size) > 32:
                #     subvl_count = -1
                if abs(int(dport.attrib("RefreshPeriod")) - last_msg_period) >= 10:
                    last_msg_period = int(dport.attrib("RefreshPeriod"))
                    subvl_count = -1
                #!BUG FIXED (2019-03-13-14-17-00)
                if msgtype == "Others" and nettopo.is_switch(hw_name) and "LOOPBACK" in dport.attrib("Name") or "ICMP" in dport.attrib("Name") or "ATE_MIB" in dport.attrib("Name"):
                    subvl_count = 0
                elif "po_A664_FMDCL_FMDU_50_2_Port" in dport.attrib("Name") or "po_A664_FMDCR_FMDU_50_2_Port" in dport.attrib("Name"):
                    subvl_count = 0
                else:
                    subvl_count = (subvl_count+1) % 4
                if subvl_count == 0:
                    vl: List[Any] = []
                    vl_port_list.append(vl)
                vl.append((dport, rport_list))
            #!for
        #!for
    #!for

    # Now we have vl_port_list

    from itertools import groupby

    vl_rx_grouped_list: List[Any] = []
    for vl_port in vl_port_list:
        subvl_rx_grouped_list: List[Any] = []
        vl_rx_grouped_list.append(subvl_rx_grouped_list)
        for dport, rport_list in vl_port:
            queuingport_list: List[x3] = []
            samplingport_list: List[x3] = []
            rport_list.sort(key=lambda x: x.tag)
            for g_tag, group in groupby(rport_list, lambda x: x.tag):
                if g_tag in queuingport_set:
                    queuingport_list.extend(group)
                elif g_tag in samplingport_set:
                    samplingport_list.extend(group)
                else:
                    raise Exception("WTF is this <%s>" % g_tag)
            #!for
            # group queuingports by HW
            hw_grouped_queuingport_table: Dict[str, List[x3]] = {}
            queuingport_list.sort(key=lambda x: x.attrib("Hardware"))
            for g_hw, group in groupby(queuingport_list, lambda x: x.attrib("Hardware")):
                if g_hw not in hw_grouped_queuingport_table:
                    hw_grouped_queuingport_table[g_hw] = []
                hw_grouped_queuingport_table[g_hw].extend(list(group))
            #!for
            subvl_rx_grouped_list.append({
                "TX": dport,
                "QUEUING": queuingport_list,
                "SAMPLING": samplingport_list
            })
    #!for

    # from pprint importpprint
    # with open("vl_middle_raw_data.txt", "w") as file:
    #     pprint(vl_rx_grouped_list, stream=file)

    vl_elem_list: List[Any] = []
    
    hw_udp_count_dict: Dict[str, int] = {
        hw: 0 for hw in hw_dport_rport_table.keys()}
    hw_dstudp_dict: Dict[str, int] = dict()
    samplingport_udp_pool = set([i for i in range(50000, 60000)])
    global_comportrx_udpid = 40000

    global_comporttx_id = 65534
    global_comportrx_id = 55534
    global_vlid = 25534

    
    for vl_info in vl_rx_grouped_list:
        virtuallink = VirtualLink()
        virtuallink.Guid = str(uuid4())
        global_vlid -= 1
        virtuallink.ID = str(global_vlid)
        virtuallink.Name = "VL{0:05d}".format(global_vlid)
        virtuallink.Priority = "Low"
        virtuallink.TTO = "0.55"
        virtuallink.TTP = "4"
        virtuallink.MTU = UD
        virtuallink.EdeEnable = "False"
        virtuallink.EdeSubscriberIndex = "46"
        virtuallink.BAGLimit = "1000"
        virtuallink.MinFrameSize = "84"

        virtuallink.MaxMessagePeriod = str(
            MaxMessagePeriod(vl_info))
        virtuallink.MTU = str(MTU(vl_info))  
        if int(virtuallink.MTU) > 1518:
            virtuallink.MTU = "1518"
        elif int(virtuallink.MTU) < 64:
            virtuallink.MTU = "64"
        virtuallink.MaxFrameSize = str(int(virtuallink.MTU) + 20)
        virtuallink.Networks = Networks(vl_info)
        #bag暂时设置为128，后面会重新计算bag zhual
        # virtuallink.BAG = str(
        #     min(BAG(vl_info, int(virtuallink.MTU)), float(virtuallink.BAGLimit)))
        # # 快速修复 ARS_2A CCR_RIGHT.ACS_RA的带宽错误
        # if fix_sw_cfg(virtuallink):
        virtuallink.BAG = '128'
        # if float(virtuallink.BAG) >  128:
        #     virtuallink.BAG = str("128.0")
        # elif  float(virtuallink.BAG) <  0.5:
        #     virtuallink.BAG = str("0.5")
        virtuallink.AesJitter = str(float(virtuallink.BAG) / 2)

        virtuallink_elem = etree.Element(
            VirtualLink.__name__, virtuallink.toOrderedDict())
        vl_elem_list.append(virtuallink_elem)
        structed_root.append(deepcopy(virtuallink_elem))

        actual_path_set:Dict[str,etree._Element] = dict()

        subvl_elem_list: List[etree._Element] = []
        for subvl_count, subvl_info in enumerate(vl_info):
            txport: x3 = subvl_info["TX"]
            src_hw = get_hw_name(txport)
            rxsamplingport_list: List[x3] = subvl_info["SAMPLING"]
            rxqueuingport_list: List[x3] = subvl_info["QUEUING"]

            comporttx = ComPortTx()
            comporttx.Guid = str(uuid4())
            comporttx.Name = "{0}".format(txport.attrib("Name"))
            global_comporttx_id -= 1
            comporttx.ID = str(global_comporttx_id)
            comporttx.SubVLID = str(subvl_count)
            comporttx.PortType = "COM"
      

            hw_udp_count_dict[src_hw] += 1
            tx_udp_count: int = hw_udp_count_dict[src_hw]
            comporttx.UdpSrcId = str(30720 + tx_udp_count)
            comporttx.IPDestAddrFormat = "UNICAST" if len(
                rxsamplingport_list) + len(rxqueuingport_list) == 1 else "MULTICAST"
            comporttx_elem = etree.Element(
                ComPortTx.__name__, comporttx.toOrderedDict())
            virtuallink_elem.append(comporttx_elem)
            structed_root[-1].append(deepcopy(comporttx_elem))

            comporttx_portref = Port_Ref()
            comporttx_portref.Name = "{0}.{1}".format(
                icdreader.tx_app(txport).attrib("Name"), txport.attrib("Name"))
            comporttx_portref.Guid = txport.attrib("Guid")
            comporttx_portref_elem = etree.Element(
                Port_Ref.__name__, comporttx_portref.toOrderedDict())
            comporttx_elem.append(comporttx_portref_elem)
            structed_root[-1][-1].append(deepcopy(comporttx_portref_elem))

            subvl = SubVL()
            subvl.Guid = str(uuid4())
            subvl.BufferSize = str(SubVL_BufferSize(
                txport, float(virtuallink.BAG)))
            subvl.Name = "SubVL{}".format(subvl_count)
            subvl.SubVLID = str(subvl_count)
            a664message: x3 = txport.select("A664Message")
            # ID:A-T5R-DFT-551(2019-01-16 09:34:37)
            subvl.MaxMsgSize = str(
                int(a664message.attrib("MessageSize")) + 16)
            if int(subvl.MaxMsgSize) > 8208:
                subvl.MaxMsgSize = "8208"
            elif int(subvl.MaxMsgSize) < 17:
                subvl.MaxMsgSize = "17"

            subvl_elem = etree.Element(SubVL.__name__, subvl.toOrderedDict())
            subvl_elem_list.append(subvl_elem)
            structed_root[-1][-1].append(deepcopy(subvl_elem))

            rx_hardwares = []
            global_comportrx_udpid += 1
            # ComPortRx QUEUING
            for dst_port in rxqueuingport_list:
                comportrx = ComPortRx()
                global_comportrx_id -= 1
                rx_hw = dst_port.attrib("Hardware")
                

                comportrx.ID = str(global_comportrx_id)
                comportrx.Guid = str(uuid4())
                comportrx.Name = "{0}".format(dst_port.attrib("Name"))
                comportrx.Mode = "QUEUING"
                networks: str = dst_port.attrib("Networks") 
                networks = "A" if networks == "Both" else networks
                comportrx.Network = networks
                # if not hw_dstudp_dict.get(rx_hw):
                #     hw_dstudp_dict[rx_hw] = 0
                # else:
                #     hw_dstudp_dict[rx_hw] += 1
                # comportrx.UdpDstId = str(40720 + hw_dstudp_dict[rx_hw])
                # comportrx.UdpDstId = str(global_comportrx_udpid)
                # global_comportrx_udpid += 1
                if rx_hw not in rx_hardwares:
                    rx_hardwares.append(rx_hw)
                    comportrx.UdpDstId = str(global_comportrx_udpid)
                else:
                    global_comportrx_udpid += 1
                    comportrx.UdpDstId = str(global_comportrx_udpid)

                # ID:A-T5R-DFT-409 (2019-01-16 09:53:08)
                messagesize: int = int(dst_port.attrib("MessageSize"))
                wksport: Optional[str] = dst_port.attrib("WKSPort") 
                if wksport is not None and wksport == "True":
                    messagesize = int(dst_port.attrib("MessageSize"))
                buffersize = roundto(
                    int( dst_port.attrib("QueueLength")) * messagesize, 8)
                comportrx.BufferSize = str(buffersize)

                comportrx_elem = etree.Element(
                    ComPortRx.__name__, comportrx.toOrderedDict())
                virtuallink_elem.append(comportrx_elem)

                comportrx_portref = Port_Ref()
                comportrx_portref.Name = "{0}.{1}".format(
                    dst_port.attrib("AppName"), dst_port.attrib("Name"))
                comportrx_portref.Guid = dst_port.attrib("Guid")
                comportrx_portref_elem = etree.Element(
                    Port_Ref.__name__, comportrx_portref.toOrderedDict())
                comportrx_elem.append(comportrx_portref_elem)

                structed_root[-1][-1].append(deepcopy(comportrx_elem))

                comportrx_txref = TxPort_Ref()
                comportrx_txref.Name = "{0}.{1}".format(
                    virtuallink.Name, comporttx.Name)
                comportrx_txref.Guid = comporttx.Guid
                comportrx_txref_elem = etree.Element(
                    TxPort_Ref.__name__, comportrx_txref.toOrderedDict())
                comportrx_elem.append(comportrx_txref_elem)
            #!for

            # BUG FIXED(2019-02-25 10:33:11): split by DESTINATION HARDWARE
            hw_grouped_rx: Dict[str, List[x3]] = {}
            rxsamplingport_list.sort(
                key=lambda x: x.attrib('AppName'))      # glzhu modify, 2020-11-26, cancel split by dest Hw
            for g_hw, group in groupby(rxsamplingport_list, key=lambda x: x.attrib("AppName")):
                if g_hw not in hw_grouped_rx:
                    hw_grouped_rx[g_hw] = []
                #!if
                hw_grouped_rx[g_hw].extend(group)
            #!for
            hw_grouped_rx_list = list(
                zip_longest(*list(hw_grouped_rx.values())))

            for hw_group in hw_grouped_rx_list:
                # BUG 2019-03-12 03:47:21 FIXED
                def combine_A_Both_TO_A(x: x3):
                    if x.attrib("Networks") in ["A", "Both"]:
                        return "A"
                    elif x.attrib("Networks") == "B":
                        return "B"
                    else:
                        raise Exception("Networks IMPOSSIBLE!!! {0}".format(x.attrib("Guid")))
                hw_group = [e for e in hw_group if e]
                hw_group.sort(key=combine_A_Both_TO_A)
                for g_tag, group in groupby(hw_group, lambda x: combine_A_Both_TO_A(x)):
                    # ComPortRx SAMPLING
                    group = list(group)  # turn group into list
                    comportrx = ComPortRx()
                    global_comportrx_id -= 1
                    comportrx.ID = str(global_comportrx_id)
                    comportrx.Guid = str(uuid4())
                    # "{0}.{1}".format(dst_port.getroot().attrib("Name"), dst_port.attrib("Name"))
                    comportrx.Name = "Multicast Sampling Port" if len(
                        group) > 1 else "Unicast Sampling Port"
                    comportrx.Mode = "SAMPLING"
                    # comportrx.UdpDstId = str(samplingport_udp_pool.pop())
                    # comportrx.UdpDstId = comporttx.UdpSrcId
                    comportrx.UdpDstId = str(global_comportrx_udpid)
                    global_comportrx_udpid += 1

                    #zhual add SAMPLING下 comportrx.BufferSize = rxport的最大MessageSize，且是8的整数倍
                    max_msg_size = 0
                    for dst_port in group:
                        # print(dst_port.attrib("Guid"))
                        rx_msg_size = int(dst_port.attrib("MessageSize","500"))
                        if rx_msg_size > max_msg_size:
                            max_msg_size = rx_msg_size
                    buffersize = roundto(max_msg_size,8)
                    #zhual add end
                    comportrx.BufferSize = str(buffersize)
                    comportrx_elem = etree.Element(
                        ComPortRx.__name__, comportrx.toOrderedDict())
                    virtuallink_elem.append(comportrx_elem)

                    samplingport_rx_networks: List[str] = []
                    for dst_port in group:
                        if dst_port.attrib("Hardware") in rx_hardwares:
                            raise Exception("")
                        comportrx_portref = Port_Ref()
                        comportrx_portref.Name = "{0}.{1}".format(
                            dst_port.attrib("AppName"), dst_port.attrib("Name"))
                        comportrx_portref.Guid = dst_port.attrib("Guid")
                        comportrx_portref_elem = etree.Element(
                            Port_Ref.__name__, comportrx_portref.toOrderedDict())
                        comportrx_elem.append(comportrx_portref_elem)
                        samplingport_rx_networks.append(dst_port.attrib("Networks"))
                    #!for

                    if ("A" in samplingport_rx_networks and "B" in samplingport_rx_networks) or ("Both" in samplingport_rx_networks):
                        comportrx_elem.attrib["Network"] = "A"
                    elif "A" in samplingport_rx_networks:
                        comportrx_elem.attrib["Network"] = "A"
                    elif "B" in samplingport_rx_networks:
                        comportrx_elem.attrib["Network"] = "B"
                    # sort by name
                    comportrx_elem[:] = sorted(
                        comportrx_elem, key=lambda x: x.attrib["Name"])

                    structed_root[-1][-1].append(deepcopy(comportrx_elem))

                    comportrx_txref = TxPort_Ref()
                    comportrx_txref.Name = "{0}.{1}".format(
                        virtuallink.Name, comporttx.Name)
                    comportrx_txref.Guid = comporttx.Guid
                    comportrx_txref_elem = etree.Element(
                        TxPort_Ref.__name__, comportrx_txref.toOrderedDict())
                    comportrx_elem.append(comportrx_txref_elem)
                #!for
            #!if
        #!for
        # Append SubVL
        for subvl_elem in subvl_elem_list:
            virtuallink_elem.append(subvl_elem)

        # Append VLPath
        for subvl_info in vl_info:
            txport: x3 = subvl_info["TX"]
            rx_port_list: List[x3] = subvl_info["QUEUING"] + \
                subvl_info["SAMPLING"]
            
            for ii, rx_port in enumerate(rx_port_list):
                rhw_name = rx_port.attrib("Hardware")
                msg_type =  txport.select("A664Message").attrib("MsgDataProtocolType")
                #lookback:switch or es
                dport_app = icdreader.tx_app(txport).attrib("Name")
                src_hw = re.sub('.' + dport_app, '', src_hw)
                if rhw_name == src_hw:
                    if nettopo.is_switch(rhw_name):
                            vl_path = '{}.INTERNAL,{}.0;{}.0,{}.INTERNAL'.format(src_hw, src_hw, src_hw, src_hw)
                            append_vlpath_lookback(rx_port, txport, vl_path)
                    else:
                        switch_linked_list = [link_hw for link_hw in nettopo.out_hws(
                            src_hw) if nettopo.hw_info(link_hw)['Type'] == 'hardware/switch']
                        for switch in switch_linked_list:
                            hops_to_switch = nettopo.hops(src_hw, switch)
                            hops_from_switch = nettopo.hops(switch, src_hw)
                            app_to_switch_list = path_to_str(*hops_to_switch).split(',')
                            siwtch_to_app_list = path_to_str(*hops_from_switch).split(',')
                            app_src = app_to_switch_list[0]
                            switch_src = app_to_switch_list[-1]
                            switch_dest = siwtch_to_app_list[0]
                            app_dest = siwtch_to_app_list[-1]
                            Destination = rx_port.attrib("AppName") + '.' + rx_port.attrib("Name")
                            vl_path = path_to_str2(*hops_to_switch) + ";" + path_to_str2(*hops_from_switch)
                            append_vlpath_lookback(rx_port, txport, vl_path)         
                else:     
                    #目的終端或者发送是交換機
                    if nettopo.is_switch(rhw_name) or nettopo.is_switch(src_hw):
                        append_vlpath_desSwit(rx_port, txport)
                    else:
                        append_vlpath(rx_port, txport)
            #!for
        #!for

        #! Append VLPath

    virtuallinks = VirtualLinks()
    virtuallinks.XsdVersion = "1.0"
    root = etree.Element(VirtualLinks.__name__, virtuallinks.toOrderedDict())
    for vl_elem in vl_elem_list:
        root.append(vl_elem)

    #TODO：出口为ARS_1A.A664_PORT_06的vl，bag设置为最大值
    #       优先通过测试工具测试，后面再优化bag
    def reset_special_vl_bag(root: x3):
        vlpath_elems = x3(root).selectall(".//VLPath")
        for vlpath_elem in vlpath_elems:
            path = vlpath_elem.attrib("ActualPath")
            siwtch_out = path.split(";")[-1].split(',')[0]
            if siwtch_out == "ARS_2A.A664_PORT_18":
                virtual_link_elem = vlpath_elem.parent()
                virtual_link_elem.__setitem__("BAG", "128.0")
            if siwtch_out == "CCR_RIGHT.ACS_RA.A664_PORT_18":
                virtual_link_elem = vlpath_elem.parent()
                virtual_link_elem.__setitem__("BAG", "128.0")
                
    def remove_empty_vlpath(root: x3):
        vlpath_elems = x3(root).selectall(".//VLPath")
        for vlpath_elem in vlpath_elems:
            path = vlpath_elem.attrib("ActualPath")
            if path == "":
                vlpath_elem.remove()

    #TODO rdiu lookback去除
    def remove_rdiu_lookback(root: x3):
        VirtualLinks = x3(root).selectall(".//VirtualLink")
        for VirtualLink in VirtualLinks:
            ComPortTx = VirtualLink.select("ComPortTx")
            if ComPortTx.attrib("Name") == "RDIU_LOOPBACK_TX":
                VirtualLink.remove()
                continue

    def getHardwareName(guid):
        elem = icdreader.getelem(guid)
        if elem is None:
            raise Exception("can't find elem by guid: {}".format(guid))
        elem = x3(elem)
        if elem.parent().tag == "A664Message":
            return elem.attrib("Hardware")
        else:
            return elem.parent().attrib("Hardware")

    def getComporttx(virtuallink, guid):
        for comporttx in virtuallink.selectall(".//ComPortTx"):
            if guid == comporttx.attrib("Guid"):
                return comporttx
        # !for
        return None

    def reallocate_udpid(root):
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

                        hardware = getHardwareName(comportrx_port_ref.attrib("Guid"))
                        if hardware is None:
                            raise Exception("can't find corresponding port in appinfo")
                        if hardware in rx_hardwares:
                            rxUdpStartID = rxUdpStartID + 1
                        else:
                            rx_hardwares.append(hardware)
                        comportrx._elem.attrib['UdpDstId'] = str(rxUdpStartID)
                    elif "SAMPLING" == comportrx.attrib("Mode"):
                        for comportrx_port_ref in comportrx.selectall(".//Port_Ref"):
                            hardware = getHardwareName(comportrx_port_ref.attrib("Guid"))
                            if hardware is None:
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

        comportTxs = sorted(root.selectall(".//ComPortTx"), key=lambda x: getHardwareName(x.select(".//Port_Ref").attrib("Guid")))
        for key, txports in groupby(comportTxs, lambda x: getHardwareName(x.select(".//Port_Ref").attrib("Guid"))):
            for index, txport in enumerate(txports):
                txport._elem.attrib["UdpSrcId"] = str(txUdpStartID + index)
            # !for
        # !for



    # remove_rdiu_lookback(root)
    recalculate_bag(x3(root))
    reset_special_vl_bag(root)
    reallocate_udpid(x3(root))
    # remove_empty_vlpath(root)
    #!TODO
    qtimer.mark("Before write to file...")
    qlog.info(qtimer.dump())
    qlog.info("Write to file %s" % args.OUT_PATH)
    xml2file(root, args.OUT_PATH)
    # if args.APPINFO_PATH:
    #     refill = Refill(args.APPINFO_PATH,"",args.OUT_PATH,args.ICD_DIR)


    if args.STRUCTED:
        qlog.info("Write to file %s" % args.OUT_PATH + "structed")
        xml2file(structed_root,  args.OUT_PATH + "structed")
