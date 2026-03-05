import argparse
import os
import re
from sys import exit
from typing import Dict, List, Optional, Set, Tuple
from uuid import uuid4

from lxml import etree
from x3 import x3, x3_group, xml2file, xml2tree

from RGW_ import icdfiles
UD = "undefine"
        
support_node_attri:Dict[str,List[str]] = dict()
support_node_attri["LRU"] = ["Name","ATA","EquipmentPosition"]
support_node_attri["RIU"] = ["Name","ATA","EquipmentPosition"]
support_node_attri["CCR"] = ["Name","ATA","EquipmentPosition"]
support_node_attri["ARS"] = ["Name","ATA","EquipmentPosition"]
support_node_attri["GPM"] = ["Name","ATA","EquipmentPosition"]
support_node_attri["ACS"] = ["Name","ATA","EquipmentPosition"]
support_node_attri["GPMSchedule"] = ["Name","MajorTimeFrame","ScheduleID",]
support_node_attri["ScheduleWindow"] = ["Name","WindowDuration"]

def buid_schedule(icdreader, gpm_app_dict, schedule_outpath:str):
    if icdreader._guid_fpath_dict is None:
        gpm_name_schedule_table:Dict[str,List[etree.Element]] = dict()
        for gpm_name in gpm_app_dict:
            if gpm_name not in gpm_name_schedule_table:
                gpm_name_schedule_table[gpm_name] = []
            
                schedule_elem = cra(gpm_name, gpm_app_dict)
                gpm_name_schedule_table[gpm_name].append(schedule_elem)
                
    else:    
        _,gpm_name_schedule_table= fetch_es_attri(icdreader, gpm_app_dict)
    schedule_root_elem = etree.Element("GPMSchedules")
    for gpm_name,shedule_list in gpm_name_schedule_table.items():
        gpm_elem = etree.Element("GPM")
        gpm_elem.set("Name",gpm_name)
        schedule_root_elem.append(gpm_elem)
        for schedule_elem in shedule_list:
            gpm_elem.append(schedule_elem)
    print("writing xml {}...".format(schedule_outpath))
    xml2file(schedule_root_elem, schedule_outpath)

def fetch_es_attri(icdreader, gpm_app_dict):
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
    
    for fpath in icdreader.xmltype_fpathlist_dict["GPNSU"]:
        gpm = x3(icdreader._xmlpuller.get(fpath).getroot())
        if "GPM" not in gpm.attrib("Name"):
            continue
        gpm_name = gpm.attrib("Name")
        if gpm_name not in gpm_name_schedule_table:
            gpm_name_schedule_table[gpm_name] = []
        
        if len(gpm.selectall("GPMSchedule")) == 0:
            schedule_elem = cra(gpm_name, gpm_app_dict)
            gpm_name_schedule_table[gpm_name].append(schedule_elem)
            continue
        
        for gpm_schedule in gpm.selectall("GPMSchedule"):
            schedule_elem = build_elem_attri(icdreader,gpm_elem,gpm_schedule)
            gpm_name_schedule_table[gpm_name].append(schedule_elem)
            for schedule_window in gpm_schedule.selectall("ScheduleWindow"):
                build_elem_attri(icdreader,schedule_elem,schedule_window)

    return es_name_table,gpm_name_schedule_table

def cra(gpm_name:str, gpm_app_dict):
    schedule_elem = etree.Element("GPMSchedule")
    schedule_elem.set("Name", "Schedule0")

    MajorTimeFrame = min([int(float(app.attrib("Period"))) for app in gpm_app_dict[gpm_name]])
    if MajorTimeFrame == -1:
        MajorTimeFrame = 100

    schedule_elem.set("MajorTimeFrame", str(MajorTimeFrame))
    schedule_elem.set("ScheduleID", "0")

    spareTime = MajorTimeFrame
    
    for app in gpm_app_dict[gpm_name]:
        ScheduleWindow = etree.Element("ScheduleWindow")
        ScheduleWindow.set("Name", app.attrib("Name"))
        ComputeTime = int(float(app.attrib("ComputeTime")))
        if ComputeTime == -1:
            ComputeTime = 15
        spareTime = spareTime - ComputeTime
        ScheduleWindow.set("WindowDuration", str(ComputeTime))
        schedule_elem.append(ScheduleWindow)
    if spareTime < 0:
        print("App ComputeTime exceed MajorTimeFrame in " + gpm_name)
    else:
        ScheduleWindow = etree.Element("ScheduleWindow")
        ScheduleWindow.set("Name", "SPARE")
        ScheduleWindow.set("WindowDuration", str(spareTime))
        schedule_elem.append(ScheduleWindow)

    return schedule_elem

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

def output_schedule(icd_dir:str, app_path:str, schedule_path:str):
    icdreader: icdfiles.IcdReader = icdfiles.IcdReader(icd_dir)
    gpm_app_dict:Dict[str, List[x3]] = dict()
    appinfoXmlroot = x3(xml2tree(app_path).getroot())
    for app in appinfoXmlroot.selectall("Application"):
        if app.attrib("ComputeTime") is None:
            continue
        gpm_name = app.attrib("Hardware")
        if gpm_name not in gpm_app_dict:
            gpm_app_dict[gpm_name] = []
        gpm_app_dict[gpm_name].append(app)

    buid_schedule(icdreader, gpm_app_dict, schedule_path)
