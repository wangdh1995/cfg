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

import math
import os
import re
from copy import copy, deepcopy
from typing import (Any, Dict, FrozenSet, Hashable, Iterator, List, NamedTuple,
                    Optional, Set, Tuple)

from lxml import etree
from quixote.core import QNode, qlog
from x3 import x3, xml2file,xml2tree
from .icdfiles import IcdReader, NetworkTopo, view_phygraph
DEBUG = False
import common
import tools
from tools import fold_tuplelist, xmlelempuller, xmlpuller

# from .__init__ import DEBUG
from .rgwelemdefs import *

if DEBUG:
    def ret_str():
        return ""
    uuid.uuid4 = ret_str


class RgwA429InBuild(QNode):
    # Structure of RGW file as follow
    """
    ## ---- Root --
    <RemoteGateway>[1]

        ## ---- Part 1 --
        <A429Port |RS422Port>[+]
            <Dataflow_Ref/>[1]

        ## ---- Part 2 --
        <HFSamplingPort |HFQueuingPort>[*]
            <A664Message>[1]
                <DS>[+]
                    <A429Word |RS422Word>[1]
                        <DP>[+]
                            <Gw_Pub_Ref/>[*]
                        </DP>
                        <Gw_Pub_Ref/>[*]
                        <Copy_Ref/>[1]
    """

    def __init__(self, *, version: str, outdir: str,icdreader:IcdReader):
        super().__init__()

        self.const.version: str = version
        self.icdreader = icdreader
        
        self.const.outdir: str = outdir

        self.qin.rgw_linked_dport_rport_table: Dict[str, Dict[x3, List[x3]]] = {
        }

        self.qin.rgw_dpe_rp_table : Dict[str, Dict[x3, List[x3]]]  = {}

        # [(APP_NAME, ROOT_TAG, FILE_PATH, APP_CLASS_NAME, CLASS_ROOT_TAG, CLASS_FILE_PATH)]
        self.qin.app_type_class_fpathlist: List[Tuple[str, str, str, str, str, str]] = [
        ]

        # [(RDIU_HW_NAME, IPADDRESS)]
        self.qin.rdiu_ipaddresslist: List[Tuple[str, str]] = []

        self.var.app_classfpath_map: Dict[str, str] = {}

        # node's variant value
        self.var.current_generating_rdiu: str = ""
        # ((Gw_Pub_Ref.SrcGuid, ))
        self.var.ds_dp_rp_set: Set[Tuple[str, str]]

        # TODO:  very hack move, should replace later, place message in another rgw path [Issue01 "_1" message]
        #          <Gw_Pub_Ref DestName="HF_IDULEFTOUTBOARD.IASC_1B_CabinPressureDiff" DestGuid="a031111de-0db9-4d2f-9888-20a54a37964aa"/>
        #          <Gw_Pub_Ref DestName="HF_IDULEFTOUTBOARD.IASC_1B_CabinPressureDiff_1" DestGuid="aa4a47b6c-752d-4333-91d9-6121fde8aa7ba"/>
        self.const.split_msg_rgw_route: bool = True
        # ((dp_guid, rp_guid))   Record Gw_Pub_Ref has been already defined in any of RGW in DS node
        self.var.rp_guid_set_in_ds: Set[str] = set()

        self.lruport_linked_rdiuports = self.fetch_hwport_rdiuports_link()
        #! todo

    def update(self) -> bool:

        self.var.app_classfpath_map = dict(
            (app, clsfpath) for app, _, fpath, _, _, clsfpath in self.qin.app_type_class_fpathlist)
        rdiu_ipaddress_map: Dict[str, str] = dict(
            (rdiu, ipaddress) for rdiu, ipaddress in self.qin.rdiu_ipaddresslist)

        for rdiu in sorted(self.qin.rgw_linked_dport_rport_table.keys()):
            self.var.current_generating_rdiu = rdiu
            dport_rport_table = self.qin.rgw_linked_dport_rport_table[rdiu]

            # ---------- Part 0 ----------
            rgw_remotegateway: etree._Element = self.xcreate_root_remotegateway_node(
                rdiu, rdiu_ipaddress_map[rdiu])
            # ---------- !Part 0 ----------

            # ---------- Part 1 ----------
            # create a429 receive ports
            rgw_a429portlist: List[etree._Element] = self.xcreate_receive_a429port_nodes(
                list(dport_rport_table.keys()), app_classfpath_map=self.var.app_classfpath_map)

            for rgw_a429port in rgw_a429portlist:
                rgw_remotegateway.append(rgw_a429port)
            # ---------- !Part 1 ----------

            dports_regular: Set[x3] = set()  # regular dports
            dports_merge: Set[FrozenSet[x3]] = list()  # dports needs merge
            dports_merge, dports_regular = self._split_dport_rport_table_into_merged_and_regular_V2(
                dport_rport_table)

            if len(dports_merge) > 0:
                qlog.critical(
                    "A429 ports should be merged {}".format(dports_merge))

            # ---------- Part 2 ----------
            # create merged a664 send ports

            rgw_a664portlist: List[etree._Element] = self.xcreate_send_merged_a664port_nodes(
                dports_merge, rgw_a429portlist, rdiu)
            # create a664 send ports
            dport_rport_table_regular = dict(
                (dport, dport_rport_table[dport]) for dport in dports_regular)
            rgw_a664portlist += self.xcreate_send_a664port_nodes(
                dport_rport_table_regular, rgw_a429portlist, rdiu)

            if len(rgw_a429portlist) == 0 and len(rgw_a664portlist) ==0:
                continue
                
            #zhual add 同一个A664Port下的RP所在接收端口不能再同一个HardWare下
            # rgw_a664port_new_list = tools.a664ports_group_by_sameRxHw(rgw_a664portlist,self.icdreader)
            # for a664port_new in rgw_a664port_new_list:
            #     print("Create a664port_new: " + a664port_new.attrib["Name"])
            #     rgw_a664portlist.append(a664port_new)
            #end
        
            if not DEBUG:
                HFS_COUNT = 0
                HFQ_COUNT = 0
                for rgw_a664port in sorted(rgw_a664portlist, key=lambda x: x.attrib['Name']):
                    name = rgw_a664port.attrib["Name"]
                    type_ = name[:name.find('?')]
                    a664msg = x3(rgw_a664port).select(".//A664Message")
                    a664msg_name = a664msg.attrib("Name")
                    if type_ == 'HFS':
                        HFS_COUNT += 1
                        rgw_a664port.attrib['Name'] = name.replace(
                            '?', str(HFS_COUNT), 1)
                        a664msg.__setitem__('Name',a664msg_name +"_S_"+str(HFS_COUNT))
                    elif type_ == 'HFQ':
                        HFQ_COUNT += 1
                        rgw_a664port.attrib['Name'] = name.replace(
                            '?', str(HFQ_COUNT), 1)
                        a664msg.__setitem__('Name',a664msg_name +"_Q_"+str(HFQ_COUNT))

            for rgw_a664port in sorted(rgw_a664portlist, key=lambda x: x.attrib['Name']):
                rgw_remotegateway.append(rgw_a664port)

            # ---------- !Part 2 ----------

            # ---------- Part 3 -----------
            # modify some global parts

            # ---------- !Part 3 -----------
            self.remove_empty_gwpubref(rgw_remotegateway)
            rgw_fpath = os.path.join(
                self.const.outdir, rgw_remotegateway.attrib["Name"] + '.xml')
            qlog.info("writing xml {}...".format(rgw_fpath))
            # self.sort_all_elems_inplace(x3(rgw_remotegateway))
            xml2file(rgw_remotegateway, rgw_fpath)
            
            #zhual add 重新设置Guid
            # rgw_filw_root = xml2tree(rgw_fpath).getroot()
            # for A664Message in x3(rgw_filw_root).selectall(".//A664Message"):
            #     tools.remove_guid_recursive(A664Message.parent())
            #     tools.set_guid_recursive(A664Message.parent())
            
            # xml2file(rgw_filw_root, rgw_fpath)
            #end
        #!for rdiu, dport_rport_table in self.qin.rgw_linked_dport_rport_table.items():

        return True

    def get_physport(self,lb_portref):
        port_guid = lb_portref.attrib("Guid")
        if port_guid is None:
            return None
        physport = self.icdreader.getelem(port_guid)
        if physport is None:
            return None
        return physport

    def fetch_hwport_rdiuports_link(self):
        logical_xmls:List[str] = self.icdreader._xmltype_fpathlist_dict["LogicalBuses"] \
                        if "LogicalBuses" in self.icdreader._xmltype_fpathlist_dict else None

        lruport_linked_rdiuports:Dict[str,List] = dict()
        if logical_xmls is None:
            return lruport_linked_rdiuports

        for lg_xml in logical_xmls:
            lg_root = x3(tools.xmlpuller.get(lg_xml).getroot())
            for lb in lg_root.selectall(".//LB").filter(lambda x:x.attrib("PhysProtocolType") in ["A429"]):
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


    def remove_empty_gwpubref(self, root: x3):
        a664message_list = x3(root).selectall(".//A664Message")
        for a664message in a664message_list:
            if len(a664message.selectall(".//Gw_Pub_Ref")) == 0:
                txport = a664message.parent()
                txport.remove()

    def txport(self, elem: x3):
        parent = elem.parent()
        if not parent:
            return None
        if "PORT" in parent._elem.tag.upper():
            return parent
        else:
            return self.txport(parent)
    def msg_in_other_rgw_route(self, rp: x3, dp:x3,dstapp_name_set: Set[str])->bool:
        #! [Issue01 "_1" message]
        if self.const.split_msg_rgw_route:
            if tools.elem_app_name(rp) in dstapp_name_set:
                rp_phys = tools.port_physical_name(self.txport(dp),porttags=frozenset(
                        ['A429Port', 'RS422Port', 'CANPort', 'AnalogPort', 'HFSamplingPort', 'HFQueuingPort']))
                rdiu_portas_array = self.lruport_linked_rdiuports[rp_phys]
                if len(rdiu_portas_array) > 1:
                    return True
            if rp.attrib("Guid") in self.var.rp_guid_set_in_ds:
                return True
            dstapp_name_set.add(tools.elem_app_name(rp))
            self.var.rp_guid_set_in_ds.add(rp.attrib("Guid"))
        return False

    def sort_all_elems_inplace(self, root: x3):
        root._elem[:] = sorted(root._elem, key=lambda x: x.tag +
                               (x[0].attrib.get("Name") or x[0].attrib["SrcName"]))
        a664message_list = root.selectall(".//A664Message")
        for a664message in a664message_list:
            a664message._elem[:] = sorted(
                a664message._elem, key=lambda x: x.tag + x.attrib["Name"])

        dp_list = root.selectall(".//A664Message/DS/A429Word/DP")
        for dp in dp_list:
            dp._elem[:] = sorted(
                dp._elem, key=lambda x: x.tag + x.attrib["DestName"])

        word_list = root.selectall(".//A664Message/DS/A429Word")
        for word in word_list:
            gw_pub_ref_list = deepcopy(word.selectall("Gw_Pub_Ref"))
            word.selectall("Gw_Pub_Ref").remove()
            gw_pub_ref_list = sorted(
                gw_pub_ref_list, key=lambda x: x.tag + x.attrib("DestName"))
            for gw_pub_ref in gw_pub_ref_list:
                word._elem.append(gw_pub_ref._elem)

        for port in root._elem:
            port[:] = sorted(port, key=lambda x: x.tag +
                             (x.attrib.get("Name") or x.attrib["SrcName"]))

    def _split_dport_rport_table_into_merged_and_regular_V2(self, dport_rport_table: Dict[x3, List[x3]]) -> Tuple[List[x3], Set[x3]]:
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

    def _split_dport_rport_table_into_merged_and_regular(self,
                                                         dport_rport_table: Dict[x3, List[x3]]) -> Tuple[Set[FrozenSet[x3]], Set[x3]]:
        """
        Returns:
            Tuple[0] = [[dp_needs_merged]:FrozenSet]:Set - Merge List
            Tuple[1] = [dp_regular] - Regular one to one DP list
        """
        rport_dport_table: Dict[x3, List[x3]] = self._inverse_linked_dport_rport_table(
            dport_rport_table)
        # DP               RP
        # 1 o========┐---o 3
        #            |
        # 2 o--------┴===o 4
        #
        # now we need to merge DP Port [1, 2] because they both send message to RP port 4
        # {RP, [DP]}
        rport_multidport_table: Dict[x3, List[x3]] = {}
        for rport, dportlist in rport_dport_table.items():
            if len(dportlist) <= 1:
                continue
            rport_multidport_table[rport] = dportlist
        #!for

        dports_needs_merge: Set[FrozenSet[x3]] = set(
            frozenset(multidport) for multidport in rport_multidport_table.values())

        regular_dports: Set[x3] = set(dport_rport_table.keys())
        for dportlist in dports_needs_merge:  # type: ignore
            for dport in dportlist:
                regular_dports.discard(dport)
        #!for
        return (dports_needs_merge, regular_dports)

    def _inverse_linked_dport_rport_table(self,
                                          linked_dport_rport_table: Dict[x3, List[x3]]) -> Dict[x3, List[x3]]:
        """
        """
        inverse_linked_dport_rport_table: Dict[x3, List[x3]] = {}
        inverse_dport_rport_list: List[Tuple[x3, x3]] = []
        for dport, rportlist in linked_dport_rport_table.items():
            for rport in rportlist:
                inverse_dport_rport_list.append((rport, dport))
        #!for
        inverse_dport_rport_table = tools.fold_tuplelist(
            inverse_dport_rport_list)  # type: ignore
        #!for
        return inverse_dport_rport_table

    def xcreate_gateway_ref(self, rgw_dport: x3, rdiu: str):
        # construct Gateway_Ref elems
        gwrf = Gateway_Ref()
        # match = re.search(r'\d+$', rdiu)
        # idx = match.group() if match else ''
        gwrf.SrcName = "{0}.{1}".format('RGW_{0}_{1}_In'.format(
            rdiu, 'A429'), rgw_dport.attrib("Name"))
        gwrf.SrcGuid = rgw_dport.attrib("Guid")
        gwrf = etree.Element('Gateway_Ref', gwrf.toOrderedDict())
        return gwrf

    def xcreate_root_remotegateway_node(self, rdiu: str, ipaddress: str):
        root = RemoteGateway()
        # match = re.search(r'\d+$', rdiu)
        # idx = match.group() if match else ''

        root.Name = 'RGW_{0}_{1}_In'.format(rdiu, 'A429')  # type: ignore
        root.XsdVersion = '1.0'  # type: ignore
        root.Hardware = rdiu
        root.IpAddress = ipaddress[:ipaddress.rfind(
            '.')] + '.4'  # type: ignore

        return etree.Element('RemoteGateway', root.toOrderedDict())

    def xcreate_receive_a429port_nodes(self, dport_list: List[x3], *, app_classfpath_map: Dict[str, str]):
        """create receive a429 ports corresponding to a429 ports who want send message to a664
        This api should be re-designed ... emm....
        Arguments:
            app_classfpath_map: app name pair with class's filepath for xmlelempuller
        """
        receive_a429port_nodes: List[etree._Element] = []
        for dport in dport_list:
            app: str = tools.elem_app_name(dport)
            app_class_fpath: str = app_classfpath_map[app]
            dport_class_guid: str = dport.attrib("GuidDef")
            dport_class_elem: etree._Element = tools.xmlelempuller.get(
                app_class_fpath, dport_class_guid)

            if dport_class_elem is None:
                qlog.error("dport class definition not found {}".format({
                    "dport-guid": dport.attrib("Guid"),
                    "dport-class-filepath": app_class_fpath,
                    "dport-class-guid": dport_class_guid
                }))
                continue

            dport_class: x3 = x3(dport_class_elem)

            elem = A429Port()
            elem.Name = "pi{0}_{1}".format(dport.attrib(
                "Name", "poUndefined")[2:], app)  # type: ignore
            elem.ActivityTimeout = dport_class.attrib("ActivityTimeout") or str(
                int(dport_class.attrib("RefreshPeriod", "0")) * 3)  # type: ignore
            elem.Direction = "Destination"  # type: ignore
            elem.SamplePeriod = "5"  # type: ignore
            elem.Physical = tools.port_physical_name(dport, porttags=frozenset(
                ['A429Port', 'RS422Port', 'CANPort', 'AnalogPort']))  # type: ignore

            sub_elem = Dataflow_Ref()  # type: ignore
            sub_elem.SrcName = "{0}.{1}".format(
                app, dport.attrib("Name"))  # type: ignore
            sub_elem.SrcGuid = dport.attrib("Guid")  # type: ignore

            elem = etree.Element('A429Port', elem.toOrderedDict())
            sub_elem = etree.Element('Dataflow_Ref', sub_elem.toOrderedDict())

            elem.append(sub_elem)  # type: ignore
            receive_a429port_nodes.append(elem)

        return receive_a429port_nodes

    def xcreate_send_merged_a664port_nodes(self, merged_dports: List[etree._Element], rgwport_list: List[etree._Element], rdiu: str) -> List[etree._Element]:
        """
        return rgw hfsqport list
        rgw xml structure will be  like below:
        <HFSamplingPort> or <HFQueuingPort>
            <A664Message >
                <DS>
                    <DP/>
                    ...
                </DS>
                <DS>
                    <DP> or  <A429Word>[+]  
                        <Copy_Ref/>      
                        <Gw_Pub_Ref/>
                        ...
                    </DP>
                </DS>
            </A664Message>
            <Gateway_Ref />
            <Gateway_Ref/>
            <Gateway_Ref/>
            ...
        </HFSamplingPort>
        ...
        </HFSamplingPort>
        """
        rgw_hfsqport_list: List[etree._Element] = []

        dport_rport_table = self.qin.rgw_linked_dport_rport_table[rdiu]
        for dports in merged_dports:
            dport = list(dports)[0]
            channel = tools.elem_only_child(dport)
            if channel is None:
                qlog.error("dport error, only child canmessage error {}".format(
                    {"node-guid": dport.attrib("Guid")}))
                continue

            # @NeZha: Maybe there are rportlist with different types?
            rport_tags = [x.tag for x in dport_rport_table[dport]]
            if 'A653SamplingPort' in rport_tags or 'HFSamplingPort' in rport_tags:
                rport_tag = 'A653SamplingPort'
            else:
                rport_tag = 'A653QueuingPort'

            # hfsqport = HFQPort() # type: ignore
            if rport_tag in ['A653SamplingPort', 'HFSamplingPort']:
                hfsqport = HFSPort()  # type: ignore
                hfsqport.Name = "HFS?_O_{}_A664_{}_Port".format(
                    tools.elem_app_name(dport), channel.attrib("Name"))  # type: ignore

            elif rport_tag in ['A653QueuingPort', 'HFQueuingPort']:
                hfsqport = HFQPort()  # type: ignore
                hfsqport.QueueLength = '2'  # type: ignore
                hfsqport.Name = "HFQ?_O_{}_A664_{}_Port".format(
                    tools.elem_app_name(dport), channel.attrib("Name"))  # type: ignore

            hfsqport.Direction = self.elem_classdef(dport).attrib("Direction")
            hfsqport.Networks = "Both"
            hfsqport.RefreshPeriod = self.elem_classdef(
                dport).attrib("RefreshPeriod")

            if rport_tag in ['A653SamplingPort', 'HFSamplingPort']:
                rgw_hfsqport = etree.Element(
                    "HFSamplingPort", hfsqport.toOrderedDict())
            elif rport_tag in ['A653QueuingPort', 'HFQueuingPort']:
                rgw_hfsqport = etree.Element(
                    "HFQueuingPort", hfsqport.toOrderedDict())
            else:
                raise Exception("Nani")

            rgw_a664message = self.xcreate_merged_a664message(
                sorted(list(dports), key=lambda x: x.attrib("Name")))
            rgw_hfsqport.set('MessageSize', rgw_a664message.get(
                'MessageSize'))  # glzhu add, 2018-11-26
            rgw_hfsqport.append(rgw_a664message)

            for dport in dports:
                for rgwport in rgwport_list:
                    dataflow = x3(rgwport)
                    if tools.elem_only_child(dataflow).attrib("SrcGuid") != dport.attrib("Guid"):
                        continue
                    gateway_ref = self.xcreate_gateway_ref(dataflow, rdiu)
                    rgw_hfsqport.append(gateway_ref)

            rgw_hfsqport_list.append(rgw_hfsqport)
        return rgw_hfsqport_list

    def xcreate_a664_ds(self, a429channel: x3, dpe_rp_table: Dict[x3, List[x3]]) -> List[etree._Element]:
        """
        # <A429Port>             or      <RS422Port>               --->|  <A653SamplingPort | HFSamplingPort | A653QueuingPort | HFQueuingPort>
        #   <A429Channel>[1]                <RS422Message>[1]          |    <RP>[+]
        #       <A429Word>[+]                   <RS422Word>[+]         |      <Pub_Ref>[1]
        #           <DP>[+]                         <DP>[+]            |
        #
        # -------- create a664 message -------- #
        #   <A664Message>[1]
        #     <DS>[+]
        #       <A429Word |RS422Word>[1]
        #         <DP>[+]
        #           <Gw_Pub_Ref/>[*]
        #         </DP>
        #         <Gw_Pub_Ref/>[*]
        #         <Copy_Ref/>[1]
        """

        rgw_ds_list: List[etree._Element] = []
        a429channel_classdef = self.elem_classdef(a429channel)

        if a429channel_classdef and a429channel_classdef.attrib("A429ProtocolType", "") == "Block-Oriented":
            # qlog.warn("A429ProtocolType=Block-Oriented has met {}".format({
            #     "a429channel_class-guid": a429channel_classdef.attrib("Guid"),
            #     "a429channel-guid": a429channel.attrib("Guid")
            #     }))
            # TODO: Im not sure, this is written by ZHUGUOLIANG
            if True:  # a429channel in dpe_rp_table:
                ds = DS()
                ds.Name = a429channel.attrib("Name")
                ds.DsDataProtocolType = 'Parametric data'
                # ds.DataSetSize = '892'
                ds.DataSetSize = '2612'
                rgw_ds = etree.Element("DS", ds.toOrderedDict())

                # for i, x in enumerate(zip(['PAD', 'LENGTH', 'BLOCK'], ['PAD', 'UINT', 'BLK'], ['16', '16', '7104'])):
                for i, x in enumerate(zip(['PAD', 'LENGTH', 'BLOCK'], ['PAD', 'UINT', 'BLK'], ['16', '16', '20864'])):
                    dp = DP()
                    dp.Name = x[0]
                    dp.DataFormatType = x[1]
                    dp.ParameterSize = x[2]  # add ParameterSize
                    dp.BitOffsetWithinDS = str(16 * i)
                    dp.TransmissionIntervalMinimum = a429channel_classdef.attrib(
                        "TransmissionIntervalMinimum")
                    rgw_dp = etree.Element('DP', dp.toOrderedDict())
                    rgw_ds.append(rgw_dp)

                rp_list = set(dpe_rp_table.get(a429channel, []))
                dstapp_name_set: Set[str] = set()
                for rp in rp_list:
                    if self.msg_in_other_rgw_route(rp,a429channel, dstapp_name_set) is True:
                        continue
                    # gw_pub_ref
                    gw_pub_ref = Gw_Pub_Ref()
                    gw_pub_ref.DestName = "{0}.{1}".format(
                        tools.elem_app_name(rp), rp.attrib("Name"))
                    gw_pub_ref.DestGuid = rp.attrib("Guid")
                    rgw_gw_pub_ref = etree.Element(
                        "Gw_Pub_Ref", gw_pub_ref.toOrderedDict())
                    rgw_ds.append(rgw_gw_pub_ref)

                dstapp_name_set = set()
                for a429owrd in a429channel.selectall("A429Word"):
                    for rp in  dpe_rp_table.get(a429owrd, []):
                        if self.msg_in_other_rgw_route(rp,a429owrd, dstapp_name_set) is True:
                            continue
                        # gw_pub_ref
                        gw_pub_ref = Gw_Pub_Ref()
                        gw_pub_ref.DestName = "{0}.{1}".format(
                            tools.elem_app_name(rp), rp.attrib("Name"))
                        gw_pub_ref.DestGuid = rp.attrib("Guid")
                        rgw_gw_pub_ref = etree.Element(
                            "Gw_Pub_Ref", gw_pub_ref.toOrderedDict())
                        rgw_ds.append(rgw_gw_pub_ref)
      

                # --- Rule 8 ---
                # copy_ref
                copy_ref = Copy_Ref()
                copy_ref.SrcName = "{0}.{1}".format(
                    tools.elem_app_name(a429channel), a429channel.attrib("Name"))
                copy_ref.SrcGuid = a429channel.attrib("Guid")
                rgw_copy_ref = etree.Element(
                    'Copy_Ref', copy_ref.toOrderedDict())
                rgw_ds.append(rgw_copy_ref)
                #! --- Rule 8 ---
                if len(x3(rgw_ds).selectall(".//Gw_Pub_Ref")) >0:
                    rgw_ds_list.append(rgw_ds)
            #!if
            return sorted(rgw_ds_list, key=lambda x: x.attrib["Name"])

        rp_list = dpe_rp_table.get(a429channel, [])
        rgw_gw_pub_channel_list: List[etree.Element] = list()
        dstapp_name_set: Set[str] = set()
        for rp in rp_list:
            if self.msg_in_other_rgw_route(rp, a429channel,dstapp_name_set) is True:
                continue
            gw_pub_ref = Gw_Pub_Ref()
            gw_pub_ref.DestName = "{0}.{1}".format(
                tools.elem_app_name(rp), rp.attrib("Name"))
            gw_pub_ref.DestGuid = rp.attrib("Guid")
            rgw_gw_pub_ref = etree.Element(
                "Gw_Pub_Ref", gw_pub_ref.toOrderedDict())
            rgw_gw_pub_channel_list.append(rgw_gw_pub_ref)

        for a429word in a429channel.selectall("A429Word"):
            ds = DS()
            ds.Name = a429word.attrib("Name")
            ds.DsDataProtocolType = "Parametric data"
            ds.DataSetSize = "4"
            rgw_ds = etree.Element("DS", ds.toOrderedDict())

            # --- Now it looks like this ---
            # <DS>
            #

            # no_found: bool = a429word not in dpe_rp_table

            # if no_found:
            #     for dp in a429word:
            #         if dp not in dpe_rp_table:
            #             continue
            #         no_found = False
            #         break
            #     #!for
            # #!if

            # if no_found: #if any of dp not found in dpe_rp_table ???
            #     qlog.warn("Neither A429Word or its DP found in `dpe_rp_table`, you should check it")
            #     continue

            rgw_a429word = A429Word()
            rgw_a429word.Name = a429word.attrib("Name")
            rgw_a429word.BitOffsetWithinDS = "0"  # because it is only one in DS
            rgw_a429word = etree.Element(
                "A429Word", rgw_a429word.toOrderedDict())

            for rgw_pubref_inchannel in rgw_gw_pub_channel_list:
                rgw_a429word.append(rgw_pubref_inchannel)
            rgw_ds.append(rgw_a429word)

            # --- Now it looks like this ---
            # <DS>
            #   <A429Word>[1]
            #

            for dp in a429word:
                dp_def = self.elem_classdef(dp)
                rgw_dp = deepcopy(dp_def)
                tools.remove_guid_recursive(rgw_dp)
                tools.set_guid_recursive(rgw_dp)

                rgw_a429word.append(rgw_dp._elem)
                # --- Now it looks like this ---
                # <DS>
                #   <A429Word>[1]
                #     <DP>[+]
                #
                if dp in dpe_rp_table:
                    dstapp_name_set: Set[str] = set()
                    #! [Issue01 "_1" message]
                    for rp in dpe_rp_table[dp]:
                        if self.msg_in_other_rgw_route(rp,dp, dstapp_name_set) is True:
                            continue
                        # gw_pub_ref
                        gw_pub_ref = Gw_Pub_Ref()
                        gw_pub_ref.DestName = "{0}.{1}".format(
                            tools.elem_app_name(rp), rp.attrib("Name"))
                        gw_pub_ref.DestGuid = rp.attrib("Guid")
                        rgw_gw_pub_ref = etree.Element(
                            "Gw_Pub_Ref", gw_pub_ref.toOrderedDict())
                        rgw_dp._elem.append(rgw_gw_pub_ref)
                    #!for
                #!if
            #!for

            # --- Now it may looks like this ---
            # <DS>
            #   <A429Word>[1]
            #     <DP>[+]
            #       <Gw_Pub_Ref/>[*]
            #     </DP>
            #
            if a429word in dpe_rp_table:
                # 一对多 冗余
                # [Issue01 "_1" message]
                dstapp_name_set: Set[str] = set()
                #! [Issue01 "_1" message]
                for rp in dpe_rp_table[a429word]:
                    if self.msg_in_other_rgw_route(rp,a429word, dstapp_name_set) is True:
                        continue
                    # gw_pub_ref
                    gw_pub_ref = Gw_Pub_Ref()
                    gw_pub_ref.DestName = "{0}.{1}".format(
                        tools.elem_app_name(rp), rp.attrib("Name"))
                    gw_pub_ref.DestGuid = rp.attrib("Guid")
                    rgw_gw_pub_ref = etree.Element(
                        "Gw_Pub_Ref", gw_pub_ref.toOrderedDict())
                    rgw_a429word.append(rgw_gw_pub_ref)
                #!for
            #!if

            # --- Now it may looks like this ---
            # <DS>
            #   <A429Word>[1]
            #     <DP>[+]
            #       <Gw_Pub_Ref/>[*]
            #     </DP>
            #     <Gw_Pub_Ref/>[*]
            #
            copy_ref = Copy_Ref()
            copy_ref.SrcName = "{0}.{1}.{2}".format(tools.elem_app_name(
                a429word), a429channel.attrib("Name"), a429word.attrib("Name"))
            copy_ref.SrcGuid = a429word.attrib("Guid")
            rgw_copy_ref = etree.Element("Copy_Ref", copy_ref.toOrderedDict())
            rgw_a429word.append(rgw_copy_ref)

            # --- Now it may looks like this ---
            # <DS>
            #   <A429Word>[1]
            #     <DP>[+]
            #       <Gw_Pub_Ref/>[*]
            #     </DP>
            #     <Gw_Pub_Ref/>[*]
            #     <Copy_Ref/>[1]
            if len(x3(rgw_ds).selectall(".//Gw_Pub_Ref")) >0:
                rgw_ds_list.append(rgw_ds)  # finally
        #!for a429word in a429channel.selectall("A429Word"):
        return rgw_ds_list

    def xcreate_merged_a664message(self, dports_list: List[x3]) -> Optional[etree._Element]:
        """
        # <CanPort>                                     --->|  <A653SamplingPort | HFSamplingPort | A653QueuingPort | HFQueuingPort>
        #   <Canmessage>[1]                                 |    <RP>[+]
        #       <A429Word>[+]   or no   A429Word            |      <Pub_Ref>[1]
        #           <DP>[+]              <DP>[+]            |
        #
        # -------- create a664 message -------- #
        #   <A664Message>[1]
        #     <DS>[+]
        #       <A429Word>[1] or no A429Word node
        #         <DP>[+]
        #           <Gw_Pub_Ref/>[*]
        #         </DP>
        #         <Gw_Pub_Ref/>[*]
        #         <Copy_Ref/>[1]
        """
        rgw_ds_list: List[etree._Element] = list()
        for dport in dports_list:
            channel = tools.elem_only_child(dport)
            channel_classdef = self.elem_classdef(channel)
            if channel_classdef is None:
                qlog.error("canmsgclassdef not found {}".format(
                    {"node-guid": channel.attrib("Guid")}))
                continue
            # 经过测试发现合并的端口不存在有rp指向channel的情况，因此保持原样
            rgw_ds_list += self.xcreate_a664_ds(channel, self.qin.rgw_dpe_rp_table[self.var.current_generating_rdiu])

        rgw_ds_list = sorted(rgw_ds_list, key=lambda x: x.attrib["Name"])
        rgw_ds_with_fss_list: List[etree._Element] = self.xcreate_insert_FSS_inbetween(
            rgw_ds_list)
        if len(rgw_ds_with_fss_list) == 0:
            qlog.error("DS error, canmsg has no DS {}".format(
                {"canmsg-guid": channel.attrib("Guid")}))
        rgw_a664meesage = self.xcreate_a664message_internal(rgw_ds_with_fss_list,
                                                            name=channel.attrib("Name"),
                                                            prototype=channel_classdef.attrib(
                                                                "A429ProtocolType", UD),
                                                            transmission=channel_classdef.attrib(
                                                                "TransmissionIntervalMinimum", UD),
                                                            VLID=UD,
                                                            SubVLID=UD)

        return rgw_a664meesage

    def xcreate_send_a664port_nodes(self, dport_rport_table: Dict[x3, List[x3]], rgwport_list: List[etree._Element], rdiu: str) -> List[etree._Element]:
        """
        ## ---- Part 2 --
        #    <HFSamplingPort |HFQueuingPort>[*]
        #        <A664Message>[1]
        # --- Prerequisites
        # --------------------------------------------------------------------------------------------------------------------------- 
        # [ ** Source XML element structure ** ]                       | [** Destination XML element structure ** ]                   
        # --------------------------------------------------------------------------------------------------------------------------- 
        # <A429Port>             or      <RS422Port>               --->|  <A653SamplingPort | HFSamplingPort | A653QueuingPort | HFQueuingPort>
        #   <A429Channel>[1]                <RS422Message>[1]          |    <RP>[+]
        #       <A429Word>[+]                   <RS422Word>[+]         |      <Pub_Ref>[1]
        #           <DP>[+]                         <DP>[+]            |
        #  --------------------------------------------------------------------------------------------------------------------------- 
        #  [ ** Convert to structure below ** ]     
        #  --------------------------------------------------------------------------------------------------------------------------- 
        # <HFSamplingPort | HFQueuingPort>       <-----   Rule 1: Determined by Destination element XXSamplingPort or XXQueuingPort then copy corresponding attribs from its class definition
        #   <A664Message>[1]                     <-----   Rule 2: Each port has one and only one A664Message convert from A429Channel or RS422Message
        #     <DS>[+]                            <-----   Rule 3: Wrap each A429Word or RS422Word into a DS, just a wrapper  <---->  Rule 3.1: (Issue: 2018-02-15-1)
        #       <A429Word | RS422Word>[1]        <-----   Rule 4: Copy from A429Word or RSSWord
        #         <DP>[+]                        <-----   Rule 5: Copy from A429Word or RSSWord 's DP children
        #           <GW_Pub_Ref>[*]              <-----   Rule 6: Refering to "elem_deltas"(one src DP to many dst Pub_Ref), convert every corresponding dst Pub_Ref to GW_Pub_Ref
        #         </DP>
        #         <GW_Pub_Ref>[*]                <-----   Rule 7: Refering to "elem_deltas"(one src A429Word or RS422Word to many dst Pub_Ref), convert every corresponding dst Pub_Ref to GW_Pub_Ref
        #         <Copy_Ref>[1]                  <-----   Rule 8: Each A429Word or RS422Word has one and only one Copy_Ref copied then converted from its class definition
        #         ------
        #     <DS Name="FSSX">[+]                <-----   Rule 10: FSS generation rules

        # Rule 11: RS422 Port Merge To One if they has DP send to same destination port.
        # ---------------------------------------------------------------------------------------------------------------
        #  HF_BEIDOU.xml                    |                  HF_IDU1.xml | HF_IDU2.xml | HF_IDU3.xml ...
        # ---------------------------------------------------------------------------------------------------------------
        #  <RS422Port>                                         <HFQueuingPort>
        #     <RS422Message>                                     <RP>
        #         <RS422Word>               ------------------     <Pub_Ref>
        #              <DP>     <-----------|                    </>
        #         </>                                            <RP>
        #     </>                            ------------------    <Pub_Ref>
        #   </>                              |                   </>
        #  <RS422Port>                       |                 </>
        #     <RS422Message>                 |   
        #         <RS422Word>                |
        #             <DP>     <-------------|
        #         </>
        #     </>
        #   </>
        """

        rgw_hfsqport_list: List[etree._Element] = []

        for dport, rportlist in dport_rport_table.items():

            a429channel = tools.elem_only_child(dport)
            if a429channel is None:
                qlog.error("dport error, only child a429channel error {}".format(
                    {"node-guid": dport.attrib("Guid")}))
                continue

            a429channelclass = self.elem_classdef(a429channel)
            if a429channelclass is None:
                continue
            # 指向channel的rp会被重新创建一个端口，channel下的word会有指向包含的rp，
            for rgw_a664message in self.xcreate_a664message(a429channel):
                                                                          # 因此可能会创建多个664msg
                if rgw_a664message is None:
                    continue
                # @NeZha: Maybe there are rportlist with different types?
                rport_tags = [x.tag for x in rportlist]
                if 'A653SamplingPort' in rport_tags or 'HFSamplingPort' in rport_tags:
                    rport_tag = 'A653SamplingPort'
                else:
                    rport_tag = 'A653QueuingPort'

                if rport_tag in ['A653SamplingPort', 'HFSamplingPort']:
                    hfsqport = HFSPort()  # type: ignore
                    hfsqport.Name = "HFS?_O_{}_A664_{}_Port".format(
                        tools.elem_app_name(dport), a429channel.attrib("Name"))  # type: ignore

                elif rport_tag in ['A653QueuingPort', 'HFQueuingPort']:
                    hfsqport = HFQPort()  # type: ignore
                    hfsqport.QueueLength = '2'  # type: ignore
                    hfsqport.Name = "HFQ?_O_{}_A664_{}_Port".format(
                        tools.elem_app_name(dport), a429channel.attrib("Name"))  # type: ignore

                hfsqport.Direction = self.elem_classdef(
                    dport).attrib("Direction")
                hfsqport.Networks = "Both"
                hfsqport.RefreshPeriod = self.elem_classdef(
                    dport).attrib("RefreshPeriod")

                if rport_tag in ['A653SamplingPort', 'HFSamplingPort']:
                    rgw_hfsqport = etree.Element(
                        "HFSamplingPort", hfsqport.toOrderedDict())
                elif rport_tag in ['A653QueuingPort', 'HFQueuingPort']:
                    rgw_hfsqport = etree.Element(
                        "HFQueuingPort", hfsqport.toOrderedDict())
                else:
                    raise Exception("Nani")

                dataflow = None
                for rgwport in rgwport_list:
                    dataflow = x3(rgwport)
                    if tools.elem_only_child(dataflow).attrib("SrcGuid") == dport.attrib("Guid"):
                        break
                gateway_ref = self.xcreate_gateway_ref(dataflow, rdiu)

                rgw_hfsqport.set('MessageSize', rgw_a664message.get(
                    'MessageSize'))  # glzhu add, 2018-11-26
                rgw_hfsqport.append(rgw_a664message)
                rgw_hfsqport.append(gateway_ref)
                rgw_hfsqport_list.append(rgw_hfsqport)
        #!for dport, rportlist in dport_rport_table.items():
        return rgw_hfsqport_list

    def xcreate_a664message(self, a429channel: x3) -> Optional[etree._Element]:
        """
        # <A429Port>             or      <RS422Port>               --->|  <A653SamplingPort | HFSamplingPort | A653QueuingPort | HFQueuingPort>
        #   <A429Channel>[1]                <RS422Message>[1]          |    <RP>[+]
        #       <A429Word>[+]                   <RS422Word>[+]         |      <Pub_Ref>[1]
        #           <DP>[+]                         <DP>[+]            |
        #
        # -------- create a664 message -------- #
        #   <A664Message>[1]
        #     <DS>[+]
        #       <A429Word |RS422Word>[1]
        #         <DP>[+]
        #           <Gw_Pub_Ref/>[*]
        #         </DP>
        #         <Gw_Pub_Ref/>[*]
        #         <Copy_Ref/>[1]
        """
        #TODO: debug
        dp_rp_table = self.qin.rgw_dpe_rp_table[self.var.current_generating_rdiu]
        rgw_a664meesage_list: List[etree._Element] = list()

        a429channel_classdef = self.elem_classdef(a429channel)
        if a429channel_classdef is None:
            qlog.error("a429channel_classdef not found {}".format(
                {"node-guid": a429channel.attrib("Guid")}))
            return None
        # 经过测试发现端口存在有rp指向channel的情况，分开处理
        rp_list = dp_rp_table.get(a429channel, [])
        if len(rp_list) > 0 or a429channel_classdef and a429channel_classdef.attrib("A429ProtocolType", "") == "Block-Oriented":
            # 创建一个只包含channel的664msg
            rgw_ds_list1: List[etree._Element] = self.xcreate_a664_block_ds(
                a429channel, dp_rp_table)
            rgw_ds_with_fss_list1: List[etree._Element] = self.xcreate_insert_FSS_inbetween(
                rgw_ds_list1)
            if len(rgw_ds_with_fss_list1) == 0:
                qlog.error("DS error, a429channel has no DS {}".format(
                    {"a429channel-guid": a429channel.attrib("Guid")}))
            rgw_a664meesage1 = self.xcreate_a664message_internal(rgw_ds_with_fss_list1,
                                                                 name=a429channel.attrib( "Name"),
                                                                 prototype="Block-Oriented",
                                                                 transmission=a429channel_classdef.attrib(
                                                                     "TransmissionIntervalMinimum", UD),
                                                                 VLID=UD,
                                                                 SubVLID=UD)
            rgw_a664meesage_list.append(rgw_a664meesage1)
            # 创建channel里的dp和429word的664msg,并返回两个msg，后续姜维每个msg分配一个端口
            rgw_ds_list2: List[etree._Element] = self.xcreate_a664_normal_ds(
                a429channel, dp_rp_table)
            rgw_ds_with_fss_list2: List[etree._Element] = self.xcreate_insert_FSS_inbetween(
                rgw_ds_list2)
            if len(rgw_ds_with_fss_list2) == 0:
                qlog.error("DS error, a429channel has no DS {}".format(
                    {"a429channel-guid": a429channel.attrib("Guid")}))
            rgw_a664meesage2 = self.xcreate_a664message_internal(rgw_ds_with_fss_list2,
                                                                 name=a429channel.attrib("Name"),
                                                                 prototype=a429channel_classdef.attrib(
                                                                     "A429ProtocolType", UD),
                                                                 transmission=a429channel_classdef.attrib(
                                                                     "TransmissionIntervalMinimum", UD),
                                                                 VLID=UD,
                                                                 SubVLID=UD)
            rgw_a664meesage_list.append(rgw_a664meesage2)

        else:
            rgw_ds_list: List[etree._Element] = self.xcreate_a664_normal_ds(
                a429channel, dp_rp_table)
            rgw_ds_with_fss_list: List[etree._Element] = self.xcreate_insert_FSS_inbetween(
                rgw_ds_list)
            if len(rgw_ds_with_fss_list) == 0:
                qlog.error("DS error, a429channel has no DS {}".format(
                    {"a429channel-guid": a429channel.attrib("Guid")}))

            rgw_a664meesage = self.xcreate_a664message_internal(rgw_ds_with_fss_list,
                                                                name=a429channel.attrib("Name"),
                                                                prototype=a429channel_classdef.attrib(
                                                                    "A429ProtocolType", UD),
                                                                transmission=a429channel_classdef.attrib(
                                                                    "TransmissionIntervalMinimum", UD),
                                                                VLID=UD,
                                                                SubVLID=UD)
            rgw_a664meesage_list.append(rgw_a664meesage)
        return rgw_a664meesage_list

    def xcreate_a664_block_ds(self, a429channel: x3, dpe_rp_table: Dict[x3, List[x3]]) -> List[etree._Element]:
        """
        # <A429Port>             or      <RS422Port>               --->|  <A653SamplingPort | HFSamplingPort | A653QueuingPort | HFQueuingPort>
        #   <A429Channel>[1]                <RS422Message>[1]          |    <RP>[+]
        #       <A429Word>[+]                   <RS422Word>[+]         |      <Pub_Ref>[1]
        #           <DP>[+]                         <DP>[+]            |
        #
        # -------- create a664 message -------- #
        #   <A664Message>[1]
        #     <DS>[+]
        #       <A429Word |RS422Word>[1]
        #         <DP>[+]
        #           <Gw_Pub_Ref/>[*]
        #         </DP>
        #         <Gw_Pub_Ref/>[*]
        #         <Copy_Ref/>[1]
        """

        rgw_ds_list: List[etree._Element] = []
        a429channel_classdef = self.elem_classdef(a429channel)
        # qlog.warn("A429ProtocolType=Block-Oriented has met {}".format({
        #     "a429channel_class-guid": a429channel_classdef.attrib("Guid"),
        #     "a429channel-guid": a429channel.attrib("Guid")
        #     }))
        # TODO: Im not sure, this is written by ZHUGUOLIANG
        if True:  # a429channel in dpe_rp_table:
            ds = DS()
            ds.Name = a429channel.attrib("Name")
            ds.DsDataProtocolType = 'Parametric data'
            # ds.DataSetSize = '892'
            ds.DataSetSize = '2612'
            rgw_ds = etree.Element("DS", ds.toOrderedDict())

            # for i, x in enumerate(zip(['PAD', 'LENGTH', 'BLOCK'], ['PAD', 'UINT', 'BLK'], ['16', '16', '7104'])):
            for i, x in enumerate(zip(['PAD', 'LENGTH', 'BLOCK'], ['PAD', 'UINT', 'BLK'], ['16', '16', '20864'])):
                dp = DP()
                dp.Name = x[0]
                dp.DataFormatType = x[1]
                dp.ParameterSize = x[2]  # add ParameterSize
                dp.BitOffsetWithinDS = str(16 * i)
                dp.TransmissionIntervalMinimum = a429channel_classdef.attrib(
                    "TransmissionIntervalMinimum")
                rgw_dp = etree.Element('DP', dp.toOrderedDict())
                rgw_ds.append(rgw_dp)

            rp_list = set(dpe_rp_table.get(a429channel, []))
            dstapp_name_set: Set[str] = set()
            for rp in rp_list:
                if self.msg_in_other_rgw_route(rp, a429channel,dstapp_name_set) is True:
                    continue
                # gw_pub_ref
                gw_pub_ref = Gw_Pub_Ref()
                gw_pub_ref.DestName = "{0}.{1}".format(
                    tools.elem_app_name(rp), rp.attrib("Name"))
                gw_pub_ref.DestGuid = rp.attrib("Guid")
                rgw_gw_pub_ref = etree.Element(
                    "Gw_Pub_Ref", gw_pub_ref.toOrderedDict())
                rgw_ds.append(rgw_gw_pub_ref)

            # --- Rule 8 ---
            # copy_ref
            copy_ref = Copy_Ref()
            copy_ref.SrcName = "{0}.{1}".format(
                tools.elem_app_name(a429channel), a429channel.attrib("Name"))
            copy_ref.SrcGuid = a429channel.attrib("Guid")
            rgw_copy_ref = etree.Element('Copy_Ref', copy_ref.toOrderedDict())
            rgw_ds.append(rgw_copy_ref)
            #! --- Rule 8 ---
            if len(x3(rgw_ds).selectall(".//Gw_Pub_Ref")) >0:
                rgw_ds_list.append(rgw_ds)
        #!if
        return rgw_ds_list

    def xcreate_a664_normal_ds(self, a429channel: x3, dpe_rp_table: Dict[x3, List[x3]]) -> List[etree._Element]:
        """
        # <A429Port>             or      <RS422Port>               --->|  <A653SamplingPort | HFSamplingPort | A653QueuingPort | HFQueuingPort>
        #   <A429Channel>[1]                <RS422Message>[1]          |    <RP>[+]
        #       <A429Word>[+]                   <RS422Word>[+]         |      <Pub_Ref>[1]
        #           <DP>[+]                         <DP>[+]            |
        #
        # -------- create a664 message -------- #
        #   <A664Message>[1]
        #     <DS>[+]
        #       <A429Word |RS422Word>[1]
        #         <DP>[+]
        #           <Gw_Pub_Ref/>[*]
        #         </DP>
        #         <Gw_Pub_Ref/>[*]
        #         <Copy_Ref/>[1]
        """

        rgw_ds_list: List[etree._Element] = []

        rp_list = dpe_rp_table.get(a429channel, [])
        rgw_gw_pub_channel_list: List[etree.Element] = list()
        dstapp_name_set: Set[str] = set()
        for rp in rp_list:
            if self.msg_in_other_rgw_route(rp, a429channel,dstapp_name_set) is True:
                continue
            gw_pub_ref = Gw_Pub_Ref()
            gw_pub_ref.DestName = "{0}.{1}".format(
                tools.elem_app_name(rp), rp.attrib("Name"))
            gw_pub_ref.DestGuid = rp.attrib("Guid")
            rgw_gw_pub_ref = etree.Element(
                "Gw_Pub_Ref", gw_pub_ref.toOrderedDict())
            rgw_gw_pub_channel_list.append(rgw_gw_pub_ref)

        for a429word in a429channel.selectall("A429Word"):
            ds = DS()
            ds.Name = a429word.attrib("Name")
            ds.DsDataProtocolType = "Parametric data"
            ds.DataSetSize = "4"
            rgw_ds = etree.Element("DS", ds.toOrderedDict())

            # --- Now it looks like this ---
            # <DS>
            #

            # no_found: bool = a429word not in dpe_rp_table

            # if no_found:
            #     for dp in a429word:
            #         if dp not in dpe_rp_table:
            #             continue
            #         no_found = False
            #         break
            #     #!for
            # #!if

            # if no_found: #if any of dp not found in dpe_rp_table ???
            #     qlog.warn("Neither A429Word or its DP found in `dpe_rp_table`, you should check it")
            #     continue

            rgw_a429word = A429Word()
            rgw_a429word.Name = a429word.attrib("Name")
            rgw_a429word.BitOffsetWithinDS = "0"  # because it is only one in DS
            rgw_a429word = etree.Element(
                "A429Word", rgw_a429word.toOrderedDict())

            for rgw_pubref_inchannel in rgw_gw_pub_channel_list:
                rgw_a429word.append(rgw_pubref_inchannel)
            rgw_ds.append(rgw_a429word)

            # --- Now it looks like this ---
            # <DS>
            #   <A429Word>[1]
            #

            for dp in a429word:
                dp_def = self.elem_classdef(dp)
                rgw_dp = deepcopy(dp_def)
                tools.remove_guid_recursive(rgw_dp)
                tools.set_guid_recursive(rgw_dp)

                rgw_a429word.append(rgw_dp._elem)
                # --- Now it looks like this ---
                # <DS>
                #   <A429Word>[1]
                #     <DP>[+]
                #
                if dp in dpe_rp_table:
                    dstapp_name_set: Set[str] = set()
                    #! [Issue01 "_1" message]
                    for rp in dpe_rp_table[dp]:
                        if self.msg_in_other_rgw_route(rp,dp, dstapp_name_set) is True:
                            continue
                        # gw_pub_ref
                        gw_pub_ref = Gw_Pub_Ref()
                        gw_pub_ref.DestName = "{0}.{1}".format(
                            tools.elem_app_name(rp), rp.attrib("Name"))
                        gw_pub_ref.DestGuid = rp.attrib("Guid")
                        rgw_gw_pub_ref = etree.Element(
                            "Gw_Pub_Ref", gw_pub_ref.toOrderedDict())
                        rgw_dp._elem.append(rgw_gw_pub_ref)
                    #!for
                #!if
            #!for

            # --- Now it may looks like this ---
            # <DS>
            #   <A429Word>[1]
            #     <DP>[+]
            #       <Gw_Pub_Ref/>[*]
            #     </DP>
            #
            if a429word in dpe_rp_table:
                # 一对多 冗余
                # [Issue01 "_1" message]
                dstapp_name_set: Set[str] = set()
                #! [Issue01 "_1" message]
                for rp in dpe_rp_table[a429word]:
                    if self.msg_in_other_rgw_route(rp, a429word,dstapp_name_set) is True:
                        continue
                    # gw_pub_ref
                    gw_pub_ref = Gw_Pub_Ref()
                    gw_pub_ref.DestName = "{0}.{1}".format(
                        tools.elem_app_name(rp), rp.attrib("Name"))
                    gw_pub_ref.DestGuid = rp.attrib("Guid")
                    rgw_gw_pub_ref = etree.Element(
                        "Gw_Pub_Ref", gw_pub_ref.toOrderedDict())
                    rgw_a429word.append(rgw_gw_pub_ref)
                #!for
            #!if

            # --- Now it may looks like this ---
            # <DS>
            #   <A429Word>[1]
            #     <DP>[+]
            #       <Gw_Pub_Ref/>[*]
            #     </DP>
            #     <Gw_Pub_Ref/>[*]
            #
            copy_ref = Copy_Ref()
            copy_ref.SrcName = "{0}.{1}.{2}".format(tools.elem_app_name(
                a429word), a429channel.attrib("Name"), a429word.attrib("Name"))
            copy_ref.SrcGuid = a429word.attrib("Guid")
            rgw_copy_ref = etree.Element("Copy_Ref", copy_ref.toOrderedDict())
            rgw_a429word.append(rgw_copy_ref)

            # --- Now it may looks like this ---
            # <DS>
            #   <A429Word>[1]
            #     <DP>[+]
            #       <Gw_Pub_Ref/>[*]
            #     </DP>
            #     <Gw_Pub_Ref/>[*]
            #     <Copy_Ref/>[1]
            if len(x3(rgw_ds).selectall(".//Gw_Pub_Ref")) >0:
                rgw_ds_list.append(rgw_ds)  # finally
        #!for a429word in a429channel.selectall("A429Word"):
        return rgw_ds_list

    def xcreate_insert_FSS_inbetween(self, rgw_ds_list: List[etree._Element]) -> List[etree._Element]:
        """
        """
        DSs = rgw_ds_list

        FSB_MAX = 4  # FSS can take at most 4 of FSB
        FSSs = [FSS() for _ in range(math.ceil(len(DSs) / FSB_MAX))]
        for i, fss in enumerate(FSSs):
            fss.Name = 'FSS' + str(i + 1)
            fss.ByteOffsetFSF = '0'
            fss.DataSetSize = '4'  # (Issue: 2018-03-01-3) Is this all 4 ?
            fss.DsDataProtocolType = 'A664_FSS'
            # fss.ByteOffsetWithinMsg = # calculated and assigned later
        FSSs = list(map(lambda x: etree.Element(
            'DS', x.toOrderedDict()), FSSs))

        FSBs = [FSB() for _ in range(len(DSs))]
        for i, fsb in enumerate(FSBs):
            idx = (i // FSB_MAX)
            fsb_idx = i % FSB_MAX
            fsb.Name = 'FSB' + str(i + 1)
            # 24. 16. 8, 0  descending
            fsb.BitOffsetWithinDS = str((FSB_MAX - 1 - fsb_idx) * 8)
            fsb.DataFormatType = 'A664_FSB'
            fsb.ParameterSize = '8'
        FSBs = list(map(lambda x: etree.Element(
            'DP', x.toOrderedDict()), FSBs))

        for i, fsb in enumerate(FSBs):
            idx = (i // FSB_MAX)
            FSSs[idx].append(fsb)

        DSs_new = []
        for i, ods in enumerate(DSs):
            if i % FSB_MAX == 0:
                DSs_new.append(FSSs[i // FSB_MAX])
            DSs_new.append(ods)

        return DSs_new

    def xcreate_a664message_internal(self, rgw_ds_list, *, name, prototype, transmission, VLID, SubVLID) -> etree._Element:
        """
        construct a664message element from arguments
        """
        DSs = rgw_ds_list

        a664message = A664Message()
        a664message.Name = name
        a664message.EdeEnable = 'False'
        a664message.MessageOverhead = '32'
        a664message.MessagePad = '0'
        a664message.VLID = UD
        a664message.SubVLID = UD
        a664message.RequiredSubVLID = a664message.SubVLID
        # a664message.MessageSize  # calculate later

        if prototype == 'Standard Compliant':
            prototype = 'Parametric data'
        elif prototype == 'Block-Oriented':
            prototype = 'A429 Block'

        a664message.MsgDataProtocolType = prototype
        a664message.TransmissionIntervalMinimum = transmission

        a664meesage_elem = etree.Element(
            'A664Message', a664message.toOrderedDict())

        # Fill in orderd ByteOffsetFSF fields
        ByteOffsetFSF = 0
        for i, ds in enumerate(DSs):
            # (Issue: 2018-03-01-3)
            ds.set('ByteOffsetWithinMsg', str((i+1) * 4))
            # (Issue: 2018-03-01-8)
            if ds.attrib.get('Name', 'Undefined').find('FSS') != -1:
                ByteOffsetFSF = int(ds.attrib.get('ByteOffsetWithinMsg', '0'))
            else:
                ds.set('ByteOffsetFSF', str(ByteOffsetFSF))
                ByteOffsetFSF += 1
            a664meesage_elem.append(ds)

        # last DS.ByteOffsetWithinMsg + DS.DataSetSize
        # (Issue: 2018-03-02-1)
        if len(DSs) != 0:
            try:
                message_size = int(DSs[-1].attrib.get('ByteOffsetWithinMsg', '0')
                                   ) + int(DSs[-1].attrib.get('DataSetSize', '0'))
                a664meesage_elem.set('MessageSize', str(message_size))
            except ValueError:
                a664meesage_elem.set('MessageSize', UD)
        else:
            qlog.error(
                "DS element error a429channel has no DS {0}".format(name))

        return a664meesage_elem

    def elem_classdef(self, elem: x3) -> Optional[x3]:
        guiddef = elem.attrib("GuidDef")
        if guiddef is None:
            qlog.error("node attrib error, has no GuidDef {}".format(
                {"node-guid": elem.attrib("Guid")}))
        app = tools.elem_app_name(elem)
        if app is None:
            return None
        classfpath = self.var.app_classfpath_map.get(app)
        if classfpath is None:
            qlog.error("class file not found {}".format({"app": app}))
            return None
        elem_class = tools.xmlelempuller.get(classfpath, guiddef)
        if elem_class is None:
            qlog.error("class file has no elem's class node {}".format({
                "elem-guid": elem.attrib("Guid"),
                "elem-guidef": elem.attrib("GuidDef"),
                "classfilepath": classfpath
            }))
            return None
        return x3(elem_class)


