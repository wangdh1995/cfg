import glob

from copy import copy, deepcopy
from typing import Any, Dict, List, Optional, Set, Tuple, Union
from quixote.core import QNode, qlog, qtimer
import networkx as nx
from lxml import etree
from networkx import DiGraph
from x3 import x3, x3_group, xml2file,xml2tree
from common.modules.rpdptracer import RgwRPDPTracer, RPDPTracer
from common.utility import XmlElemPuller, XmlFilePuller
import argparse
import os
import common
import time
from RGW_ import icdfiles

xmlpuller = XmlFilePuller(cachesize=2000)
xmlelempuller = XmlElemPuller(xmlpuller, cachesize=4000)

support_node_attri:Dict[str,List[str]] = dict()
support_node_attri["HFQueuingPort"] = ["MessageSize","RefreshPeriod","Networks","Name","Guid","Direction","QueueLength","SamplePeriod","WKSPort","PathName"]
support_node_attri["A653QueuingPort"] = ["MessageSize","RefreshPeriod","Networks","Name","Guid","Direction","QueueLength","SamplePeriod","WKSPort","PathName"]
support_node_attri["HFSamplingPort"] = ["MessageSize","RefreshPeriod","Networks","Name","Guid","Direction","SamplePeriod","PathName"]
support_node_attri["A653SamplingPort"] = ["MessageSize","RefreshPeriod","Networks","Name","Guid","Direction","SamplePeriod","PathName"]
support_node_attri["A664Message"] = ["MsgDataProtocolType","MessageSize","Name","Guid","VLID","SubVLID","RequiredSubVLID","TransmissionIntervalMinimum"]
support_node_attri["HostedFunction"] = ["Hardware","Name","PartitionId","Guid","IpAddress"]
support_node_attri["A653ApplicationComponent"] = ["Hardware","Name","PartitionId","Guid","RequiredMemorySize","MemoryBssSize","MemoryDataSize",\
                "MemoryPersistentDataSize","MemoryRoDataSize","MemoryTextSize","IpAddress","ComputeTime","Period","MemoryPersistentBssSize"]
support_node_attri["SwitchApplication"] = ["Hardware","Name","PartitionId","Guid","IpAddress"]
support_node_attri["RIUApplication"] = ["Hardware","Name","PartitionId","Guid","IpAddress"]
support_node_attri["RemoteGateway"] = ["Hardware","Name","Guid","IpAddress"]
support_node_attri["Application"] = support_node_attri["A653ApplicationComponent"] + support_node_attri["SwitchApplication"] +\
    support_node_attri["HostedFunction"] + support_node_attri["RIUApplication"] + support_node_attri["RemoteGateway"] 

def xmltype_fpathlist_dict_internal(xmllist: List[str]) -> Dict[str, List[str]]:
    """
    Catagory files by type
    """
    iter_ = iter((x3(xml2tree(fpath).getroot()).tag, fpath)
                    for fpath in xmllist)
    dict_: Dict[str, List[str]] = {}
    for tag, fpath in iter_:
        if tag not in dict_:
            dict_[tag] = []
        dict_[tag].append(fpath)
    #!for
    return dict_


def buid_appinfo_elem(icd_dir,icdreader,tag_path_dict:Dict[str, List[str]],dport_rport_table:Dict[x3,List[x3]]):
    xml_guid_root_dict:Dict[str,x3] = dict()
    A653App_guid_root_dict:Dict[str,x3] = dict()
    for tag,path_list in tag_path_dict.items():
        for path in path_list:
            path_root = x3(xmlpuller.get(path).getroot())
            xml_guid_root_dict[path_root.attrib("Guid")] = path_root
            
            if tag == "A653ApplicationComponent":
                A653App_guid_root_dict[path_root.attrib("Guid")] = path_root

            if tag == "RemoteGateway":
                A653App_guid_root_dict[path_root.attrib("Guid")] = path_root

            if tag == "RIUApplication":
                A653App_guid_root_dict[path_root.attrib("Guid")] = path_root

            if tag == "HostedFunction" and len(path_root.selectall("//HFSamplingPort") + path_root.selectall("//HFQueuingPort")) != 0:
                A653App_guid_root_dict[path_root.attrib("Guid")] = path_root


    xml_root_dport_rport_table:Dict[x3,List[Dict[x3,List[x3]]]] = dict()
    for dport,rportList in dport_rport_table.items():
        root_guid = dport.getroot().attrib("Guid")
        xml_root = xml_guid_root_dict[root_guid]
        
        if xml_root not in xml_root_dport_rport_table:
            xml_root_dport_rport_table[xml_root] = []
        dport_rportlist:Dict[x3,List[x3]] = dict()
        if dport not in dport_rportlist:
            dport_rportlist[dport] = []
        for rport in rportList: 
            dport_rportlist[dport].append(rport)
           
        xml_root_dport_rport_table[xml_root].append(dport_rportlist)

    for _, a653app_root in A653App_guid_root_dict.items():
        if a653app_root not in xml_root_dport_rport_table:
            xml_root_dport_rport_table[a653app_root] = []

    root_elem = etree.Element("AppInfo")

    root_elem.set("RleaseDate",time.strftime('%d/%m/%Y %H:%M:%S',time.localtime(time.time()) ))
    root_elem.set("ICDVerison",os.path.split(icd_dir)[-1])


    txnum:int = 0
    rxnum:int = 0
    for app_root,list_dport_rport_list in xml_root_dport_rport_table.items():
        if app_root.tag not in support_node_attri:
            continue
        app_elem = etree.Element("Application")
        build_elem_attri(icdreader,app_elem,root_elem,app_root)
        for dport_rport_list in list_dport_rport_list:
            for dport,rportList in dport_rport_list.items():
                txnum += 1
                dport_elem = etree.Element(dport.tag)
                build_elem_attri(icdreader,dport_elem,app_elem,dport)

                if len(dport.selectall(".//A664Message").toarray()) > 1:
                    qlog.error("more than one 664msg")
                    raise Exception("more than one 664msg!") 

                a664msg =  dport.select(".//A664Message")
                a664msg_elem = etree.Element(a664msg.tag)
                a664msg_elem.set("MessageID", "-1")
                build_elem_attri(icdreader,a664msg_elem,dport_elem,a664msg)
                for rport in rportList:
                    rxnum += 1
                    rport_elem = etree.Element(rport.tag)
                    build_elem_attri(icdreader,rport_elem,a664msg_elem,rport)
                    rx_app_root = rport.getroot()
                    rx_app_name = rx_app_root.attrib("Name")
                    rx_hardware = rx_app_root.attrib("Hardware")
                    rport_elem.set("AppName", rx_app_name)
                    rport_elem.set("PartitionName", rx_app_name)
                    rport_elem.set("Hardware", rx_hardware)

    qlog.info("Appinfo dport number: %d" % txnum)
    qlog.info("Appinfo rport number: %d" % rxnum)
    return root_elem

def build_elem_attri(icdreader,elem,parent_elem,node:x3):
    if node.tag not in support_node_attri:
        qlog.info("unsupport node type  " + node.tag)
        return
    support_attri = support_node_attri[node.tag]

    attri_list:List = []
    for attri, value in node._elem.items():
        if attri not in support_attri:
            continue
        elem.set(attri, value)
        attri_list.append(attri)

    parent_elem.append(elem)
    guiddef =  node.attrib("GuidDef","undefine")
    if guiddef == "undefine":
        return

    node_cls = icdreader.getclselem(guiddef)
    for attri, value in node_cls.items():
        if attri in attri_list:
            continue
        if attri not in support_attri:
            continue
        elem.set(attri, value)

def buld_appinfo(icd_dir:str):

    xmllist: List[str] = glob.glob(
        "{}/**/*.xml".format(icd_dir), recursive=True)
    xmlset: Set[str] = set(xmllist)
    xmltype_fpathlist_dict: Dict[str, List[str]
                                           ] = xmltype_fpathlist_dict_internal(xmlset)
    icdreader: icdfiles.IcdReader = icdfiles.IcdReader(icd_dir)
    rgw_rpdptracer = RgwRPDPTracer(icdreader)
    rgw_rpdptracer.update()

    rpdptracer = RPDPTracer(icdreader)
    rpdptracer.protocal = RPDPTracer.A664DP_TO_A664RP
    rpdptracer.update()

    qlog.info("RgwRPDPTracer: --- ")
    qlog.info("dport number: %d" % len(rgw_rpdptracer.qout.dport_rport_table))
    qlog.info("rport number: %d" % sum(
        [len(rport_list) for dport, rport_list in rgw_rpdptracer.qout.dport_rport_table.items()]))

    qlog.info("RPDPTracer: --- ")
    qlog.info("dport number: %d" % len(rpdptracer.qout.dport_rport_table))
    qlog.info(
        "rport number: %d" % sum([len(rport_list) for dport, rport_list in rpdptracer.qout.dport_rport_table.items()]))

    qlog.info("RgwRPDPTracer diff RPDPTracer = Remain Ports: %d" % len(
        rgw_rpdptracer.qout.dport_rport_table.keys() - rpdptracer.qout.dport_rport_table.keys()))

    # @Nezha: Merge two tables, BE CAREFUL HERE!!!, since python is assign by reference
    all_dport_rport_table: Dict[x3, Union[Set[x3], List[x3]]] = dict([(dport, set(
        rport_list)) for dport, rport_list in rgw_rpdptracer.qout.dport_rport_table.items()])
    for dport, rport_list in rpdptracer.qout.dport_rport_table.items():
        if dport not in all_dport_rport_table:
            all_dport_rport_table[dport] = set(rport_list)
        else:
            all_dport_rport_table[dport].update(
                set(rport_list))  # type: ignore
    # !for
    all_dport_rport_table = dict((dport, list(rport_set))
                                 for dport, rport_set in all_dport_rport_table.items())

    qlog.info("All DPort RPort ------")
    qlog.info("dport number: %d" % len(all_dport_rport_table))
    qlog.info("rport number: %d" % sum(
        [len(rport_list) for dport, rport_list in all_dport_rport_table.items()]))

    return buid_appinfo_elem(icd_dir, icdreader,xmltype_fpathlist_dict,all_dport_rport_table)
