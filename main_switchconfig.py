import argparse
import os
import re
from sys import exit
from typing import Dict, List, Optional, Set, Tuple
from uuid import uuid4

from lxml import etree
from x3 import x3, x3_group, xml2file, xml2tree

import common
from common.operation import fold_tuplelist
from VL_.swelemdefs import *
from VL_.networktopobuild import buid_network_top

vlpathname_rxhw_rports_dict:Dict[str,Dict[str,List[x3]]] = dict()
swit_egressport_msgsize:Dict[str,int] = dict()


def down_powr2(bag:int):

    def tostr(bag:int):
        return "%.1f"%bag

    def ispow2(n):
        return n > 0 and (n & n-1) == 0

    if ispow2(bag) is True:
        return tostr(bag)

    while(bag > 0 ):
        bag = bag - 1
        if( ispow2(bag) ):
            return tostr(bag)

    return str(1.0)

switport_speed_dict:Dict[str,str] = dict()
def fetch_switport_speed(swit_root:x3):
    switport_speed_dict:Dict[str,str] = dict()
    for Switch in swit_root.selectall(".//Switch"):
        switname = Switch.attrib("Name")
        for port in Switch.selectall(".//AswPhysPort"):
            switport_speed_dict[switname+"."+port.attrib("Name")] = port.attrib("Speed")
    return switport_speed_dict

def exceed_bandwidth(vl:x3,vlpath:x3,hops:x3,addmsgsize:bool=False)->bool:
    desthw = vlpath.parent().attrib("Name")
    rports = vlpathname_rxhw_rports_dict[vlpath.attrib("PathName")][desthw]
    for hop in hops.selectall(".//Hop"):
        egress_portname = hop.attrib("SwitchName") + "." + hop.attrib("EgressPort")
        if egress_portname not in swit_egressport_msgsize:
            swit_egressport_msgsize[egress_portname] = 0
     
        msgsize = 0
        for rport in rports:
            msgsize += int(rport.attrib("MessageSize"))
        egress_msgsize = swit_egressport_msgsize[egress_portname] + msgsize
        bandwidth = ( (1.0/(float(vl.attrib("BAG")) *0.001) ) * egress_msgsize ) / (1024*1024)
        if bandwidth > int(switport_speed_dict[egress_portname]):
            if addmsgsize is True:
                swit_egressport_msgsize[egress_portname] += msgsize
            return True
        else:
            swit_egressport_msgsize[egress_portname] += msgsize
            return False

def buid_hops_elem(path:str):
    hops_elem: etree._Element = etree.Element("Hops")
    vlpath_new_elem.append(hops_elem)
    hops: List[str] = path.split(",")[1:-1]
    hop_tuples: List[Tuple[str, str]] = [tuple(hop.split(";")) for hop in hops]

    for ingress, egress in hop_tuples:
        if ingress.split('.')[:-1] != egress.split('.')[:-1]:
            raise Exception()
        hop = Hop()
        hop.IngressPort = ingress.split('.')[-1]
        hop.EgressPort = egress.split('.')[-1]
        hop.SwitchName = '.'.join(ingress.split('.')[:-1])
        hop_elem: etree._Element = etree.Element(
            Hop.__name__, hop.toOrderedDict())
        hops_elem.append(hop_elem)

    return hops_elem
        
def fetch_vlpath_rports_dict(virtuallinks_root,icdreader:common.IcdReader):
    vlpathname_rxhw_rports_dict:Dict[str,Dict[str,List[x3]]] = dict()
    vlid_rxhw_ports_dict:Dict[str,Dict[str,List[x3]]] = dict()

    for VirtualLink in virtuallinks_root.selectall(".//VirtualLink"):
        vlid = VirtualLink.attrib("ID")
        if vlid not in vlid_rxhw_ports_dict:
            vlid_rxhw_ports_dict[vlid] = dict()
        for portref in VirtualLink.selectall("ComPortRx/Port_Ref"):
            rxport = icdreader.getelem(portref.attrib("Guid"))
            if rxport is None:
                a:int=0#continue      
            rxname= portref.attrib("Name")
            if rxname not in vlid_rxhw_ports_dict[vlid]:
                vlid_rxhw_ports_dict[vlid][rxname] = []
            vlid_rxhw_ports_dict[vlid][rxname].append(x3(rxport))
    
    for VLPath in virtuallinks_root.selectall(".//VLPath"):
        vlid = VLPath.parent().attrib("ID")
        rxhw_ports_dict = vlid_rxhw_ports_dict[vlid]
        dest_list = VLPath.attrib("Destination").split(",")
        pathname = VLPath.attrib("Name")
        if pathname not in vlpathname_rxhw_rports_dict:
            vlpathname_rxhw_rports_dict[pathname] = dict()
        for dest in dest_list:
            for rxport in rxhw_ports_dict[dest]:
                hw = rxport.attrib("Hardware")
                if hw not in vlpathname_rxhw_rports_dict[pathname]:
                    vlpathname_rxhw_rports_dict[pathname][hw] = []
                vlpathname_rxhw_rports_dict[pathname][hw].append(rxport)

    return vlpathname_rxhw_rports_dict

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="SwitchNetConfig generate - build on 2019-04-17 10:40 - last version  c1a8a14a8f")

    parser.add_argument("-t", "--TOPO_PATH",
                        help="file path of networktopo")
    parser.add_argument("-a", "--APPINFO_PATH",
                        help="file path of appinfo")
    parser.add_argument("-i", "--ICD_DIR", 
                        help="icd dir file path")
    parser.add_argument("-v", "--VL_PATH", required=True,
                        help="file path of VirtualLinks")
    parser.add_argument("-osw", "--OUT_PATH", required=True,
                        help="output file path")
    args = parser.parse_args()

    if not os.path.isdir(os.path.dirname(args.OUT_PATH)):
        try:
            os.mkdir(os.path.dirname(args.OUT_PATH))
        except FileNotFoundError:
            print("OUT_PATH  is not valid! \nuse -h for help")
            exit(-1)
    if not os.path.isfile(args.VL_PATH):
        print("dependency file VirtualLinks is not valid! \nuse -h for help")
        exit(-1)

    if args.ICD_DIR:
        icdreader = common.IcdReader(args.ICD_DIR)
        topo_root: x3 = x3(icdreader._topo_root)
    else:
        if not os.path.isfile(args.TOPO_PATH):
            print("topo path is not valid! \nuse -h for help")
            exit(-1)
        if not os.path.isfile(args.APPINFO_PATH):
            print("appinfo path is not valid! \nuse -h for help")
            exit(-1)

        topo_root: x3 = x3(xml2tree(args.TOPO_PATH).getroot())
        icdreader = common.IcdReader(args.APPINFO_PATH)

    vl_root: x3 = x3(xml2tree(args.VL_PATH).getroot())

    vlpathname_rxhw_rports_dict = fetch_vlpath_rports_dict(vl_root,icdreader)

    # CCR HW file parsing
    switchconfig = SwitchConfig()
    switchconfig.InputCRC32 = "08F19E9F"
    switchconfig.OutputCRC32 = "FFFFFFFF"
    switchconfig.SwitchLoadPN = "ABC"
    switchconfig.XsdVersion = "1002546-002"
    switchconfig_elem = etree.Element(
        SwitchConfig.__name__, switchconfig.toOrderedDict())

    # create switches
    switches_elem = etree.Element("Switches")
    for swit in  topo_root.selectall(".//Switch"):
        Switch_elem = swit._elem
        switches_elem.append(Switch_elem)
    switchconfig_elem.append(switches_elem)
    # create endsystems
    endsystems_elem = etree.Element("EndSystems")
    for endsys in topo_root.selectall(".//EndSystem"):
        endsystem = EndSystem()
        endsystem.Name = endsys.attrib("Name") 
        endsystem.Guid = str(uuid.uuid4())
        endsystem.ExtGuid = "123"
        endsystem_elem = etree.Element(
            EndSystem.__name__, endsystem.toOrderedDict())
        endsystems_elem.append(endsystem_elem)

        aesphysicalports = etree.Element("AesPhysPorts")
        endsystem_elem.append(aesphysicalports)
        for port in endsys.selectall(".//AesPhysPort"):
            aesphysicalport = AesPhysPort()
            aesphysicalport.Name = port.attrib("Name")
            aesphysicalport.Guid = str(uuid.uuid4())
            aesphysicalport.ExtGuid = "123"
            aesphysicalport.Medium = port.attrib("Medium")
            aesphysicalport.Speed = port.attrib("Speed")
            aesphysicalport_elem = etree.Element(
                AesPhysPort.__name__, aesphysicalport.toOrderedDict())
            aesphysicalports.append(aesphysicalport_elem)
             
    switchconfig_elem.append(endsystems_elem)

    
    switport_speed_dict = fetch_switport_speed(x3(switchconfig_elem))

    vls_elem = etree.Element("VLs")
    switchconfig_elem.append(vls_elem)

    vl_group = vl_root.selectall("VirtualLink")
    for vl in vl_group:
        txport_ref_group = vl.selectall("ComPortTx/Port_Ref")
        src_hw: Set[str] = set([icdreader.tx_app(x3(icdreader.getelem(port_ref.attrib("Guid")))).attrib("Hardware")\
             for port_ref in txport_ref_group])
        if len(src_hw) != 1:
            raise Exception()

        src_hw_name: str = list(src_hw)[0]
        vl_new = VL()
      
        vl_new.SourceEsName = src_hw_name
        vl_new.VLID = vl.attrib("ID")
        vl_new.VLName = vl.attrib("Name")
        vl_new.Priority = "2"#vl.attrib("Priority")
        vl_new.MinFrameSize = "64"
        vl_new.MaxFrameSize = vl.attrib("MTU")
        vl_new.ExtGuid = vl.attrib("Guid")
        vl_new.BAG = down_powr2(int(float(vl.attrib("BAG"))))
        #vl_new.BAG = down_powr2(int(float(vl.attrib("BAG"))))
        vl_new.AesJitter = "1.2345"
        vl_new.Guid = 'a' + str(uuid4()) + 'a'
        vl_new_elem = etree.Element(VL.__name__, vl_new.toOrderedDict())
        destinationescollection = etree.Element("DestinationEsCollection")
        vlpath_group: x3_group = vl.selectall("VLPath")

        vlpath_grouped_by_dsthw: Dict[str, List[x3]] = fold_tuplelist([('.'.join(vlpath.attrib("ActualPath").split(
            ";")[-1].split(',')[-1].split(".")[0:-1]), vlpath) for vlpath in vlpath_group if vlpath.attrib("ActualPath") != ""])

        for dsthw, vlpath_list in vlpath_grouped_by_dsthw.items():
            destinationes = DestinationEs()
            destinationes.Name = dsthw
            destinationes_elem = etree.Element(
                DestinationEs.__name__, destinationes.toOrderedDict())

            for vlpath in vlpath_list:
                destination: str = vlpath.attrib("Destination")
                path:str = vlpath.attrib("ActualPath")#, vlpath.attrib("ActualPathAlt")]
          
                vlpath_new = VLPath()
                vlpath_new.PathName = vlpath.attrib("Name")
                vlpath_new.PhysJitter = vlpath.attrib("PhysJitter")
                vlpath_new.PhysLatency = vlpath.attrib("PhysicalLatency")
                vlpath_new.MaxSkew = vlpath.attrib("MaxSkew")
                vlpath_new.MaxPhysLatency = vlpath.attrib("MaxPhysLatency")
                vlpath_new.MaxPhysJitter = "99999.99"
                vlpath_new.Guid = 'a' + str(uuid4()) + 'a'
                vlpath_new.ExtGuid = vlpath.attrib("Guid")
                vlpath_new_elem: etree._Element = etree.Element(
                    VLPath.__name__, vlpath_new.toOrderedDict())
                destinationes_elem.append(vlpath_new_elem)

                hops_elem: etree._Element = buid_hops_elem(path)
                '''
                 #计算带宽，超过的不增加hops交换机端口的msgsize，不超过的增加msgsize
                if exceed_bandwidth(x3(vl_new_elem),x3(vlpath_new_elem),x3(hops_elem)) is True:
                    pathalt:str = vlpath.attrib("ActualPathAlt")
                    hops_elem = buid_hops_elem(pathalt)
                    #再次计算带宽并增加新hops交换机端口的msgsize
                    if exceed_bandwidth(x3(vl_new_elem),x3(vlpath_new_elem),x3(hops_elem),True) is True:
                        a:int = 0
                '''
                vlpath_new_elem.append(hops_elem)
               
            if len(x3(destinationes_elem).selectall(".//Hop")) > 0:
                destinationescollection.append(destinationes_elem)
            if len(x3(destinationescollection).selectall(".//Hop")) > 0:
                vl_new_elem.append(destinationescollection)
        if len(x3(vl_new_elem).selectall(".//Hop")) > 0:
            vls_elem.append(vl_new_elem)

    trafficaccounts_elem = etree.Element("TrafficPolicingAccounts")
    switchconfig_elem.append(trafficaccounts_elem)
    tpaccount_guid = str(uuid4())
    for vl in x3(vls_elem).selectall(".//VL"):
        tpacount = TPAccount()
        tpacount.ExtGuid = "123"
        tpacount.Guid = tpaccount_guid
        tpacount.MaxJitter = "1023.995"
        tpacount.MaxLineSize = str(int(vl.attrib("MaxFrameSize")) + 20)
        tpacount.MinBAG = vl.attrib("BAG")
        tpacount.TPAName = "VL{:0>5d}".format(int(vl.attrib("VLID")))
        tpacount_elem = etree.Element("TPAccount", tpacount.toOrderedDict())
        trafficaccounts_elem.append(tpacount_elem)
        VLCollection_elem = etree.Element("VLCollection")
        tpacount_elem.append(VLCollection_elem)

        vlref = VLRef()
        vlref.VLID = vl.attrib("VLID")
        vlref_elem = etree.Element("VLRef", vlref.toOrderedDict())
        VLCollection_elem.append(vlref_elem)

    print("Write to file: %s" % args.OUT_PATH)
    xml2file(switchconfig_elem, args.OUT_PATH)
    exit(0)
