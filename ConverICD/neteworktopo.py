import argparse
import os
import re
from sys import exit
from typing import Dict, List, Optional, Set, Tuple
from uuid import uuid4

from lxml import etree
from x3 import x3, x3_group, xml2file, xml2tree
import time
import re
import ConverICD
import common
from copy import copy, deepcopy
from RGW_ import icdfiles
from common.operation import fold_tuplelist
from VL_.swelemdefs import *
from VL_.swtopelemdefs import *
# sw_app_roots: List[x3] = []
# sw_hw_ip_table: Dict[str, str] = {}
UD = "undefine"
        
support_node_attri:Dict[str,List[str]] = dict()
support_node_attri["LRU"] = ["Name","ATA","EquipmentPosition","HwTableBankIndex","EdeSubscriberIndex"]
support_node_attri["RIU"] = ["Name","ATA","EquipmentPosition","HwTableBankIndex","EdeSubscriberIndex"]
support_node_attri["CCR"] = ["Name","ATA","EquipmentPosition"]
support_node_attri["ARS"] = ["Name","ATA","EquipmentPosition"]
support_node_attri["GPM"] = ["Name","ATA","EquipmentPosition","HwTableBankIndex","EdeSubscriberIndex"]
support_node_attri["ACS"] = ["Name","ATA","EquipmentPosition"]
support_node_attri["GPNSU"] = ["Name","ATA","EquipmentPosition","HwTableBankIndex","EdeSubscriberIndex","ATA","EquipmentPosition"]
support_node_attri["GPMSchedule"] = ["Name","ScheduleID"]
support_node_attri["ScheduleWindow"] = ["Name","WindowDuration"]

def buid_network_elem(icd_dir,icdreader,switnetcfg_root:x3):
    es_name_table,_= fetch_es_attri(icdreader)

    networktopo_root_elem = etree.Element("NetworkTopo") 
    networktopo_root_elem.set("RleaseDate",time.strftime('%d/%m/%Y %H:%M:%S',time.localtime(time.time()) ))
    networktopo_root_elem.set("ICDVerison",os.path.split(icd_dir)[-1])

    Switches_elem = etree.Element("Switches")
    networktopo_root_elem.append(Switches_elem)

    es_hwport_network_map = common.ngraph.fetch_hw_port_network(x3(switnetcfg_root))
    for swit in  x3(switnetcfg_root).selectall(".//Switch"):
        #适配BP缺少的属性
        for AswPhysPort in swit.selectall(".//AswPhysPort"):
            if swit.attrib("Network") == "" and AswPhysPort.attrib("Name") != "0":
                network = es_hwport_network_map[swit.attrib("Name") +"."+ AswPhysPort.attrib("Name")]
                swit._elem.set("Network", network)
            #Name 长度不能超过15个字符
            AswPhysPort._elem.set("Name", AswPhysPort.attrib("Name").replace("pio_",""))
        
        for AswPhysPort in swit.selectall(".//AswPhysPort"):
            #Speed 属性不包含Mbps
            AswPhysPort._elem.set("Speed", re.findall('\d+',AswPhysPort.attrib("Speed"))[0])
            if AswPhysPort.attrib("PriorityQueueDepth1") == "-1":
                  AswPhysPort._elem.set("PriorityQueueDepth1","256")
            if AswPhysPort.attrib("PriorityQueueDepth2") == "-1":
                  AswPhysPort._elem.set("PriorityQueueDepth2","256")
        #!or

        #补齐24个端口
        port_less = 25 - len(swit.selectall(".//AswPhysPort"))
        port_last = (swit).selectall(".//AswPhysPort")[-1]
        port_id = int(port_last.attrib("PortID"))
        while port_less > 0:
            aswport = deepcopy(port_last._elem)
            aswport.set("LinkedHwName","")
            aswport.set("LinkedHwPort","")
            aswport.set("Name","A664_PORT_ADD"+str(port_less))
            port_id = port_id + 1
            aswport.set("PortID",str(port_id))
            swit.select("AswPhysPorts")._elem.append(aswport)
            port_less = port_less-1

        Switch_elem = swit._elem
        Switches_elem.append(Switch_elem)
    #!for

    EndSystems_elem = etree.Element("EndSystems")
    networktopo_root_elem.append(EndSystems_elem)

    for endsys in  x3(switnetcfg_root).selectall(".//EndSystem"):
        EndSystem = EndSystem_Top()
        EndSystem.Name = endsys.attrib("Name")
        EndSystem.HwType = endsys.attrib("HwType")
        EndSystem_elem = etree.Element('EndSystem', EndSystem.toOrderedDict())
        EndSystems_elem.append(EndSystem_elem)
    
        es_elem = es_name_table[EndSystem.Name]
        for attri, value in es_elem.items():
            if attri == "Name":
                continue
            EndSystem_elem.set(attri, value)

        AesPhysPorts_elem = etree.Element('AesPhysPorts')
        EndSystem_elem.append(AesPhysPorts_elem)
      

        for aesphysport in endsys.selectall("AesPhysPorts//AesPhysPort"):
           AesPhysPort = ES_AesPhysPort_Top()
           AesPhysPort.Name = aesphysport.attrib("Name")
           AesPhysPort.Speed = re.findall('\d+',aesphysport.attrib("Speed"))[0] 
           AesPhysPort.Medium = aesphysport.attrib("Medium")
           AesPhysPort.MACAddress = aesphysport.attrib("MACAddress")
           AesPhysPort.Network = aesphysport.attrib("Network")
           AesPhysPort_elem = etree.Element('AesPhysPort', AesPhysPort.toOrderedDict())
           AesPhysPorts_elem.append(AesPhysPort_elem)

    return networktopo_root_elem

def fetch_es_attri(icdreader):
    es_name_table:Dict[str,etree.Element] = dict()
    gpm_name_schedule_table:Dict[str,List[etree.Element]] = dict()

    lrus_elems = etree.Element("LRUS")
    for fpath in icdreader._xmltype_fpathlist_dict["LRU"]:
        lru_root = x3(icdreader._xmlpuller.get(fpath).getroot())
        lru_elem = build_elem_attri(icdreader,lrus_elems,lru_root)
        es_name_table[lru_elem.get("Name")] = lru_elem

    rius_elems = etree.Element("RIUS")
    for fpath in icdreader._xmltype_fpathlist_dict["RIU"]:
        riu_root = x3(icdreader._xmlpuller.get(fpath).getroot())
        riu_elem = build_elem_attri(icdreader,rius_elems,riu_root)
        es_name_table[riu_elem.get("Name")] = riu_elem

    ccr_elems = etree.Element("CCR")
    for fpath in icdreader._xmltype_fpathlist_dict["CCR"]:
        ccr_root = x3(icdreader._xmlpuller.get(fpath).getroot())
        ccr_elem = build_elem_attri(icdreader,ccr_elems,ccr_root)
        es_name_table[ccr_elem.get("Name")] = ccr_elem
        
        for acs in ccr_root.selectall("ACS"):
            acs_elem = build_elem_attri(icdreader,ccr_elem,acs)
            es_name_table[ccr_elem.get("Name")+"."+acs_elem.get("Name")] = acs_elem

        for gpm in ccr_root.selectall("GPM"):
            gpm_elem = build_elem_attri(icdreader,ccr_elem,gpm)
            gpm_name = ccr_elem.get("Name")+"."+gpm_elem.get("Name")
            es_name_table[gpm_name] = gpm_elem
    
            for gpm_schedule in gpm.selectall("GPMSchedule"):
                schedule_elem = build_elem_attri(icdreader,gpm_elem,gpm_schedule)
                if gpm_name not in gpm_name_schedule_table:
                    gpm_name_schedule_table[gpm_name] = []
                gpm_name_schedule_table[gpm_name].append(schedule_elem)
                for schedule_window in gpm_schedule.selectall("ScheduleWindow"):
                    build_elem_attri(icdreader,schedule_elem,schedule_window)
                  
                    
    
    ars_elems = etree.Element("ARS")
    for fpath in icdreader._xmltype_fpathlist_dict["ARS"]:
        ars_root = x3(icdreader._xmlpuller.get(fpath).getroot())
        ars_elem = build_elem_attri(icdreader,ars_elems,ars_root)
        es_name_table[ars_elem.get("Name")] = ars_elem
    
    gpns_elems = etree.Element("GPNSUs")
    for fpath in icdreader.xmltype_fpathlist_dict["GPNSU"]:
        gpn_root = x3(icdreader._xmlpuller.get(fpath).getroot())
        gpn_elem = build_elem_attri(icdreader,gpns_elems,gpn_root)
        es_name_table[gpn_elem.get("Name")] = gpn_elem

    return es_name_table,gpm_name_schedule_table

def build_elem_attri(icdreader,parent_elem,node:x3):
    if node.tag not in support_node_attri:
        print("unsupport node type  " + node.tag)
        return None
    node_tag_elem = etree.Element(node.tag)
    parent_elem.append(node_tag_elem)

    support_attri = support_node_attri[node.tag]
    attri_list:List = []
    for attri, value in node._elem.items():
        if attri not in support_attri:
            continue
        node_tag_elem.set(attri, value)
        attri_list.append(attri)

    guiddef =  node.attrib("GuidDef",UD)
    if guiddef == UD:
        return node_tag_elem

    node_cls = icdreader.getclselem(guiddef)
    for attri, value in node_cls.items():
        if attri in attri_list:
            continue
        if attri not in support_attri:
            continue
        node_tag_elem.set(attri, value)
    
    return node_tag_elem


def xcreate_switch_physports(icdreader,sw_hw_ip_table,nettopo,sw_elem: x3, ccr_name: Optional[str] = None):
    ccr_linked_hwname_list:List[str] = []
    switch = Switch()
    if ccr_name:
        switch.Name = ccr_name + '.' + sw_elem.attrib("Name")
    else:
        switch.Name = sw_elem.attrib("Name")
    switch.Network = x3(icdreader.getclselem(
        sw_elem.attrib("GuidDef"))).attrib("Network","")
    if switch.Name not in sw_hw_ip_table.keys():
        print("No IpAddress Found in " + switch.Name)
        switch.IpAddress = ""
    else:
        switch.IpAddress = sw_hw_ip_table[switch.Name]
    # switch.IpAddress = sw_hw_ip_table[switch.Name]
    switch.Guid = str(uuid4())
    switch.ExtGuid = "123"
    switch_elem = etree.Element(Switch.__name__, switch.toOrderedDict())

    aswphysports_elem = etree.Element("AswPhysPorts")
    switch_elem.append(aswphysports_elem)

    # Add one internal port
    aswphysport = AswPhysPort()
    aswphysport.Name = "0"
    aswphysport.PortID = "0"
    aswphysport.LinkedHwName = switch.Name
    aswphysport.LinkedHwPort = "INTERNAL"
    aswphysport.Speed = "100"
    aswphysport.Medium = "COPPER"
    aswphysport.State = "ON"
    aswphysport.PriorityQueueDepth1 = "512"
    aswphysport.PriorityQueueDepth2 = "512"
    aswphysport.DwellTime = "-1"
    aswphysport.Guid = "1"
    aswphysport.ExtGuid = "123"
    aswphysport.CalculatedWatermark1 = "-1"
    aswphysport.CalculatedWatermark2 = "-1"

    aswphysport_elem = etree.Element(
        AswPhysPort.__name__, aswphysport.toOrderedDict())
    aswphysports_elem.append(aswphysport_elem)

    # Add all other REAL Physical Ports
    pattern = re.compile(r"(.*)_(\d*)$")
    for port in sw_elem.selectall("AswPhysPort") + sw_elem.selectall("AesPhysPort"):
        aswphysport = AswPhysPort()
        aswphysport.Name = port.attrib("Name")
        rematch = pattern.match(port.attrib("Name"))
        if rematch:
            aswphysport.PortID = str(
                int(rematch.group(2)))
        else:
            # aswphysport.PortID = port.attrib("Name").replace("pio_A664_PORT","")
            aswphysport.PortID = port.attrib("Name")[-2:].replace("T","")

        out_hw_list: List[str] = nettopo.out_hws(switch.Name)
        outport_hw_list = [(out_hw, nettopo.linkage(switch.Name, out_hw)["DstPort"])
                           for out_hw in out_hw_list if nettopo.linkage(switch.Name, out_hw)["SrcPort"] == port.attrib("Name")]
        if len(outport_hw_list) > 1:
            raise Exception("PORT LINKAGE ERROR!")
        lhw, lhw_port = outport_hw_list[0] if len(
            outport_hw_list) > 0 else ("", "")
        aswphysport.LinkedHwName = lhw
        ccr_linked_hwname_list.append(lhw)
        aswphysport.LinkedHwPort = lhw_port

        aswphysport_cls: x3 = x3(icdreader.getclselem(port.attrib("GuidDef")))
        aswphysport.Speed = aswphysport_cls.attrib("Speed")
        aswphysport.Medium = aswphysport_cls.attrib("Medium")
        aswphysport.State = aswphysport_cls.attrib("State")
        PriorityQueueDepth = port.attrib("PriorityQueueDepth")
        aswphysport.PriorityQueueDepth1 = "-1" if PriorityQueueDepth is None else PriorityQueueDepth.split(';')[0] 
        aswphysport.PriorityQueueDepth2 = "-1" if PriorityQueueDepth is None else PriorityQueueDepth.split(';')[-1] 
        CalculatedWatermark = port.attrib("CalculatedWatermark")
        aswphysport.CalculatedWatermark1 = "-1" if CalculatedWatermark is None else CalculatedWatermark.split(';')[0] 
        aswphysport.CalculatedWatermark2 = "-1" if CalculatedWatermark is None else CalculatedWatermark.split(';')[-1] 
        aswphysport.DwellTime = "-1"
        aswphysport.Guid = str(uuid.uuid4())
        aswphysport.ExtGuid = "123"

        aswphysport_elem = etree.Element(
            AswPhysPort.__name__, aswphysport.toOrderedDict())
        aswphysports_elem.append(aswphysport_elem)
    # !for
    return switch_elem ,ccr_linked_hwname_list


def xcreate_switches_linked_harw(icdreader,sw_hw_ip_table,nettopo) -> etree._Element:
    linked_hwname_list:List[str] = []
    switches_elem = etree.Element("Switches")
    for fpath in icdreader.xmltype_fpathlist_dict["CCR"]:
        ccr: x3 = x3(icdreader.get(fpath).getroot())
        for acs in ccr.selectall("ACS"):
            sw_elem, ccr_linked_hwname_list= xcreate_switch_physports(icdreader,sw_hw_ip_table,nettopo,
                acs, ccr.attrib("Name"))
            switches_elem.append(sw_elem)
            linked_hwname_list += ccr_linked_hwname_list

    for fpath in icdreader.xmltype_fpathlist_dict["ARS"]:
        ars: x3 = x3(icdreader.get(fpath).getroot())
        sw_elem, ars_linked_hwname_list = xcreate_switch_physports(icdreader,sw_hw_ip_table,nettopo,ars)
        switches_elem.append(sw_elem)
        linked_hwname_list += ars_linked_hwname_list

    for fpath in icdreader.xmltype_fpathlist_dict["GPNSU"]:
        ars: x3 = x3(icdreader.get(fpath).getroot())
        if "GPM" in ars.attrib("Name"):
            continue
        sw_elem, ars_linked_hwname_list = xcreate_switch_physports(icdreader,sw_hw_ip_table,nettopo,ars)
        switches_elem.append(sw_elem)
        linked_hwname_list += ars_linked_hwname_list
    #!for
    return switches_elem,linked_hwname_list


def xcreate_endsystems(icdreader,switch_linked_hwname_Set:Set[str]) -> etree._Element:
    endsystems_elem = etree.Element("EndSystems")
    riu_lru_name_dict:Dict[str,x3] = dict()
    for lru_class_file  in icdreader.xmltype_fpathlist_dict["RIU"] + icdreader.xmltype_fpathlist_dict["LRU"]:
           root: x3 = x3(icdreader.get(lru_class_file).getroot())
           riu_lru_name_dict[root.attrib("Name")] = root

    for link_name in switch_linked_hwname_Set:
        if link_name not in riu_lru_name_dict:
            continue
        riu = riu_lru_name_dict[link_name]
        endsystem = ES_EndSystem_Top()
        endsystem.Name = riu.attrib("Name") 
        endsystem.Guid = str(uuid.uuid4())
        endsystem.ExtGuid = "123"
        endsystem.HwType = riu.tag
        endsystem_elem = etree.Element(
            EndSystem.__name__, endsystem.toOrderedDict())
        aesphysicalports = etree.Element("AesPhysPorts")
        for port in riu.selectall("AesPhysPort"):
            aesphysicalport = ES_AesPhysPort()
            aesphysicalport.Name = port.attrib("Name")
            aesphysicalport.MACAddress = port.attrib("MACAddress", "-1")
            aesphysicalport.Guid = str(uuid.uuid4())
            aesphysicalport.ExtGuid = "123"

            aesphysicalport_cls: x3 = x3(
                icdreader.getclselem(port.attrib("GuidDef")))
            aesphysicalport.Medium = aesphysicalport_cls.attrib("Medium", "COPPER")
            aesphysicalport.Speed = aesphysicalport_cls.attrib("Speed", "100")
            aesphysicalport.Network = aesphysicalport_cls.attrib("Network", "Both")
            # print(port.attrib("GuidDef"))
            aesphysicalport_elem = etree.Element(
                AesPhysPort.__name__, aesphysicalport.toOrderedDict())
           
            aesphysicalports.append(aesphysicalport_elem)
            endsystem_elem.append(aesphysicalports)
            endsystems_elem.append(endsystem_elem)
    #!for
    for fpath in icdreader.xmltype_fpathlist_dict["CCR"]:
        ccr: x3 = x3(icdreader.get(fpath).getroot())
        for acs in ccr.selectall("ACS"):
            endsystem = ES_EndSystem_Top()
            endsystem.HwType = acs.tag
            endsystem.Name = '{}.{}'.format(
                ccr.attrib("Name"), acs.attrib("Name"))
            endsystem.Guid = str(uuid.uuid4())
            endsystem.ExtGuid = "123"
            endsystem_elem = etree.Element(
                EndSystem.__name__, endsystem.toOrderedDict())

            aesphysicalports = etree.Element("AesPhysPorts")
            aesphysicalport = ES_AesPhysPort()
            aesphysicalport.Name = "INTERNAL"
            aesphysicalport.Guid = str(uuid.uuid4())
            aesphysicalport.ExtGuid = "123"
            aesphysicalport.Medium = "COPPER"
            aesphysicalport.Speed = "100"
            aesphysicalport.MACAddress = acs.attrib("MACAddress")
            aesphysicalport_cls: x3 = x3(
                    icdreader.getclselem(acs.attrib("GuidDef")))
            aesphysicalport.Network = aesphysicalport_cls.attrib("Network", acs.attrib("Network"))
            aesphysicalport_elem = etree.Element(
                "AesPhysPort", aesphysicalport.toOrderedDict())
            aesphysicalports.append(aesphysicalport_elem)

            endsystem_elem.append(aesphysicalports)
            endsystems_elem.append(endsystem_elem)
    #!for
    for fpath in icdreader.xmltype_fpathlist_dict["ARS"]:
        ars: x3 = x3(icdreader.get(fpath).getroot())
        endsystem = ES_EndSystem_Top()
        endsystem.HwType = ars.tag
        endsystem.Name = ars.attrib("Name")
        endsystem.Guid = str(uuid.uuid4())
        endsystem.ExtGuid = "123"
        endsystem_elem = etree.Element(
            EndSystem.__name__, endsystem.toOrderedDict())

        aesphysicalports = etree.Element("AesPhysPorts")
        aesphysicalport = ES_AesPhysPort()
        aesphysicalport.Name = "INTERNAL"
        aesphysicalport.Guid = str(uuid.uuid4())
        aesphysicalport.ExtGuid = "123"
        aesphysicalport.Medium = "COPPER"
        aesphysicalport.Speed = "100"
        aesphysicalport.MACAddress = ars.attrib("MACAddress")
        aesphysicalport_cls: x3 = x3(
                    icdreader.getclselem(ars.attrib("GuidDef")))
        aesphysicalport.Network = aesphysicalport_cls.attrib("Network", ars.attrib("Network"))
        print(ars.attrib("GuidDef"))
        aesphysicalport_elem = etree.Element(
            "AesPhysPort", aesphysicalport.toOrderedDict())
        aesphysicalports.append(aesphysicalport_elem)

        endsystem_elem.append(aesphysicalports)
        endsystems_elem.append(endsystem_elem)
    #!for
    for fpath in icdreader.xmltype_fpathlist_dict["GPNSU"]:
        ars: x3 = x3(icdreader.get(fpath).getroot())
        if "GPM" in ars.attrib("Name"):
            continue
        ars: x3 = x3(icdreader.get(fpath).getroot())
        endsystem = ES_EndSystem_Top()
        endsystem.HwType = "ACS"
        endsystem.Name = ars.attrib("Name")
        endsystem.Guid = str(uuid.uuid4())
        endsystem.ExtGuid = "123"
        endsystem_elem = etree.Element(
            EndSystem.__name__, endsystem.toOrderedDict())

        aesphysicalports = etree.Element("AesPhysPorts")
        aesphysicalport = ES_AesPhysPort()
        aesphysicalport.Name = "INTERNAL"
        aesphysicalport.Guid = str(uuid.uuid4())
        aesphysicalport.ExtGuid = "123"
        aesphysicalport.Medium = "COPPER"
        aesphysicalport.Speed = "100"
        aesphysicalport.MACAddress = ars.attrib("MACAddress")
        aesphysicalport_cls: x3 = x3(
                    icdreader.getclselem(ars.attrib("GuidDef")))
        aesphysicalport.Network = aesphysicalport_cls.attrib("Network","-1")
        aesphysicalport_elem = etree.Element(
            "AesPhysPort", aesphysicalport.toOrderedDict())
        aesphysicalports.append(aesphysicalport_elem)

        endsystem_elem.append(aesphysicalports)
        endsystems_elem.append(endsystem_elem)

    for fpath in icdreader.xmltype_fpathlist_dict["CCR"]:
        ccr: x3 = x3(icdreader.get(fpath).getroot())
        for gpm in ccr.selectall("GPM"):
            endsystem = ES_EndSystem_Top()
            endsystem.HwType = gpm.tag
            endsystem.Name = ccr.attrib("Name") + '.' + gpm.attrib("Name")
            endsystem.Guid = str(uuid.uuid4())
            endsystem.ExtGuid = "123"
            endsystem_elem = etree.Element(
                EndSystem.__name__, endsystem.toOrderedDict())
            aesphysicalports = etree.Element("AesPhysPorts")
            for port in gpm.selectall("AesPhysPort"):
                aesphysicalport = ES_AesPhysPort()
                aesphysicalport.Name = port.attrib("Name")
                aesphysicalport.MACAddress = port.attrib("MACAddress")
                aesphysicalport.Guid = str(uuid.uuid4())
                aesphysicalport.ExtGuid = "123"

                aesphysicalport_cls: x3 = x3(
                    icdreader.getclselem(port.attrib("GuidDef")))
                aesphysicalport.Medium = aesphysicalport_cls.attrib("Medium")
                aesphysicalport.Speed = aesphysicalport_cls.attrib("Speed")
                aesphysicalport.Network = aesphysicalport_cls.attrib("Network")
                
                aesphysicalport_elem = etree.Element(
                    AesPhysPort.__name__, aesphysicalport.toOrderedDict())
                
                
                aesphysicalports.append(aesphysicalport_elem)
                endsystem_elem.append(aesphysicalports)
                endsystems_elem.append(endsystem_elem)
    #!for

    for fpath in icdreader.xmltype_fpathlist_dict["GPNSU"]:
        gpm: x3 = x3(icdreader.get(fpath).getroot())
        if "GPM" not in gpm.attrib("Name"):
            continue
        endsystem = ES_EndSystem_Top()
        endsystem.HwType = "GPM"
        endsystem.Name = gpm.attrib("Name")
        endsystem.Guid = str(uuid.uuid4())
        endsystem.ExtGuid = "123"
        endsystem_elem = etree.Element(
            EndSystem.__name__, endsystem.toOrderedDict())
        aesphysicalports = etree.Element("AesPhysPorts")
        for port in gpm.selectall("AesPhysPort"):
            aesphysicalport = ES_AesPhysPort()
            aesphysicalport.Name = port.attrib("Name")
            aesphysicalport.MACAddress = port.attrib("MACAddress")
            aesphysicalport.Guid = str(uuid.uuid4())
            aesphysicalport.ExtGuid = "123"

            aesphysicalport_cls: x3 = x3(
                icdreader.getclselem(port.attrib("GuidDef")))
            aesphysicalport.Medium = aesphysicalport_cls.attrib("Medium")
            aesphysicalport.Speed = aesphysicalport_cls.attrib("Speed")
            aesphysicalport.Network = aesphysicalport_cls.attrib("Network")
            
            aesphysicalport_elem = etree.Element(
                AesPhysPort.__name__, aesphysicalport.toOrderedDict())
            
            
            aesphysicalports.append(aesphysicalport_elem)
            endsystem_elem.append(aesphysicalports)
            endsystems_elem.append(endsystem_elem)

    return endsystems_elem


def buid_networktopo(icd_dir:str):

    icdreader: icdfiles.IcdReader = icdfiles.IcdReader(icd_dir)
    nettopo = icdfiles.NetworkTopo(icdreader.getphysgraph())

    sw_app_roots: List[x3] = [x3(xml2tree(fpath).getroot(
    )) for fpath in icdreader.xmltype_fpathlist_dict["SwitchApplication"]]

    gpnsu_roots: List[x3] = [x3(xml2tree(fpath).getroot(
    )) for fpath in icdreader.xmltype_fpathlist_dict["GPNSU"]]
    sw_bp_list = [sw_root.attrib("Name") for sw_root in list(filter(lambda x: "GPM" not in x.attrib("Name"),gpnsu_roots))]

    gpnsu_app_roots: List[x3] = [x3(xml2tree(fpath).getroot(
    )) for fpath in icdreader.xmltype_fpathlist_dict["HostedFunction"]]
    sw_app_roots.extend(list(filter(lambda x: x.attrib("Hardware") in sw_bp_list,gpnsu_app_roots)))



    sw_hw_ip_table: Dict[str, str] = dict(
        (root.attrib("Hardware"), root.attrib("IpAddress")) for root in sw_app_roots)

    switchconfig_elem = etree.Element("NetworkTopo")

    # create switches
    switches_elem,switch_linked_hwname_list = xcreate_switches_linked_harw(icdreader,sw_hw_ip_table,nettopo)
    switchconfig_elem.append(switches_elem)
    # create endsystems
    switchconfig_elem.append(xcreate_endsystems(icdreader,set(switch_linked_hwname_list)))
    return buid_network_elem(icd_dir,icdreader,switchconfig_elem)
