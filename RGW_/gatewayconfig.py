'''
@Description: In User Settings Edit
@Author: your name
@Date: 2019-09-01 13:32:16
@LastEditTime: 2019-10-17 22:50:17
@LastEditors: Please set LastEditors
'''
#
#                             ==(W{==========-      /===-
#                               ||  (.--.)         /===-_---~~~~~~~~~------____
#                               | \_,|**|,__      |===-~___                _,-'
#                  -==\\        `\ ' `--'   ),    `//~\\   ~~~~`---.___.-~~
#              ______-==|        /`\_. .__/\ \    | |  \\           _-~`
#        __--~~~  ,-/-==\\      (   | .  |~~~~|   | |   `\        ,'
#     _-~       /'    |  \\     )__/==0==-\<>/   / /      \      /
#   .'        /       |   \\      /~\___/~~\/  /' /        \   /'
#  /  ____  /         |    \`\.__/-~~   \  |_/'  /          \/'
# /-'~    ~~~~~---__  |     ~-/~         ( )   /'        _--~`
#                   \_|      /        _) | ;  ),   __--~~
#                     '~~--_/      _-~/- |/ \   '-~ \
#                    {\__--_/}    / \\_>-|)<__\      \
#                    /'   (_/  _-~  | |__>--<__|      |
#                   |   _/) )-~     | |__>--<__|      |
#                   / /~ ,_/       / /__>---<__/      |
#                  o-o _//        /-~_>---<__-~      /
#                  (^(~          /~_>---<__-      _-~
#                 ,/|           /__>--<__/     _-~
#              ,//('(          |__>--<__|     /                  .----_
#             ( ( '))          |__>--<__|    |                 /' _---_~\
#          `-)) )) (           |__>--<__|    |               /'  /     ~\`\
#         ,/,'//( (             \__>--<__\    \            /'  //        ||
#       ,( ( ((, ))              ~-__>--<_~-_  ~--____---~' _/'/        /'
#     `~/  )` ) ,/|                 ~-_~>--<_/-__       __-~ _/
#   ._-~//( )/ )) `                    ~~-'_/_/ /~~~~~~~__--~
#    ;'( ')/ ,)(                              ~~~~~~~~~~
#   ' ') '( (/
#     '   '  `
import glob
import math
import os
import re
import time
from copy import copy, deepcopy
from typing import (Any, Dict, FrozenSet, Hashable, Iterator, List, NamedTuple,
                    Optional, Set, Tuple)

from lxml import etree
from quixote.core import qlog
from x3 import x3, xml2file
from RGW_.icdfiles import IcdReader
from common.operation import recursive_parent
import tools
from tools import xmlelempuller, xmlpuller

from .gatewayconfigelemdefs import *

"""
    1、A429MsgRx节点对应RGW_A429_In的dS节点
    1、A429Msgtx节点对应RGW_664_In的低速port
    2、A664MsgTx 对应RGW_A429_In下的A664Message
    3、dport不变Port_ID不变
    <A429MsgRx Name="RGW_01_A429_In.HF_ISIS.po429_O1Port_Data_50.po429_O1Channel_Data_50.L155_Maintenance_Data_1" Message_Length="4" Msg_ID="1889" Processing_Period="50" Tx_Rx="Rx">
        <Msg_DS_List DS_Byte_Offset="0" Data_Set_ID="1089"/>
        <Msg_Port Port_ID="1002"/>
        <Msg_UDC Freshness_Period="50" LABEL="0155o" SDI_Filter="3" SSM_Check="0"/>
      </A429MsgRx>

"""


class GatewayConfig():
    def __init__(self, *, version: str, outpath: str, icddir: str, rgwdir: str,vlpath:str,\
        digitalto_path:str,analogio_path:str):
        super().__init__()

        self.version: str = version
        self._path: str = outpath
        self._vlpath:str = vlpath
        self.msg_ID: int = 1000
        self.current_rdiu:str = ""
        self.dataset_ID: int = 1
        self.parameter_ID: int = 1
        self.xmllist: List[str] = glob.glob(
            "{}/**/*.xml".format(rgwdir), recursive=True)
        self.Icdreader: IcdReader = IcdReader(icddir)
        self.vl_portref_guid_table:Dict[str,x3] = self.fetch_vl_chportref(vlpath)
        self.digitalio_table:Dict[str,x3] = self.fetch_digitalio(digitalto_path)
        self.analogio_table:Dict[str,x3] = self.fetch_analogio(analogio_path)
        logical_xmls:List[str] = self.Icdreader._xmltype_fpathlist_dict["LogicalBuses"]
        hf_xmls:List[str] = self.Icdreader._xmltype_fpathlist_dict["HostedFunction"]
        self.hwport_linked_rdiu_port:Dict[str,Dict[str,str]] = self.fetch_hwport_linked_rdiu_port(logical_xmls)
        self.lruport_linked_rdiuports = self.fetch_hwport_rdiuports_link(logical_xmls)
        self.a429port_to_a429ports = self.fetch_a429_to_a429_port(hf_xmls)

    def fetch_a429_to_a429_port(self, hf_xmls:List[str]):
        i = 1
        a429port_to_a429ports: Dict[str, str] = dict()
        for xml in hf_xmls:
            root = x3(xmlpuller.get(xml).getroot())
            rps = root.selectall(".//A429Port/RP")
            for rp in rps:
                pub_ref = rp.select("Pub_Ref")
                if pub_ref is None:
                    continue
                pub = self.Icdreader.getelem(rp.select("Pub_Ref").attrib("SrcGuid"))
                if pub is None:
                    continue
                dport = recursive_parent(x3(pub), tags="A429Port")
                if dport is None:
                    continue
                rport_phy = rp.parent().attrib("Physical")
                dport_phy = dport.attrib("Physical")
                if rport_phy not in self.lruport_linked_rdiuports or dport_phy not in self.lruport_linked_rdiuports:
                    continue
                if self.lruport_linked_rdiuports[rport_phy][0] == self.lruport_linked_rdiuports[dport_phy][0]:
                    continue
                if self.lruport_linked_rdiuports[rport_phy][0].split(".")[0] != self.lruport_linked_rdiuports[dport_phy][0].split(".")[0]:
                    continue
                
                a429port_to_a429ports[x3(pub).attrib("Guid")] = self.lruport_linked_rdiuports[rport_phy][0]

                # tx = dport.getroot().attrib("Name") + "." + dport.attrib("Name")+ " [" + ' '.join(self.lruport_linked_rdiuports[dport_phy]) + "]"
                # rx = rp.getroot().attrib("Name") + "." + rp.parent().attrib("Name") + " [" + ' '.join(self.lruport_linked_rdiuports[rport_phy]) + "]"
                # print(str(i) + " " + tx + " -> " + rx)
                i += 1

                # print(pub_ref.attrib("SrcName"))
        return a429port_to_a429ports
    
    def fetch_hwport_rdiuports_link(self,logical_xmls:List[str]):
        lruport_linked_rdiuports: Dict[str, List] = dict()
        if logical_xmls is None:
            return lruport_linked_rdiuports

        for lg_xml in logical_xmls:
            lg_root = x3(xmlpuller.get(lg_xml).getroot())
            for lb in lg_root.selectall(".//LB").filter(lambda x: x.attrib("PhysProtocolType") in ["A429"]):
                lru_lb_portref_array = []
                rdiu_lb_portref_array = []
                for portref in lb.selectall(".//Port_Ref"):
                    physport = self.get_physport(portref)
                    if physport is None:
                        continue
                    if x3(physport).getroot().tag == "RIU":
                        rdiu_lb_portref_array.append(portref)
                    else:
                        lru_lb_portref_array.append(portref)
                #!for
                for hw_port in lru_lb_portref_array:
                    port_name = hw_port.attrib("Name")
                    for rdiu_port in rdiu_lb_portref_array:
                        rdiu_port_name = rdiu_port.attrib("Name")
                        if port_name not in lruport_linked_rdiuports:
                            lruport_linked_rdiuports[port_name] = []
                        lruport_linked_rdiuports[port_name].append(rdiu_port_name)
                #!for
            #!for
        #!for
        return lruport_linked_rdiuports


    def get_physport(self, lb_portref):
        port_guid = lb_portref.attrib("Guid")
        if port_guid is None:
            return None
        physport = self.Icdreader.getelem(port_guid)
        if physport is None:
            return None
        return physport
    
    def fetch_hwport_linked_rdiu_port(self,logical_xmls:List[str]):
        hw_linked_rdiu_port:Dict[str,Dict[str,str]] = dict()
        for lg_xml in logical_xmls:
            lg_root = x3(xmlpuller.get(lg_xml).getroot())
            for lb in lg_root.selectall(".//LB"):
                rdius = lb.selectall(".//Port_Ref").filter(lambda x: x.attrib("Name") in self.digitalio_table or  x.attrib("Name") in self.analogio_table)
                ex_devics = lb.selectall(".//Port_Ref").filter(lambda x: x.attrib("Name") not in self.digitalio_table and   x.attrib("Name") not in self.analogio_table)
                for hw_port in ex_devics:
                    hw_name = hw_port.attrib("Name")
                    for rdiu in rdius:
                        if hw_name not in hw_linked_rdiu_port:
                            hw_linked_rdiu_port[hw_name] = dict()
                        hw_linked_rdiu_port[hw_name][rdiu.attrib("Name").split(".")[0]] = rdiu.attrib("Name")
        return hw_linked_rdiu_port

    def fetch_digitalio(self,digitalto_path:str):
        xml_root = x3(xmlpuller.get(digitalto_path).getroot())
        digitalio_table:Dict[str,x3] = dict()
        digital_ports = xml_root.selectall(".//A429Port") + xml_root.selectall(".//A825Port") + xml_root.selectall(".//RS422Port")
        for digital_port in digital_ports:
            digitalio_table[digital_port.attrib("Port_Name")] = digital_port.attrib("Port_ID")
        return digitalio_table

    def fetch_analogio(self,analogio_path:str):
        xml_root = x3(xmlpuller.get(analogio_path).getroot())
        analogio_table:Dict[str,x3] = dict()
        analog_ports = xml_root.selectall(".//AnalogPort") + xml_root.selectall(".//DISCPort")
        for analog_port in analog_ports:
            analogio_table[analog_port.attrib("Port_Name")] = analog_port.attrib("Port_ID")
        return analogio_table

    def fetch_vl_chportref(self,vlpath:str):
        vl_root = x3(xmlpuller.get(vlpath).getroot())
        vl_portref_guid_table:Dict[str,x3] = dict()
        Port_Refs = vl_root.selectall(".//Port_Ref")
        for Port_Ref in Port_Refs:
            vl_portref_guid_table[Port_Ref.attrib("Guid")] = Port_Ref
        return vl_portref_guid_table

    def update(self) -> bool:

        gateway_elem = self.xcreate_gateway_config()
        verison_info_elem = self.xcreate_verison_info()
        gateway_elem.append(verison_info_elem)

        xml_root_elem_list: Dict[str,
                                 List[etree._Element]] = self.fetch_xmlroot()
        for rdiu, root_list in xml_root_elem_list.items():
            self.current_rdiu = rdiu
            self.a429_port_ID: int = 1000
            self.a825_port_ID: int = 2000
            self.analog_port_ID: int = 5000

            gateway_rdiu = root_list[0].get('Hardware')
            if gateway_rdiu is None:
                continue

            unit_elem = self.xcreate_unit(gateway_rdiu)
            msgs_elem = self.xcreate_message()
            parms_elem = self.xcreate_parameters()
            datasets_elem = self.xcreate_datasets()
            msgrx_elem_list: List[etree._Element] = list()
            DS_Param_List: List[etree._Element] = list()
            datset_list: List[etree._Element] = list()
            msgrx_elem_list, DS_Param_List, datset_list = self.xcreate_gateway_elem(
                root_list)

            for msgrx in msgrx_elem_list:
                msgs_elem.append(msgrx)
            for ds_param in DS_Param_List:
                parms_elem.append(ds_param)
            for daset in datset_list:
                datasets_elem.append(daset)

            unit_elem.append(msgs_elem)
            unit_elem.append(datasets_elem)
            unit_elem.append(parms_elem)

            gateway_elem.append(unit_elem)

        print("writing  {}...".format(self._path))
        xml2file(gateway_elem, self._path)
        return True

    def fetch_xmlroot(self)->Dict[str, List[etree._Element]]:
        root_list: Dict[str, List[etree._Element]] = dict()
        for xml in self.xmllist:
            root_elem = xmlpuller.get(xml).getroot()
            rdiu = root_elem.get('Hardware')
            if rdiu not in root_list:
                root_list[rdiu] = []
            root_list[rdiu].append(root_elem)
        return root_list

    def fetch_a664_rxportid_invl(self,a664port):
        a664msg_guid = a664port.attrib("Guid")
        if a664msg_guid not in self.vl_portref_guid_table:
            qlog.info("can't find guid in vl {}".format(a664msg_guid))
            return "-1"
        rx_port_invl = self.vl_portref_guid_table[a664msg_guid]
        rx_port_id = rx_port_invl.parent().attrib("ID")
        return rx_port_id

    def fetch_a664_txportid_invl(self,a664port):
        a664msg_guid = a664port.attrib("Guid")
        if a664msg_guid not in self.vl_portref_guid_table:
            qlog.info("can't find guid in vl {}".format(a664msg_guid))
            return "-1"
        tx_port_invl = self.vl_portref_guid_table[a664msg_guid]
        tx_port_id = tx_port_invl.parent().attrib("ID")
        return tx_port_id

    def xcreate_rgwrs422_elems(self, xml_root: etree._Element):
        msglist: List[etree._Element] = list()
        ds_param_List: List[etree._Element] = list()
        dataset_List: List[etree._Element] = list()

        a664port_list: List[x3] = x3(xml_root).selectall(
            "HFQueuingPort").toarray()
        a664port_list.extend(x3(xml_root).selectall("HFSamplingPort"))
        for a664port in a664port_list:
            for a664msg_rgw in a664port.selectall("A664Message"):
            
                tx_port_id = self.fetch_a664_txportid_invl(a664port)
                a664msg_tx_gw = self.xcreate_a4664msgtx(a664msg_rgw, a664port)
                msg_port_elem = self.xcreate_msg_port(tx_port_id)
                msg_ds_list: List[etree._Element] = list()
                blocktype: bool = False
                if a664msg_rgw.attrib("MsgDataProtocolType") == "A429 Block":
                    blocktype = True
                if blocktype == False:
                    for a664_ds in a664msg_rgw.selectall("DS"):
                        if a664_ds.attrib('Name')[:3] != "FSS":
                            self.dataset_ID += 1
                            if blocktype is False:
                                msg_rs422_rx_elem = self.xcreate_rs422msgrx(a664_ds, self.dataset_ID)
                            else:
                                pass#msga429_rx_elem = self.xcreate_a429msgblkrx(a664_ds, self.dataset_ID)
                            msglist.append(msg_rs422_rx_elem)

                            DS_Param_List_1 = self.xcreate_DS_param_list(
                                self.dataset_ID)
                                
                            RS422Word = a664_ds.select(".//RS422Word")
                            datase_elem = self.xcreate_RS422_dataset(
                                msg_rs422_rx_elem.get("Name"), self.dataset_ID,RS422Word.attrib("RS422WordSize"))
                            dataset_List.append(datase_elem)

                            self.dataset_ID += 1
                            msg_ds_list_elem = self.xcreate_msg_DS_list_a664msg(a664_ds,
                                self.dataset_ID)
                            msg_ds_list.append(msg_ds_list_elem)
                            DS_Param_List_2 = self.xcreate_DS_param_list(
                                self.dataset_ID)
                            ds_param_elem = self.xcreate_RS422_parameter(
                                msg_rs422_rx_elem.get("Name"),RS422Word.attrib("RS422WordSize"))
                            ds_param_elem.set("Data_Size",RS422Word.attrib("RS422WordSize"))
                            ds_param_elem.append(DS_Param_List_1)
                            ds_param_elem.append(DS_Param_List_2)
                            ds_param_List.append(ds_param_elem)
                            size = int(a664_ds.attrib("DataSetSize"))*8
                            datase_elem = self.xcreate_RS422_dataset(
                                a664msg_tx_gw.get("Name"), self.dataset_ID,str(size))
                            dataset_List.append(datase_elem)
                    for msg_ds in list(reversed(msg_ds_list)):
                        a664msg_tx_gw.append(msg_ds)
                    a664msg_tx_gw.append(msg_port_elem)
                    msglist.append(a664msg_tx_gw)
        return msglist, ds_param_List, dataset_List


    def xcreate_rgwa429_elems(self, xml_root: etree._Element):
        msglist: List[etree._Element] = list()
        ds_param_List: List[etree._Element] = list()
        dataset_List: List[etree._Element] = list()

        a664port_list: List[x3] = x3(xml_root).selectall(
            "HFQueuingPort").toarray()
        a664port_list.extend(x3(xml_root).selectall("HFSamplingPort"))
        for a664port in a664port_list:
            for a664msg_rgw in a664port.selectall("A664Message"):
            
                tx_port_id = self.fetch_a664_txportid_invl(a664port)
                a664msg_tx_gw = self.xcreate_a4664msgtx(a664msg_rgw, a664port)
                msg_port_elem = self.xcreate_msg_port(tx_port_id)
                msg_ds_list: List[etree._Element] = list()

                blocktype: bool = False
                if a664msg_rgw.attrib("MsgDataProtocolType") == "A429 Block":
                    blocktype = True
                # srcguid =  a664msg_rgw.select(".//Copy_Ref").attrib("SrcGuid")
                # if self.Icdreader.getelem(srcguid).tag == "A429Channel":
                #     blocktype = True

                if 1:
                    for a664_ds in a664msg_rgw.selectall("DS"):
                        if a664_ds.attrib('Name')[:3] != "FSS":
                            datatype = False
                            srcguid =  a664_ds.select(".//Copy_Ref").attrib("SrcGuid")
                            if self.Icdreader.getelem(srcguid).tag == "A429Channel":
                                datatype = True
                            self.dataset_ID += 1
                            if blocktype is True and datatype is True:
                                msga429_rx_elem = self.xcreate_a429msgblkrx(a664_ds, self.dataset_ID)
                            else:
                                msga429_rx_elem = self.xcreate_a429msgrx(a664_ds, self.dataset_ID)
                            msglist.append(msga429_rx_elem)

                            
                            size = str(int(a664_ds.attrib("DataSetSize"))*8)

                            DS_Param_List_1 = self.xcreate_DS_param_list(
                                self.dataset_ID)
                            datase_elem = self.xcreate_dataset(
                                msga429_rx_elem.get("Name"), self.dataset_ID, size)
                            dataset_List.append(datase_elem)

                            if srcguid in self.a429port_to_a429ports:
                                self.dataset_ID += 1
                                label = x3(msga429_rx_elem).select("Msg_UDC").attrib("LABEL")
                                name = a664_ds.attrib("Name")
                                print(name)
                                period = a664port.attrib("RefreshPeriod")
                                port_id = self.digitalio_table[self.a429port_to_a429ports[srcguid]]

                                msga429_tx_elem_fromrx = self.xcreate_a429msgtx_fromrx(name, period, self.dataset_ID, label, port_id)
                                msglist.append(msga429_tx_elem_fromrx)

                                DS_Param_List_1_tx = self.xcreate_DS_param_list(
                                    self.dataset_ID)
                                datase_elem = self.xcreate_dataset(
                                    msga429_tx_elem_fromrx.get("Name"), self.dataset_ID, size)
                                dataset_List.append(datase_elem)

                            self.dataset_ID += 1
                            msg_ds_list_elem = self.xcreate_msg_DS_list_a664msg(a664_ds,
                                self.dataset_ID)
                            msg_ds_list.append(msg_ds_list_elem)
                            DS_Param_List_2 = self.xcreate_DS_param_list(
                                self.dataset_ID)
                            ds_param_elem = self.xcreate_parameter(
                                msga429_rx_elem.get("Name"), size)
                            ds_param_elem.append(DS_Param_List_1)
                            if srcguid in self.a429port_to_a429ports:
                                ds_param_elem.append(DS_Param_List_1_tx)
                            ds_param_elem.append(DS_Param_List_2)
                            ds_param_List.append(ds_param_elem)
                            datase_elem = self.xcreate_dataset(
                                a664msg_tx_gw.get("Name"), self.dataset_ID, size)
                            dataset_List.append(datase_elem)
                    for msg_ds in list(reversed(msg_ds_list)):
                        a664msg_tx_gw.append(msg_ds)
                    a664msg_tx_gw.append(msg_port_elem)
                    msglist.append(a664msg_tx_gw)
        return msglist, ds_param_List, dataset_List

    def xcreate_rgwa825_elems(self, xml_root: etree._Element):
        msglist: List[etree._Element] = list()
        ds_param_List: List[etree._Element] = list()
        dataset_List: List[etree._Element] = list()

        canport_dict:Dict[str,x3] = dict()
        for canport in x3(xml_root).selectall("CANPort"):
            canport_dict[canport.attrib("Guid")] = canport

        a664port_list: List[x3] = x3(xml_root).selectall(
            "HFQueuingPort").toarray()
        a664port_list.extend(x3(xml_root).selectall("HFSamplingPort"))
        for a664port in a664port_list:
            canport_id = a664port.select(".//Gateway_Ref").attrib("SrcGuid")
            for a664msg_rgw in a664port.selectall(".//A664Message"):
           
                msg_id = canport_dict[canport_id].attrib("MessageID")
                tx_port_id = self.fetch_a664_txportid_invl(a664port)
                a664msg_tx_elem = self.xcreate_a4664msgtx(a664msg_rgw, a664port)
                msg_port_elem = self.xcreate_msg_port(tx_port_id)
                msg_ds_list: List[etree._Element] = list()
                for a664_ds in a664msg_rgw.selectall("DS"):
                    if a664_ds.attrib('Name')[:3] != "FSS":
                        self.dataset_ID += 1
                        msga825_rx_elem = self.xcreate_a825msgrx(a664_ds, self.dataset_ID,msg_id)
                        msglist.append(msga825_rx_elem)

                        DS_Param_List_1 = self.xcreate_DS_param_list(
                            self.dataset_ID)
                        datase_elem = self.xcreate_dataset(
                            msga825_rx_elem.get("Name"), self.dataset_ID)
                        dataset_List.append(datase_elem)

                        self.dataset_ID += 1
                        msg_ds_list_elem = self.xcreate_msg_DS_list_a664msg(a664_ds,
                            self.dataset_ID)
                        msg_ds_list.append(msg_ds_list_elem)

                        DS_Param_List_2 = self.xcreate_DS_param_list(
                            self.dataset_ID)
                        ds_param_elem = self.xcreate_parameter(
                            msga825_rx_elem.get("Name"))
                        ds_param_elem.append(DS_Param_List_1)
                        ds_param_elem.append(DS_Param_List_2)
                        ds_param_List.append(ds_param_elem)
                        datase_elem = self.xcreate_dataset(a664msg_tx_elem.get(
                            "Name"), DS_Param_List_2.get("Data_Set_ID"))
                        dataset_List.append(datase_elem)

                    for msg_ds in list(reversed(msg_ds_list)):
                        a664msg_tx_elem.append(msg_ds)
                    a664msg_tx_elem.append(msg_port_elem)
                    msglist.append(a664msg_tx_elem)
        return msglist, ds_param_List, dataset_List

    def port_parent(self, subelem: x3) -> Optional[x3]:
        """Recursively get parent element to root if not found supported ports type
        """
        def port_parent_internal(elem: x3) -> Optional[x3]:
            if elem.tag in frozenset(['HFQueuingPort', 'HFSamplingPort', 'A653SamplingPort', 'A653QueuingPort',
                                      'A429Port', 'RS422Port', 'CANPort', 'AnalogPort']):
                return elem
            if elem.parent() != None:
                return port_parent_internal(elem.parent())
            else:
                return None

        port = port_parent_internal(subelem)
        if port is None:
            qlog.error("port parent not found {}".format(
                {"elem": subelem.attrib("Guid")}))
            return None
        return port


    def xcreate_rgwa664_elems(self, xml_root: etree._Element):
        msglist: List[etree._Element] = list()
        ds_param_List: List[etree._Element] = list()
        dataset_List: List[etree._Element] = list()
       
        a664_port_guid_dict: Dict[str, x3] = dict()
        a664_port_list: List[x3] = [Dataflow_Ref.parent() for Dataflow_Ref in x3(
            xml_root).selectall(".//Dataflow_Ref")]
        for a664port in a664_port_list:
            guid = a664port.attrib('Guid')
            a664_port_guid_dict[guid] = a664port
           

        gateway_ref_lowport_dict:Dict[str,List[x3]] = dict()
        for gateway_ref in x3(xml_root).selectall(".//Gateway_Ref"):
            srcguid = gateway_ref.attrib('SrcGuid')
            if srcguid not in gateway_ref_lowport_dict:
                gateway_ref_lowport_dict[srcguid] = []
            gateway_ref_lowport_dict[srcguid].append(gateway_ref.parent())

        guid_dataset_id_dict:Dict[str,int] = dict()
        for gateway_guid,lowspeed_port_list in gateway_ref_lowport_dict.items():
            a664port = a664_port_guid_dict[gateway_guid]
          
            a664port_guid_inicd = a664port.select(".//Dataflow_Ref").attrib("SrcGuid")
            a664port_inicd = x3(self.Icdreader.getelem(a664port_guid_inicd))
            a664port_cls_guid = a664port_inicd.attrib("GuidDef")
            a664port_cls_inicd = x3(self.Icdreader.getclselem(a664port_cls_guid))
            a66smsg_icd = a664port_inicd.select(".//A664Message")
            cls_a664msg_icd = self.Icdreader.getclselem(a66smsg_icd.attrib("GuidDef"))

            a429block = False
            if x3(cls_a664msg_icd).attrib("MsgDataProtocolType") == "A429 Block":
                a429block = True

            a664msg_rx = self.xcreate_a4664msgrx(a664port,a664port_inicd,a664port_cls_inicd)
            rx_port_id = self.fetch_a664_rxportid_invl(a664port)

            msg_port_elem = self.xcreate_msg_port(rx_port_id)

            a4664msgrx_ds_list: List[etree._Element] = list()
            # total_dataset_size:int = 8
            copyRefGuid_dict:Dict[str, str] = dict()

            for lowspeed_port in lowspeed_port_list:  

                port_guid = lowspeed_port.attrib("Guid")

                msgtx_elem = None
    
                if  port_guid not in guid_dataset_id_dict:
                    # self.a429_port_ID += 1
                    self.dataset_ID += 1
                    guid_dataset_id_dict[port_guid] =  self.dataset_ID

                    if lowspeed_port.selectall(".//Copy_Ref")[0].attrib("SrcGuid") not in copyRefGuid_dict:
                        ds_param_elem = self.xcreate_parameter(lowspeed_port.attrib("Name"))
                        # if int(self.dataset_ID) % 2 != 0:
                        #     self.dataset_ID += 1
                        DS_Param_List_2 = self.xcreate_DS_param_list(self.dataset_ID)
                        self.dataset_ID += 1
                        ds_param_elem.append(DS_Param_List_2)

                    # port_id = self.get_portid_tx(lowspeed_port.selectall(".//Gw_Pub_Ref"))
                    port_id_set = self.get_portid_tx_new(lowspeed_port.selectall(".//Gw_Pub_Ref"))
                    for port_id in port_id_set:
                        size = "32"
                        if lowspeed_port.tag == "A429Port":                      
                            if lowspeed_port.selectall(".//A429Word").__len__() == 0 or a429block is True:
                                Copy_Ref = lowspeed_port.select("A429Channel/Copy_Ref")
                                ds_inicd = x3(self.Icdreader.getelem(Copy_Ref.attrib("SrcGuid")))
                                ds_cls_inicd = x3(self.Icdreader.getclselem(ds_inicd.attrib("GuidDef")))
                                size = str(int(ds_cls_inicd.attrib("DataSetSize")) * 8)
                                ds_param_elem.set("Data_Size",size)
                                msgtx_elem = self.xcreate_a429block_msgtx(lowspeed_port, self.dataset_ID,\
                                            Copy_Ref,ds_cls_inicd,port_id)
                            else:
                                for a429word in lowspeed_port.selectall(".//A429Word"):
                                    Copy_Ref = a429word.select("Copy_Ref")
                                    word_inicd = x3(self.Icdreader.getelem(Copy_Ref.attrib("SrcGuid")))
                                    ds_cls_inicd = x3(self.Icdreader.getclselem(word_inicd.parent().attrib("GuidDef")))
                                    size = str(int(ds_cls_inicd.attrib("DataSetSize")) * 8)
                                    ds_param_elem.set("Data_Size",size)
                                    #TODO:msgtx_elem will be covered??
                                    msgtx_elem = self.xcreate_a429msgtx(lowspeed_port, self.dataset_ID,\
                                                Copy_Ref,ds_cls_inicd,a429word,port_id)

                        elif lowspeed_port.tag == "RS422Port":
                            for rs422word in lowspeed_port.selectall(".//RS422Word"):
                                size = rs422word.attrib("RS422WordSize")
                                ds_param_elem.set("Data_Size",size)
                                Copy_Ref = rs422word.select("Copy_Ref")
                                word_inicd = x3(self.Icdreader.getelem(Copy_Ref.attrib("SrcGuid")))
                                ds_cls_inicd = x3(self.Icdreader.getclselem(word_inicd.parent().attrib("GuidDef")))
                                #TODO:msgtx_elem will be covered??
                                msgtx_elem = self.xcreate_rs422msgtx(lowspeed_port, self.dataset_ID,\
                                            Copy_Ref,ds_cls_inicd,rs422word,port_id)

                        elif lowspeed_port.tag == "CANPort":
                            Copy_Ref = lowspeed_port.select(".//Copy_Ref")
                            dp_inicd = x3(self.Icdreader.getelem(Copy_Ref.attrib("SrcGuid")))
                            ds_cls_inicd = x3(self.Icdreader.getclselem(dp_inicd.attrib("GuidDef"))).parent()
                            msgtx_elem = self.xcreate_a825msgtx(lowspeed_port,  self.dataset_ID,\
                                Copy_Ref,ds_cls_inicd,port_id)
                        elif lowspeed_port.tag == "AnalogPort":
                            # continue
                            # size = "8"
                            ds_param_elem.set("Data_Size",size)
                            Copy_Ref = lowspeed_port.select(".//Copy_Ref")
                            dp_inicd = x3(self.Icdreader.getelem(Copy_Ref.attrib("SrcGuid")))
                            ds_cls_inicd = x3(self.Icdreader.getclselem(dp_inicd.attrib("GuidDef"))).parent()
                            msgtx_elem = self.xcreate_analog_msgtx(lowspeed_port, Copy_Ref, ds_cls_inicd, port_id, self.dataset_ID)
                        else:
                            continue        
                # else:
                #     msgtx_elem = None
                
                        if msgtx_elem is not None:
                            msglist.append(msgtx_elem)
                        
                            #create Parameter1 node
                            DS_Param_List_1 = self.xcreate_DS_param_list(
                            self.dataset_ID)

                            #create DataSet node1
                            datase_elem = self.xcreate_dataset(
                                msgtx_elem.get("Name"), self.dataset_ID, size)
                            dataset_List.append(datase_elem)

                            self.dataset_ID += 1

                        # if msgtx_elem is not None:
                            #create Parameter2 node
                            # DS_Param_List_2 = self.xcreate_DS_param_list(
                            #     self.dataset_ID)
                            # self.dataset_ID += 1

                            #create Parameter node
                            # ds_param_elem = self.xcreate_parameter(
                            #     msgtx_elem.get("Name"))
                            # ds_param_elem.append(DS_Param_List_2)
                            copyRefGuid = Copy_Ref.attrib("SrcGuid")
                            if copyRefGuid not in copyRefGuid_dict:
                                ds_param_elem.append(DS_Param_List_1)
                            else:
                                copyRefGuid_dict[copyRefGuid].append(DS_Param_List_1)
                            # ds_param_List.append(ds_param_elem)

                            #create DataSet node2
                
                if msgtx_elem is not None:
                    if copyRefGuid not in copyRefGuid_dict:
                        datase_elem = self.xcreate_dataset(msgtx_elem.get(
                            "Name"), DS_Param_List_2.get("Data_Set_ID"), size)
                        dataset_List.append(datase_elem)
                    
                        #crate 664msgRx Msg_DS_List
                        msg_ds_list_elem = self.xcreate_msg_DS_list_a664msg(
                            ds_cls_inicd,DS_Param_List_2.get("Data_Set_ID"))
                        a4664msgrx_ds_list.append(msg_ds_list_elem)

                        copyRefGuid_dict[copyRefGuid] = ds_param_elem     
                    ds_param_List.append(ds_param_elem)           
                
            # for msg_ds in list(reversed(a4664msgrx_ds_list)):
            for msg_ds in sorted(a4664msgrx_ds_list, key=lambda x: int(x.attrib.get("FSB_Byte_Offset")), reverse = True):
                a664msg_rx.append(msg_ds)

            # a664msg_rx.set("Message_Length",str(total_dataset_size))
            a664msg_rx.append(msg_port_elem)
            udc_elem = MsgUDC_664Rx()
            udc_elem.Freshness_Period =  a664msg_rx.get("Processing_Period")
            udc_elem = etree.Element('Msg_UDC', udc_elem.toOrderedDict())
            a664msg_rx.append(udc_elem)
            msglist.append(a664msg_rx)
        return msglist, ds_param_List, dataset_List

    def xcreate_rgwanalog_elems(self, xml_root: etree._Element):
        msglist: List[etree._Element] = list()
        ds_param_List: List[etree._Element] = list()
        dataset_List: List[etree._Element] = list()

        analogport_dict:Dict[str,x3] = dict()
        for analogport in x3(xml_root).selectall("AnalogPort"):
            analogport_dict[analogport.attrib("Guid")] = analogport

        a664port_list: List[x3] = x3(xml_root).selectall(
            "HFQueuingPort").toarray()
        a664port_list.extend(x3(xml_root).selectall("HFSamplingPort"))
        for a664port in a664port_list:
            for a664msg_rgw in a664port.selectall("A664Message"):

                analogport = analogport_dict[a664port.select("Gateway_Ref").attrib("SrcGuid")]
                
                tx_port_id = self.fetch_a664_txportid_invl(a664port)
                a664msg_tx_elem = self.xcreate_a4664msgtx(a664msg_rgw, a664port)                 
                msg_port_elem = self.xcreate_msg_port(tx_port_id)
                msg_ds_list: List[etree._Element] = list()
                for a664_ds in a664msg_rgw.selectall("DS"):
                    if a664_ds.attrib('Name')[:3] != "FSS":
                            self.dataset_ID += 1
                            analog_rx_elem = self.xcreate_analog_msgrx(
                               a664_ds, self.dataset_ID, analogport)
                            msglist.append(analog_rx_elem)

                            DS_Param_List_1 = self.xcreate_DS_param_list(
                                self.dataset_ID)

                            self.dataset_ID += 1
                            msg_ds_list_elem = self.xcreate_msg_DS_list_a664msg(
                                a664_ds,self.dataset_ID)
                            datase_elem = self.xcreate_dataset(analog_rx_elem.get(
                                "Name"), DS_Param_List_1.get("Data_Set_ID"))
                            dataset_List.append(datase_elem)
                            msg_ds_list.append(msg_ds_list_elem)

                            DS_Param_List_2 = self.xcreate_DS_param_list(
                                self.dataset_ID)
                            ds_param_elem = self.xcreate_parameter(
                                analog_rx_elem.get("Name"))
                            ds_param_elem.append(DS_Param_List_1)
                            ds_param_elem.append(DS_Param_List_2)
                            ds_param_List.append(ds_param_elem)
                            datase_elem = self.xcreate_dataset(a664msg_tx_elem.get(
                                "Name"), DS_Param_List_2.get("Data_Set_ID"))
                            dataset_List.append(datase_elem)

                    for msg_ds in msg_ds_list:
                        a664msg_tx_elem.append(msg_ds)
                    a664msg_tx_elem.append(msg_port_elem)
                    msglist.append(a664msg_tx_elem)
        return msglist, ds_param_List, dataset_List

    def xcreate_gateway_elem(self, root_list: List[etree._Element])-> Tuple[List[etree._Element], List[etree._Element], List[etree._Element], ]:
        msglist: List[etree._Element] = list()
        ds_param_List: List[etree._Element] = list()
        dataset_List: List[etree._Element] = list()
        for xml_root in root_list:
            gateway_name = xml_root.get('Name').replace("RGW_","")
            rgw_type = re.findall(r"_(.+?)_", gateway_name)[0]

            if "A429" == rgw_type:
                a428_msglist, a428_ds_param_List, a428_dataset_List = self.xcreate_rgwa429_elems(
                    xml_root)
                msglist.extend(a428_msglist)
                ds_param_List.extend(a428_ds_param_List)
                dataset_List.extend(a428_dataset_List)
            if "RS422" == rgw_type:
                a428_msglist, a428_ds_param_List, a428_dataset_List = self.xcreate_rgwrs422_elems(
                    xml_root)
                msglist.extend(a428_msglist)
                ds_param_List.extend(a428_ds_param_List)
                dataset_List.extend(a428_dataset_List)

            elif "A825" == rgw_type:
                
                a825_msglist, a825_ds_param_List, a825_dataset_List = self.xcreate_rgwa825_elems(
                    xml_root)
                msglist.extend(a825_msglist)
                ds_param_List.extend(a825_ds_param_List)
                dataset_List.extend(a825_dataset_List)

            elif "Analog" == rgw_type:
                # continue#TODO analog暂时不处理
                analog_msglist, analog_ds_param_List, analog_dataset_List = self.xcreate_rgwanalog_elems(
                    xml_root)
                msglist.extend(analog_msglist)
                ds_param_List.extend(analog_ds_param_List)
                dataset_List.extend(analog_dataset_List)

            elif "A664" == rgw_type:
                a664_msglist, a664_ds_param_List, a664_dataset_List = self.xcreate_rgwa664_elems(
                    xml_root)
                msglist.extend(a664_msglist)
                ds_param_List.extend(a664_ds_param_List)
                dataset_List.extend(a664_dataset_List)
        return msglist, ds_param_List, dataset_List

    def xcreate_a429msgblkrx(self,a664_ds: x3,  dataset_id: int):
        ds_ref = a664_ds.select(".//Copy_Ref")
        a664port = self.port_parent(a664_ds)

        rxelem = A429BlkMsgRx()
        # rxelem.Processing_Period = a664port.attrib("RefreshPeriod")
        rxelem.Processing_Period = "5"
        rxelem.Tx_Rx = 'Rx'
        rxelem.Message_Length = a664_ds.attrib("DataSetSize")
        self.msg_ID += 1
        rxelem.Msg_ID = str(self.msg_ID)

        rxelem.Name = tools.elem_app_name(ds_ref)+"."+ds_ref.attrib("SrcName")
        rxelem = etree.Element('A429BlkRx', rxelem.toOrderedDict())

        msg_ds_list_elem = self.xcreate_msg_DS_list(a664_ds,dataset_id)
        msg_ds_list_elem.set("DS_Byte_Offset","0")
        port_id = self.get_portid(ds_ref)
        msg_port_elem = self.xcreate_msg_port(port_id)
        rxelem.append(msg_ds_list_elem)
        rxelem.append(msg_port_elem)
     
        msg_ucd_elem = self.xcreate_a429_block_rxmsg_UDC(a664port.attrib("RefreshPeriod"))
        rxelem.append(msg_ucd_elem)
        return rxelem

    def xcreate_a429msgrx(self, a664_ds: x3, dataset_id: int):
        a664port = self.port_parent(a664_ds)
        rxelem = A429MsgRx()
        # rxelem.Processing_Period = a664port.attrib("RefreshPeriod")
        rxelem.Processing_Period = "5"
        rxelem.Tx_Rx = 'Rx'
        rxelem.Message_Length = a664_ds.attrib("DataSetSize")
        self.msg_ID += 1
        rxelem.Msg_ID = str(self.msg_ID)
        
        copy_ref = a664_ds.select(".//Copy_Ref")
        msg_ds_list_elem = self.xcreate_msg_DS_list(a664_ds,dataset_id)
        msg_ds_list_elem.set("DS_Byte_Offset","0")
        rxelem.Name =  tools.elem_app_name(copy_ref)+"."+copy_ref.attrib("SrcName")
        port_id = self.get_portid(copy_ref)
        rxelem = etree.Element('A429MsgRx', rxelem.toOrderedDict())
        msg_port_elem = self.xcreate_msg_port(port_id)
        rxelem.append(msg_ds_list_elem)
        rxelem.append(msg_port_elem)

        # dp_group = a664_ds.selectall(
        #     ".//DP").filter(lambda x: "LABEL" in x.attrib('Name').upper())
        dp_group = a664_ds.selectall(
            ".//DP").filter(lambda x: x.attrib('Label') is not None)        # glzhu modify, 2019-12-12, defeat when "LABLE"
        if dp_group.__len__() == 0:
            qlog.error("UDC error, {}".format(
                {"node-guid": a664_ds.attrib("Guid")}))
            lable = "undefine"  # TODO: related Embedded Functions
        else:
            lable = dp_group[0].attrib("Label", "undefine")
            if "undefine" == lable:
                lable = re.findall('\d+',a664_ds.attrib("Name"))[0]
            lable = '0{0}o'.format(lable)
        msg_ucd_elem = self.xcreate_a429_rxmsg_UDC(lable,a664port.attrib("RefreshPeriod"))
        rxelem.append(msg_ucd_elem)

        return rxelem
    
    def xcreate_rs422msgrx(self, a664_ds: x3, dataset_id: int):
        a664port = self.port_parent(a664_ds)
        rxelem = RS422MsgRx()
        # rxelem.Processing_Period = a664port.attrib("RefreshPeriod")
        rxelem.Processing_Period = "5"
        rxelem.Tx_Rx = 'Rx'
        msglength = 0
        for rs422word in a664_ds.parent().selectall(".//RS422Word"):
            msglength += int(rs422word.attrib("RS422WordSize"))
        rxelem.Message_Length = "%d" % (msglength/8)
        self.msg_ID += 1
        # rxelem.Msg_ID = str(self.msg_ID)
        wordid = a664_ds.select(".//RS422Word").attrib("RS422WordID")
        if wordid == "-1":
            wordid = str(self.msg_ID)
        else:
            wordid = str(int(wordid,16))
        rxelem.Msg_ID = str(wordid)

        copy_ref = a664_ds.select(".//Copy_Ref")
        msg_ds_list_elem = self.xcreate_msg_DS_list(a664_ds,dataset_id)
        msg_ds_list_elem.set("DS_Byte_Offset","0")
        rxelem.Name =  tools.elem_app_name(copy_ref)+"."+copy_ref.attrib("SrcName")
        port_id = self.get_portid(copy_ref)
        rxelem = etree.Element('RS422MsgRx', rxelem.toOrderedDict())
        msg_port_elem = self.xcreate_msg_port(port_id)
        rxelem.append(msg_ds_list_elem)
        rxelem.append(msg_port_elem)

        wordid = a664_ds.select(".//RS422Word").attrib("RS422WordID")
        if wordid == "-1":
            wordid = "FFh"
        else:
            wordid = re.sub("0x|0X", "", wordid) + "h"
        msg_ucd_elem = self.xcreate_rs422_rxmsg_UDC(a664port.attrib("RefreshPeriod"), wordid)
        rxelem.append(msg_ucd_elem)

        return rxelem


    def xcreate_a825msgrx(self, a664_ds: x3,  dataset_id: int,msg_id:str):
        copy_ref =  a664_ds.select(".//Copy_Ref")
        a664port = self.port_parent(a664_ds)
        rxelem = A825MsgRx()
        rxelem.Processing_Period = a664port.attrib("RefreshPeriod")
        rxelem.Tx_Rx = 'Rx'
        rxelem.Message_Length = a664_ds.attrib("DataSetSize")
        self.msg_ID += 1
        rxelem.Msg_ID = str(self.msg_ID)
        rxelem.Name = tools.elem_app_name(copy_ref)+"."+copy_ref.attrib("SrcName")
        rxelem = etree.Element('A825MsgRx', rxelem.toOrderedDict())

        msg_ds_list_elem = self.xcreate_msg_DS_list(a664_ds,dataset_id)
        msg_ds_list_elem.set("DS_Byte_Offset","0")
        port_id = port_id = self.get_portid(copy_ref)
        msg_port_elem = self.xcreate_msg_port(port_id)
        
        msg_ucd_elem = self.xcreate_a825rx_msgUDC(a664port,msg_id)

        rxelem.append(msg_ds_list_elem)
        rxelem.append(msg_port_elem)
        rxelem.append(msg_ucd_elem)
        return rxelem

    def xcreate_analog_msgrx(self, a664_ds: x3, dataset_id: int, analogport):
        copy_ref =  a664_ds.select(".//Copy_Ref")
        a664port = self.port_parent(a664_ds)

        copy_icd = x3(self.Icdreader.getelem(copy_ref.attrib("SrcGuid")))
        rport_icd = self.port_parent(copy_icd) 
        rpphysical = rport_icd.attrib("Physical")
        rdiu_port = self.hwport_linked_rdiu_port[rpphysical][self.current_rdiu]
        port_id = self.analogio_table[rdiu_port]

        rxelem = AnalogMsgRx()
        rxelem.Processing_Period = "5"
        rxelem.Tx_Rx = 'Rx'
        rxelem.Message_Length = a664_ds.attrib("DataSetSize")
        self.msg_ID += 1
        rxelem.Msg_ID = str(self.msg_ID)
        rxelem.Name =copy_ref.attrib("SrcName")
        if int(port_id) > 5000 and int(port_id) < 6000: 
            rxelem = etree.Element('DISCMsgRx', rxelem.toOrderedDict())
        else:
            rxelem = etree.Element('AnalogMsgRx', rxelem.toOrderedDict())
        msg_ds_list_elem = self.xcreate_msg_DS_list(a664_ds,dataset_id)
        msg_ds_list_elem.set("DS_Byte_Offset","0")

        msg_port_elem = self.xcreate_msg_port(port_id)
        rxelem.append(msg_ds_list_elem)
        rxelem.append(msg_port_elem)

        if int(port_id) > 5000 and int(port_id) < 6000:
            udc = analogport.attrib("UDC")
            if udc == "GND=1;Open=0":
                characteristic = "1"
            elif udc == "GND=0;Open=1":
                characteristic = "2"
            else:
                characteristic = "0"

            msg_udc_elem = self.xcreate_disc_rxmsg_UDC(characteristic)
            rxelem.append(msg_udc_elem)

        return rxelem

    def get_portid(self,copy_ref:x3):
        copy_icd = x3(self.Icdreader.getelem(copy_ref.attrib("SrcGuid")))
        rport_icd = self.port_parent(copy_icd) 
        rpphysical = rport_icd.attrib("Physical")
        rdiu_port = self.hwport_linked_rdiu_port[rpphysical][self.current_rdiu]
        port_id = self.digitalio_table[rdiu_port]
        return port_id

    def get_portid_tx(self,gw_pubrefs:x3):
        rdiu_port_tmp = None
        for gw_pubref in gw_pubrefs:
            rp_icd = x3(self.Icdreader.getelem(gw_pubref.attrib("DestGuid")))
            rport_icd = self.port_parent(rp_icd) 
            rpphysical = rport_icd.attrib("Physical")
            rdiu_port = self.hwport_linked_rdiu_port[rpphysical][self.current_rdiu]
            if self.current_rdiu in rdiu_port:
                rdiu_port_tmp = rdiu_port
                break
        port_id = self.digitalio_table[rdiu_port_tmp]
        return port_id

    def get_portid_tx_new(self,gw_pubrefs:x3):
        rdiu_port_tmp = None
        port_id_set = set()
        for gw_pubref in gw_pubrefs:
            rp_icd = x3(self.Icdreader.getelem(gw_pubref.attrib("DestGuid")))
            rport_icd = self.port_parent(rp_icd) 
            rpphysical = rport_icd.attrib("Physical")
            rdiu_port = self.hwport_linked_rdiu_port[rpphysical][self.current_rdiu]
            if self.current_rdiu in rdiu_port:
                rdiu_port_tmp = rdiu_port
                if rport_icd.tag != "AnalogPort":
                    port_id_set.add(self.digitalio_table[rdiu_port_tmp])
                else:
                    port_id_set.add(self.analogio_table[rdiu_port_tmp])
        
        return port_id_set


    def get_portid_vl(self,copy_ref:x3):
        copy_icd = x3(self.Icdreader.getelem(copy_ref.attrib("SrcGuid")))
        rport_icd = self.port_parent(copy_icd) 
        port_id = self.fetch_a664_rxportid_invl(rport_icd)
        return port_id

    def xcreate_a429msgtx_fromrx(self, name, period, dataset_id: int, label, port_id):
     
        txelem = A429MsgTx()
        txelem.Processing_Period = period
        txelem.Tx_Rx = 'Tx'
        txelem.Message_Length = "4"
        self.msg_ID += 1
        txelem.Msg_ID = str(self.msg_ID)
        txelem.Name = name
        txelem = etree.Element('A429MsgTx', txelem.toOrderedDict())

        msg_ds_elem = MsgDSList()
        msg_ds_elem.DS_Byte_Offset = "0"
        msg_ds_elem.Data_Set_ID = str(self.dataset_ID)
        msg_ds_elem = etree.Element('Msg_DS_List', msg_ds_elem.toOrderedDict())

        msg_port_elem = self.xcreate_msg_port(port_id)
        txelem.append(msg_ds_elem)
        txelem.append(msg_port_elem)
        # label = '0{0}o'.format(label)
        msg_ucd_elem = self.xcreate_a429tx_msgUDC(label)
        txelem.append(msg_ucd_elem)

        return txelem

    def xcreate_a429msgtx(self, dport: x3, dataset_id: int,copy_ref,ds_cls_inicd,a429word,port_id):
     
        txelem = A429MsgTx()
        txelem.Processing_Period = dport.attrib("RefreshPeriod")
        # txelem.Processing_Period = '40'
        txelem.Tx_Rx = 'Tx'
        # txelem.Message_Length = '4'
        txelem.Message_Length = ds_cls_inicd.attrib("DataSetSize")
        self.msg_ID += 1
        txelem.Msg_ID = str(self.msg_ID)
        # txelem.Name = tools.elem_app_name(
        #     dport) + "."  + copy_ref.attrib('SrcName')
        txelem.Name = tools.elem_app_name(dport) + "."  + dport.attrib('Name')+ "."  + a429word.attrib('Name')
        txelem = etree.Element('A429MsgTx', txelem.toOrderedDict())

        msg_ds_list_elem = self.xcreate_msg_DS_list(ds_cls_inicd,dataset_id)
        msg_ds_list_elem.set("DS_Byte_Offset","0")
        msg_port_elem = self.xcreate_msg_port(port_id)
        txelem.append(msg_ds_list_elem)
        txelem.append(msg_port_elem)
        #ds下没有dp 说明是429block，取icd第一个word里的lable
        if dport.selectall(".//DP").__len__() == 0:
            copy_ref = dport.select(".//Copy_Ref")
            copy_ref_guid = copy_ref.attrib("SrcGuid")
            icd_elem: x3 = x3(self.Icdreader.getelem(copy_ref_guid))
            icd_cls_elem: x3 = x3(self.Icdreader.getclselem(icd_elem.attrib("GuidDef")))
            # dp_group = icd_cls_elem.select(".//A429Word").selectall(
            #     ".//DP").filter(lambda x: "LABEL" in x.attrib('Name').upper())
            dp_group = icd_cls_elem.select(".//A429Word").selectall(
                ".//DP").filter(lambda x: x.attrib('Label') is not None)        # glzhu modify, 2019-12-12, defeat when "LABLE"
        else:
            # dp_group = a429word.selectall(
            #     ".//DP").filter(lambda x: "LABEL" in x.attrib('Name').upper())
            dp_group = a429word.selectall(
                ".//DP").filter(lambda x: x.attrib('Label') is not None)        # glzhu modify, 2019-12-12, defeat when "LABLE"
        if dp_group.__len__() == 0:
            qlog.error("UDC error, {}".format(
                {"node-guid": dport.attrib("Guid")}))
            lable = "undefine"
        else:
            lable = dp_group[0].attrib("Label", "undefine")
            lable = '0{0}o'.format(lable)
        msg_ucd_elem = self.xcreate_a429tx_msgUDC(lable)
        txelem.append(msg_ucd_elem)

        return txelem

    def xcreate_a429block_msgtx(self, dport: x3, dataset_id: int,copy_ref,ds_cls_inicd,port_id):
     
        txelem = A429MsgTx()
        txelem.Processing_Period = dport.attrib("RefreshPeriod")
        txelem.Tx_Rx = 'Tx'
        # txelem.Message_Length = '4'
        txelem.Message_Length = ds_cls_inicd.attrib("DataSetSize")
        self.msg_ID += 1         
        txelem.Msg_ID = str(self.msg_ID)
        txelem.Name = tools.elem_app_name(
            dport) + "."  + copy_ref.attrib('SrcName')
        txelem = etree.Element('A429BlkTx', txelem.toOrderedDict())

        msg_ds_list_elem = self.xcreate_msg_DS_list(ds_cls_inicd,dataset_id)
        msg_ds_list_elem.set("DS_Byte_Offset","0")
        msg_port_elem = self.xcreate_msg_port(port_id)
        txelem.append(msg_ds_list_elem)
        txelem.append(msg_port_elem)

        return txelem


    def xcreate_rs422msgtx(self, dport: x3, dataset_id: int,copy_ref,ds_cls_inicd,rs422word,port_id):
        txelem = RS422MsgTx()
        txelem.Processing_Period = dport.attrib("RefreshPeriod")
        txelem.Tx_Rx = 'Tx'
        # txelem.Message_Length = '5'
        txelem.Message_Length = "%d" % (int(rs422word.attrib("RS422WordSize"))/8)
        self.msg_ID += 1
        # txelem.Msg_ID = str(self.msg_ID)
        
        wordid = rs422word.attrib("RS422WordID")
        if wordid == "-1":
            wordid = str(self.msg_ID)
        else:
            wordid = str(int(wordid,16))
        txelem.Msg_ID = str(wordid)

        txelem.Name = tools.elem_app_name(
            dport) + "."  + copy_ref.attrib('SrcName')
        txelem = etree.Element('RS422MsgTx', txelem.toOrderedDict())

        msg_ds_list_elem = self.xcreate_msg_DS_list(ds_cls_inicd,dataset_id)
        msg_ds_list_elem.set("DS_Byte_Offset","0")
        msg_port_elem = self.xcreate_msg_port(port_id)
        txelem.append(msg_ds_list_elem)
        txelem.append(msg_port_elem)

        wordid = rs422word.attrib("RS422WordID")
        if wordid == "-1":
            wordid = "FFh"
        else:
            wordid = re.sub("0x|0X", "", wordid) + "h"
        msg_ucd_elem = self.xcreate_rs422_txmsg_UDC(wordid)
        txelem.append(msg_ucd_elem)

        return txelem

    def xcreate_a825msgtx(self, dport: x3, dataset_id: int,Copy_Ref,ds_cls_inicd,port_id):
        rxelem = A825MsgTx()
        rxelem.Processing_Period = dport.attrib("RefreshPeriod")
        rxelem.Tx_Rx = 'Tx'
        rxelem.Message_Length = dport.select("CANMessage").attrib("MessageSize")
        self.msg_ID += 1
        rxelem.Msg_ID = str(self.msg_ID)
        rxelem.Name = tools.elem_app_name(
            dport) + "."  + Copy_Ref.attrib('SrcName')
        rxelem = etree.Element('A825MsgTx', rxelem.toOrderedDict())
        msg_ds_list_elem = self.xcreate_msg_DS_list(ds_cls_inicd,dataset_id)
     
        msg_port_elem = self.xcreate_msg_port(port_id)
        rxelem.append(msg_ds_list_elem)
        rxelem.append(msg_port_elem)
        return rxelem

    def xcreate_analog_msgtx(self, dport: x3, Copy_Ref, ds_cls_inicd, portId, dataset_id: int):
        txelem = AnalogMsgTx()
        txelem.Processing_Period = dport.attrib("RefreshPeriod")
        txelem.Tx_Rx = 'Tx'
        txelem.Message_Length = ds_cls_inicd.attrib("DataSetSize")
        self.msg_ID += 1
        txelem.Msg_ID = str(self.msg_ID)
        txelem.Name = tools.elem_app_name(
            dport) + "."  + Copy_Ref.attrib('SrcName')
        if int(portId) > 5000 and int(portId) < 6000:
            txelem = etree.Element('DISCMsgTx', txelem.toOrderedDict())
        else:
            txelem = etree.Element('AnalogMsgTx', txelem.toOrderedDict())

        msg_ds_list_elem = self.xcreate_msg_DS_list(ds_cls_inicd, dataset_id)
        msg_ds_list_elem.set("DS_Byte_Offset","0")
        msg_port_elem = self.xcreate_msg_port(portId)

        txelem.append(msg_ds_list_elem)
        txelem.append(msg_port_elem)

        if int(portId) > 5000 and int(portId) < 6000:
            udc = dport.attrib("UDC")
            if udc == "GND=1;Open=0":
                characteristic = "1"
            elif udc == "GND=0;Open=1":
                characteristic = "2"
            else:
                characteristic = "0"

            msg_udc_elem = self.xcreate_disc_txmsg_UDC(characteristic)
            txelem.append(msg_udc_elem)

        return txelem

    def xcreate_a4664msgtx(self, txmsg: x3, a664port: x3):
        txelem = A664MsgTx()
        txelem.Processing_Period = a664port.attrib("RefreshPeriod", "undefine")
        txelem.Tx_Rx = 'Tx'
        txelem.Message_Length = txmsg.attrib("MessageSize", "Undefien")
        self.msg_ID += 1
        txelem.Msg_ID = str(self.msg_ID)
        txelem.Name = tools.elem_app_name(txmsg) + "." + txmsg.attrib("Name")
        txelem = etree.Element('A664MsgTx', txelem.toOrderedDict())
        return txelem


    def xcreate_a4664msgrx(self, d664port: x3,a664port_inicd:x3,a664port_cls_inicd:x3):
   
        a664rxelem = A664MsgRx()
       
        a664port_guid_inicd = d664port.select(".//Dataflow_Ref").attrib("SrcGuid")
        a664port_inicd = x3(self.Icdreader.getelem(a664port_guid_inicd))
        a664port_cls_guid = a664port_inicd.attrib("GuidDef")
        a664port_cls_inicd = x3(self.Icdreader.getclselem(a664port_cls_guid))
        a664rxelem.Tx_Rx = 'Rx'
        a664rxelem.Message_Length = d664port.attrib("MessageSize", "undefine")
        self.msg_ID += 1
        a664rxelem.Msg_ID = str(self.msg_ID)
        a664msg_incd = a664port_inicd.select(".//A664Message")
        a664rxelem.Name = tools.elem_app_name(
            d664port) +"."+tools.elem_app_name(
            a664port_inicd) + "." + a664msg_incd.attrib('Name') 
        a664rxelem.Processing_Period = a664port_cls_inicd.attrib("RefreshPeriod", "undefine")
        if "." in a664rxelem.Processing_Period:
            a664rxelem.Processing_Period = str(int(float( a664rxelem.Processing_Period)))
      
        if "RGW04_A664_In.FDAS_R3.MSG_FDAS_CPA_LAMP" ==  a664rxelem.Name:
            a:int=0
        # udc_elem = MsgUDC_664Rx()
        # udc_elem.Freshness_Period =  a664rxelem.Processing_Period
        # udc_elem = etree.Element('Msg_UDC', udc_elem.toOrderedDict())
        a664rxelem = etree.Element('A664MsgRx', a664rxelem.toOrderedDict())
        # a664rxelem.append(udc_elem)
        return a664rxelem

    def xcreate_message(self):
        msg_elem = Message()
        msg_elem = etree.Element('Message', msg_elem.toOrderedDict())
        return msg_elem

    def xcreate_datasets(self):
        datasets_elem = DataSets()
        datasets_elem = etree.Element(
            'DataSets', datasets_elem.toOrderedDict())
        return datasets_elem

    def xcreate_parameters(self):
        parameters_elem = Parameters()
        parameters_elem = etree.Element(
            'Parameters', parameters_elem.toOrderedDict())
        return parameters_elem
        
    def xcreate_RS422_dataset(self, name: str, id: int,size:str):
        dataset_elem = DataSet()
        dataset_elem.Name = name
        dataset_elem.Data_Set_ID = str(id)
        dataset_elem.Size = size
        dataset_elem = etree.Element('DataSet', dataset_elem.toOrderedDict())
        return dataset_elem

    def xcreate_dataset(self, name: str, id: int, size:str="32"):
        dataset_elem = DataSet()
        dataset_elem.Name = name
        dataset_elem.Data_Set_ID = str(id)
        # dataset_elem.Size = str(32)
        dataset_elem.Size = size
        dataset_elem = etree.Element('DataSet', dataset_elem.toOrderedDict())
        return dataset_elem

    def xcreate_RS422_parameter(self, name: str,size:str):
        parameter_elem = Parameter()
        parameter_elem.Name = name
        parameter_elem.Data_Type = "Opaque"
        parameter_elem.Data_Size = size
        self.parameter_ID += 1
        parameter_elem.Parameter_ID = str(self.parameter_ID)
        parameter_elem = etree.Element(
            'Parameter', parameter_elem.toOrderedDict())
        return parameter_elem
        
    def xcreate_parameter(self, name: str, size:str="32"):
        parameter_elem = Parameter()
        parameter_elem.Name = name
        parameter_elem.Data_Type = "Opaque"
        # parameter_elem.Data_Size = str(32)
        parameter_elem.Data_Size = size
        self.parameter_ID += 1
        parameter_elem.Parameter_ID = str(self.parameter_ID)
        parameter_elem = etree.Element(
            'Parameter', parameter_elem.toOrderedDict())
        return parameter_elem

    def xcreate_DS_param_list(self, dataset_id: int):
        ds_param_elem = DSParamList()
        ds_param_elem.BitOffsetWithinDS = "0"
        ds_param_elem.Data_Set_ID = str(dataset_id)
        ds_param_elem = etree.Element(
            'DS_Param_List', ds_param_elem.toOrderedDict())
        return ds_param_elem

    def xcreate_gateway_config(self):
        gateway_elem = GateWayConfig()
        gateway_elem.InputCRC32 = '9DEEF220'
        gateway_elem.OutputCRC32 = 'FFFFFFFF'
        gateway_elem = etree.Element(
            'GateWayConfig', gateway_elem.toOrderedDict())
        return gateway_elem

    def xcreate_unit(self, rdiu: str):
        match = re.search(r'\d+$', rdiu)
        idx = match.group() if match else '0'
        unit_elem = Unit()
        unit_elem.Config_Pin_ID = str(int(idx))
        unit_elem.Unit_ID = str(int(idx))
        unit_elem.Unit_Name = rdiu
        unit_elem = etree.Element('Unit', unit_elem.toOrderedDict())
        return unit_elem

    def xcreate_msg_DS_list(self,msg_ds:x3, dataset_id: int):
        msg_ds_elem = MsgDSList()
        msg_ds_elem.DS_Byte_Offset = msg_ds.attrib("ByteOffsetWithinMsg")
        msg_ds_elem.Data_Set_ID = str(dataset_id)
        msg_ds_elem = etree.Element('Msg_DS_List', msg_ds_elem.toOrderedDict())
        return msg_ds_elem
    
    def xcreate_msg_DS_list_a664msg(self, a664_ds:x3,dataset_id: int):
        msg_ds_elem = MsgDSListA664()
        msg_ds_elem.DS_Byte_Offset = a664_ds.attrib("ByteOffsetWithinMsg")
        msg_ds_elem.Data_Set_ID = str(dataset_id)
        msg_ds_elem.FSB_Byte_Offset = a664_ds.attrib("ByteOffsetFSF")
        msg_ds_elem = etree.Element('Msg_DS_List', msg_ds_elem.toOrderedDict())
        return msg_ds_elem

    def xcreate_msg_port(self, portId: int):
        msg_port_elem = MsgPort()
        msg_port_elem.Port_ID = str(portId)
        msg_port_elem = etree.Element(
            'Msg_Port', msg_port_elem.toOrderedDict())
        return msg_port_elem

    def xcreate_verison_info(self):
        verison_elem = VersionInfo()
        verison_elem.ICD_Version = self.version
        verison_elem.Part_Number = 'Y12F-RDC-GCT-004-01'
        verison_elem.Rlease_Date = time.strftime('%d/%m/%Y %H:%M:%S',time.localtime(time.time()) )
        verison_elem.Version = self.version
        verison_elem = etree.Element(
            'Version_Info', verison_elem.toOrderedDict())
        return verison_elem

    def xcreate_a429_block_rxmsg_UDC(self,period:str):
        msg_udc_elem = MsgBlock_UDC_Rx()
        msg_udc_elem.Freshness_Period = str(int(period) * 3)
        msg_udc_elem.A429_StartLabel = "0274o"
        msg_udc_elem.A429_EndLabel = "0251o"
        msg_udc_elem = etree.Element('Msg_UDC', msg_udc_elem.toOrderedDict())
        return msg_udc_elem
        
    def xcreate_a429_rxmsg_UDC(self, lable: str,period:str):
        msg_udc_elem = MsgUDC_Rx()
        msg_udc_elem.Freshness_Period = str(int(period) * 3)
        msg_udc_elem.LABEL = lable
        msg_udc_elem.SDI_Filter = '3'
        msg_udc_elem.SSM_Check = ''
        msg_udc_elem = etree.Element('Msg_UDC', msg_udc_elem.toOrderedDict())
        return msg_udc_elem

    def xcreate_rs422_rxmsg_UDC(self,period:str, wordid:str):
        msg_udc_elem = MsgUDC_RS422()
        msg_udc_elem.Freshness_Period = str(int(int(period) * 1.2))
        msg_udc_elem.RS422_WordID = wordid
        msg_udc_elem = etree.Element('Msg_UDC', msg_udc_elem.toOrderedDict())
        return msg_udc_elem

    def xcreate_rs422_txmsg_UDC(self, wordid:str):
        msg_udc_elem = MsgUDC_RS422_Tx()
        msg_udc_elem.RS422_WordID = wordid
        msg_udc_elem = etree.Element('Msg_UDC', msg_udc_elem.toOrderedDict())
        return msg_udc_elem

    def xcreate_disc_rxmsg_UDC(self, characteristic:str):
        msg_udc_elem = MsgUDC_DISC()
        msg_udc_elem.Characteristic = characteristic
        msg_udc_elem = etree.Element('Msg_UDC', msg_udc_elem.toOrderedDict())
        return msg_udc_elem
    
    def xcreate_disc_txmsg_UDC(self, characteristic:str):
        msg_udc_elem = MsgUDC_DISC()
        msg_udc_elem.Characteristic = characteristic
        msg_udc_elem = etree.Element('Msg_UDC', msg_udc_elem.toOrderedDict())
        return msg_udc_elem


    def xcreate_a825rx_msgUDC(self,a664port:x3,msgid:str):
        msg_udc_elem = CAN_MsgUDC_Rx()
        msg_udc_elem.CAN_Identifier = msgid+"h"
        msg_udc_elem.Freshness_Period = str(int(a664port.attrib("RefreshPeriod")) * 3)
        msg_udc_elem = etree.Element('Msg_UDC', msg_udc_elem.toOrderedDict())
        return msg_udc_elem

    def xcreate_a429tx_msgUDC(self, lable: str):
        msg_udc_elem = MsgUDC_Tx()
        msg_udc_elem.LABEL = lable
        msg_udc_elem.SDI_Derivation = ''
        msg_udc_elem.SSM_Derivation = '3'
        msg_udc_elem = etree.Element('Msg_UDC', msg_udc_elem.toOrderedDict())
        return msg_udc_elem

    def getmsgname(self, port: x3, rdiu: str):
        app: str = tools.elem_app_name(port)
        match = re.search(r'\d+$', rdiu)
        idx = match.group() if match else ''
        name = 'RGW{0}_{1}_In'.format(
            idx, 'A429')+".{0}.{1}".format(app, port.attrib("Name"))  # type: ignore
        return name

    def _split_dport_rport_table_into_merged_and_regular(self, dport_rport_table: Dict[x3, List[x3]]) -> Tuple[List[x3], Set[x3]]:
        # DP               RP
        # 1 o========┐---o 3
        #            |
        # 2 o--------┴===o 4
        #
        # now we need to merge DP Port [1, 2] because they both send message to RP port 4
        # {RP, [DP]}
        aggregate_sets = []

        port_confluence = {}
        for src, dst_list in dport_rport_table.items():
            for dst in dst_list:
                if dst not in port_confluence:
                    port_confluence[dst] = {src}
                else:
                    port_confluence[dst].add(src)
        #!for confluence
        for dst, src_list in port_confluence.items():
            src_set = set(src_list)
            alone = True
            for agg_set in aggregate_sets:
                if len(agg_set & src_set) > 0:
                    agg_set.update(src_set)
                    alone = False
            #!for
            if alone:
                aggregate_sets.append(src_set)
            #!if
        #!for
        dports_needs_merge = list([x for x in aggregate_sets if len(x) > 1])
        regular_dports = set([list(x)[0]
                              for x in aggregate_sets if len(x) == 1])
        return dports_needs_merge, regular_dports
