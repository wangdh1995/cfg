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
from typing import (Any, Dict, FrozenSet, Hashable, Iterator, List, NamedTuple,
                    Optional, Set, Tuple)

from lxml import etree
from quixote.core import qlog
from x3 import x3, x3_group, xml2file,xml2tree

import common
from tools import fold_tuplelist, xmlelempuller, xmlpuller

from .rgwelemdefs import *


class Refill():
    def __init__(self, appinfo_path: str, topo_root:x3,rgwdir: str, vlpath: str,icddir:str):
        self._es_hwport_network_map = common.ngraph.fetch_hw_port_network(topo_root)
        self._icdreader: common.IcdReader = None if appinfo_path is None else common.IcdReader(appinfo_path)
        self._appinfo_path:str = appinfo_path
        xmllist: List[str] = glob.glob(
            "{}/**/*.xml".format(rgwdir), recursive=True) if rgwdir != "" else []
        self.rgw_xmllist:List[str] = [ file for file in xmllist if x3(xmlpuller.get(file).getroot()).tag == "RemoteGateway"]
        self.vltxport_table: Dict[str, tuple(
            str, str)] = self.fetch_VLid_txtable(vlpath)
        self.vlrxport_table: Dict[str, tuple(
            str)] = self.fetch_vlpathname_table(vlpath)
        self.rgw_txport_table: Dict[str, List[x3]] = self.fetch_rgw_txport_table(
            self.rgw_xmllist)
        self.icd_xmllist: List[str] = glob.glob(
            "{}/**/*.xml".format(icddir), recursive=True) if icddir != "" else []

    def refill_icd(self):
        all_rport_dataflow_table: Dict[str, x3] = dict()    # glzhu add, 2020-02-28, refill dateflow not from RGW use appinfo
        if self._icdreader is not None:
            app_info_root: x3 = x3(self._icdreader._appinfo_root)
            for a664msg in  app_info_root.selectall(".//A664Message"):
                if "RGW" in a664msg.parent().parent().attrib("Name"):
                    continue
                rxports = a664msg.selectall("HFQueuingPort") +  a664msg.selectall("A653QueuingPort")+\
                    a664msg.selectall("HFSamplingPort") +  a664msg.selectall("A653SamplingPort")
                for rxport in  rxports:
                    all_rport_dataflow_table[rxport.attrib("Guid")] = rxport.select("Dataflow_Ref")
                
        for icd_path in self.icd_xmllist:
            if icd_path in self.rgw_xmllist:
                continue
            # sort rpguid->rport
            icd_rpguid_rport_table: Dict[str, Set[x3]] = dict()
            icd_rport_rpguid_table: Dict[x3, Set[str]] = dict()
            icd_root: str = xmlpuller.get(icd_path).getroot()
            rps = x3(icd_root).selectall(".//RP")
            for rp in rps:
                rp_guid = rp.attrib("Guid")
                if rp_guid not in icd_rpguid_rport_table:
                    icd_rpguid_rport_table[rp_guid] = []
                icd_rpguid_rport_table[rp_guid].append(rp.parent())

            # sort rport->rpguid
            for rpguid, rport_list in icd_rpguid_rport_table.items():
                for rport in rport_list:
                    if rport not in icd_rport_rpguid_table:
                        icd_rport_rpguid_table[rport] = []
                    icd_rport_rpguid_table[rport].append(rpguid)

            
            brefill: bool = False
            rgw_txport_guid_set: Set[str] = set()
            for rport, rpguid_list in icd_rport_rpguid_table.items():
                remove: bool = False
                rp_guid_set = set(rpguid_list)

                # refill icd's Dataflow_Ref in rgw
                for rpguid in rp_guid_set:  # only add once time
                    if rpguid not in self.rgw_txport_table:
                        continue
                    if remove is False and len(rp_guid_set) > 0:
                        self.remove_dataflow_nodes(rport)
                        remove = True
                        brefill = True

                    rgw_txport_list = self.rgw_txport_table[rpguid]
                    rgw_txport_set = set(rgw_txport_list)
                    for rgw_txport in rgw_txport_set:
                        guid = rgw_txport.attrib("Guid") + rport.attrib("Guid")
                        if guid not in rgw_txport_guid_set:
                            rgw_txport_guid_set.add(guid)
                        else:
                            continue
                        dataflow_elem = Dataflow_Ref()
                        dataflow_elem.SrcName = "{0}.{1}".format(
                            rgw_txport.getroot().attrib("Name"), rgw_txport.attrib("Name"))
                        dataflow_elem.SrcGuid = rgw_txport.attrib("Guid")
                        
                        dataflow_pre_group = rport.selectall("Dataflow_Ref").toarray()
                        [dataflow_pre.remove() for dataflow_pre in dataflow_pre_group]
                        rport._elem.append(etree.Element(
                            "Dataflow_Ref", dataflow_elem.toOrderedDict()))
                
                # refill icd's Dataflow_Ref not from rgw
                if rport.attrib("Guid") in all_rport_dataflow_table:
                    dataflow_pre_group = rport.selectall("Dataflow_Ref").toarray()
                    [dataflow_pre.remove() for dataflow_pre in dataflow_pre_group]
                    rport._elem.append(all_rport_dataflow_table[rport.attrib("Guid")]._elem)

            # refill icd's vl id in Vlinks.xml
            a664msgs = x3(icd_root).selectall(".//A664Message")
            for a664msg in a664msgs:
                txport = a664msg.parent()
                txport_guid = txport.attrib("Guid")
                if txport_guid not in self.vltxport_table:
                    # qlog.info("can't find guid:{0} in {1}".format(
                    #     txport_guid, "vllinks"))
                    continue
                brefill = True
                vlid_tuple = self.vltxport_table[txport_guid]
                vl_id = vlid_tuple[0][0]
                subvl_id = vlid_tuple[0][1]
                a664msg.__setitem__("VLID", vl_id)
                a664msg.__setitem__("SubVLID", subvl_id)

            # refill icd's pathname in Vlinks.xml
            rps = x3(icd_root).selectall(".//RP")
            for rp in rps:
                rport = rp.parent()
                rport_guid = rport.attrib("Guid")
                if rport_guid not in self.vlrxport_table:
                    # qlog.info("can't find guid:{0} in {1}".format(
                    #     rport_guid, "vllinks"))
                    continue
                brefill = True
                vlid_tuple = self.vlrxport_table[rport_guid]
                pathname = vlid_tuple[0]
                rport.__setitem__("PathName", pathname)

            if brefill is True:
                qlog.info("refill icd xml:{}...".format(icd_path))
                xml2file(icd_root, icd_path)

    def refill_appinfo(self):
        if self._icdreader is None or self._appinfo_path is None:
            return
        app_info_root: x3 = x3(self._icdreader._appinfo_root)
        all_dport_rport_table: Dict[x3,List[x3]] = dict()
        for a664msg in  app_info_root.selectall(".//A664Message"):
            dport = a664msg.parent()
            rxports = a664msg.selectall("HFQueuingPort") +  a664msg.selectall("A653QueuingPort")+\
                a664msg.selectall("HFSamplingPort") +  a664msg.selectall("A653SamplingPort")
            for rxport in  rxports:
                if dport not in all_dport_rport_table:
                    all_dport_rport_table[dport] = list()
                all_dport_rport_table[dport].append(rxport)

        # refill icd's Dataflow_Ref in rgw
        for dport, rport_list in all_dport_rport_table.items():
            # if self._icdreader.base_node(dport).tag != "RemoteGateway":
            #     continue
            for rport in rport_list:
                dataflow_elem = Dataflow_Ref()
                dataflow_elem.SrcName = "{0}.{1}".format(
                    self._icdreader.tx_app(dport).attrib("Name"), dport.attrib("Name"))
                dataflow_elem.SrcGuid = dport.attrib("Guid")

                dataflow_pre_group = rport.selectall("Dataflow_Ref").toarray()
                [dataflow_pre.remove() for dataflow_pre in dataflow_pre_group]
                rport._elem.append(etree.Element(
                    "Dataflow_Ref", dataflow_elem.toOrderedDict()))
                
        # refill icd's vl id in Vlinks.xml
        a664msgs = app_info_root.selectall(".//A664Message")
        for a664msg in a664msgs:
            # if self._icdreader.base_node(a664msg).tag == "RemoteGateway":
            #     continue
            txport = a664msg.parent()
            txport_guid = txport.attrib("Guid")
            if txport_guid not in self.vltxport_table:
                # qlog.info("can't find guid:{0} in {1}".format(
                #     txport_guid, "vllinks"))
                continue
            vlid_tuple = self.vltxport_table[txport_guid]
            vl_id = vlid_tuple[0][0]
            subvl_id = vlid_tuple[0][1]
            a664msg_guid = a664msg.attrib("Guid")
            a664msg_ =  self._icdreader.getelem(a664msg_guid)
            a664msg_.set("VLID", vl_id)
            a664msg_.set("SubVLID", subvl_id)
            if  "RGW" in self._icdreader.tx_app(a664msg).attrib("Name"):
                a664msg_.set("RequiredSubVLID", subvl_id)
            # a664msg.__setitem__("VLID", vl_id)
            # a664msg.__setitem__("SubVLID", subvl_id)

        # refill icd's pathname in Vlinks.xml
        for dport, rport_list in all_dport_rport_table.items():   
            for rport in rport_list:
                # if self._icdreader.base_node(rport).tag == "RemoteGateway":
                #     continue
                rport_guid = rport.attrib("Guid")
                if rport_guid not in self.vlrxport_table:
                    # qlog.info("can't find guid:{0} in {1}".format(
                    #     rport_guid, "vllinks"))
                    continue
                vlid_tuple = self.vlrxport_table[rport_guid]
                pathname = vlid_tuple[0]
                self._icdreader.getelem(rport_guid).set("PathName", pathname)
                # rport.__setitem__()

        qlog.info("refill appinfo xml:{}...".format(self._appinfo_path))
        xml2file(app_info_root._elem, self._appinfo_path)

    def refill_rgw(self):
        for xml_path in self.rgw_xmllist:
            root_elem: x3 = x3(xmlpuller.get(xml_path).getroot())
            root_name = root_elem.attrib("Name")
            if "A664" in root_name:
                dataflow_refs = root_elem.selectall(".//Dataflow_Ref")
                for dataflow_ref in dataflow_refs:
                    rxport = dataflow_ref.parent()
                    guid = rxport.attrib("Guid")
                    if guid not in self.vlrxport_table:
                        # qlog.info("can't find guid:{0} in {1}".format(
                        #     guid, "vllinks"))
                        continue
                    vlid_tuple = self.vlrxport_table[guid]
                    pathname = vlid_tuple[0]
                    rxport.__setitem__("PathName", pathname)
            else:
                txport_list = root_elem.selectall(".//A664Message")
                for txport in txport_list:
                    guid = txport.parent().attrib("Guid")
                    if guid not in self.vltxport_table:
                        # qlog.info("can't find guid:{0} in {1}".format(
                        #     guid, "vllinks"))
                        continue
                    vlid_tuple = self.vltxport_table[guid]
                    vl_id = vlid_tuple[0][0]
                    subvl_id = vlid_tuple[0][1]
                    txport.__setitem__("VLID", vl_id)
                    txport.__setitem__("SubVLID", subvl_id)
                    txport.__setitem__("RequiredSubVLID", subvl_id)
            qlog.info("refill rgw xml:{}...".format(xml_path))
            xml2file(root_elem._elem, xml_path)

    def fetch_VLid_txtable(self, vlpath: str):
        """
        """
        vltxport_table: Dict[str, tuple(str, str)] = dict()
        vl_root: str = xmlpuller.get(vlpath).getroot()
        txport_refs = x3(vl_root).selectall(".//ComPortTx")
        for txport_ref in txport_refs:
            port_ref_id = txport_ref.select("Port_Ref").attrib("Guid")
            vl_id = txport_ref.parent().attrib("ID")
            sub_vl_id = txport_ref.attrib("SubVLID")
            tuple_info = (vl_id, sub_vl_id)
            if port_ref_id not in vltxport_table:
                vltxport_table[port_ref_id] = []
            vltxport_table[port_ref_id].append(tuple_info)
        return vltxport_table

    def fetch_vlpathname_table(self, vlpath: str):
        """
        """
        vlrxport_table: Dict[str, tuple(str)] = dict()
        if len(self._es_hwport_network_map ) == 0:
            return vlrxport_table

        vl_root: str = xmlpuller.get(vlpath).getroot()
        virtualLinks = x3(vl_root).selectall("VirtualLink")

        for virtualLink in virtualLinks:
            #Dict[]
            pathname_table: Dict[str,Dict[str, str]] = dict()
            VLPaths = virtualLink.selectall("VLPath")
            for VLPath in VLPaths:
                Destination = VLPath.attrib("Destination")
                pathname = VLPath.attrib("Name")
                dest_list = Destination.split(",")
                ActualPath = VLPath.attrib("ActualPath")
                rxhw = ActualPath.split(",")[-1]
                network = self._es_hwport_network_map[rxhw]
                for dest in dest_list:
                    if dest not in pathname_table:
                        pathname_table[dest] = dict()
                    pathname_table[dest][network] = pathname

            ComPortRxs = virtualLink.selectall("ComPortRx")
            for ComPortRx in ComPortRxs:
                rxports = ComPortRx.selectall("Port_Ref")
                for rxport in rxports:
                    rxport_id = rxport.attrib("Guid")
                    rxport_name = rxport.attrib("Name")
                    
                    #可能因为actualpath为空，没有分配vlpath
                    if rxport_name not in pathname_table:
                        continue
                    rxport_icd = x3(self._icdreader.getelem(rxport_id))
                    network = rxport_icd.attrib("Networks")
                    if network == "Both":
                        if "A" in pathname_table[rxport_name]:
                            network = "A"
                        else:
                            network = "B"
                    pathname = pathname_table[rxport_name][network]
                    tuple_info = (pathname)
                    if rxport_id not in vlrxport_table:
                        vlrxport_table[rxport_id] = []
                    vlrxport_table[rxport_id].append(tuple_info)
        return vlrxport_table

    def fetch_icd_rport_table(self, icd_list: List[str])->Dict[str, x3]:
        """
        """
        icd_rport_table: Dict[str, List[x3]] = dict()
        for icd_path in icd_list:
            icd_root: str = xmlpuller.get(icd_path).getroot()
            dataflow_refs = x3(icd_root).selectall(".//Dataflow_Ref")
            for dataflow_ref in dataflow_refs:
                rport = dataflow_ref.parent()
                rps = rport.selectall("RP")
                for rp in rps:
                    rp_guid = rp.attrib("Guid")
                    if rp_guid not in icd_rport_table:
                        icd_rport_table[rp_guid] = []
                    icd_rport_table[rp_guid].append(rport)
        return icd_rport_table

    def fetch_rgw_txport_table(self, rgw_list: List[str]):
        """
        """
        rgw_txport_table: Dict[str, List[x3]] = dict()
        for rgw_path in rgw_list:
            rgw_root: str = xmlpuller.get(rgw_path).getroot()
            gw_pubrefs = x3(rgw_root).selectall(".//Gw_Pub_Ref")
            for gw_pubref in gw_pubrefs:
                txport = self.txport(gw_pubref)
                if txport is None:
                    qlog.error("cant gw_pubref elem' txport,gw_pubref'DestGuid:{0}".format(
                        gw_pubref.attrib("DestGuid")))
                    continue
                dest_guid = gw_pubref.attrib("DestGuid")
                if dest_guid not in rgw_txport_table:
                    rgw_txport_table[dest_guid] = []
                rgw_txport_table[dest_guid].append(txport)
        return rgw_txport_table

    def remove_dataflow_nodes(self, elem: x3):
        for dataflow in elem.selectall("Dataflow_Ref"):
            dataflow.remove()

    def txport(self, elem: x3):
        parent = elem.parent()
        if not parent:
            return None
        if "PORT" in parent._elem.tag.upper():
            return parent
        else:
            return self.txport(parent)
