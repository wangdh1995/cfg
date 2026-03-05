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
import random
import re
from copy import copy, deepcopy
from typing import (Any, Dict, FrozenSet, Hashable, Iterator, List, NamedTuple,
                    Optional, Set, Tuple)

from lxml import etree
from quixote.core import QNode, qlog
from x3 import x3, xml2file
from .icdfiles import IcdReader, NetworkTopo, view_phygraph
DEBUG = False
import common
import tools

# from .__init__ import DEBUG
from .rgwelemdefs import *

if DEBUG:
    def ret_str():
        return ""
    uuid.uuid4 = ret_str


class RgwA664InBuild(QNode):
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

    def __init__(self, version: str, outdir: str,icdreader:IcdReader):
        super().__init__()

        self.icdreader = icdreader

        self.const.outdir: str = outdir

        self.const.version: str = version

        self.qin.rgw_linked_dport_rport_table: Dict[str, Dict[x3, List[x3]]] = {}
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
            rgw_a429portlist: List[etree._Element] = self.xcreate_receive_lowspeed_port_nodes(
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
                    "a664 {} ports should be merged  ".format(len(dports_merge)))

            # ---------- Part 2 ----------
            # create merged a664 send ports
            # create a664 send ports
            dport_rport_table_regular = dict(
                (dport, dport_rport_table[dport]) for dport in dports_regular)

            rgw_a664portlist: List[etree._Element] = self.xcreate_send_port_nodes(
                dport_rport_table_regular, rgw_a429portlist, rdiu)
            rgw_a664portlist += self.xcreate_send_merged_port_nodes(
                rgw_a429portlist, dports_merge, rdiu)

            if len(rgw_a429portlist) == 0 and len(rgw_a664portlist) ==0:
                continue

            # rgw_a664port_new_list = tools.a664ports_group_by_sameRxHw(rgw_a664portlist,self.icdreader)
            # for a664port_new in rgw_a664port_new_list:
            #     rgw_a664portlist.append(a664port_new)

            if not DEBUG:
                HFS_COUNT = 0
                HFQ_COUNT = 0
                for rgw_a664port in rgw_a664portlist:
                    name = rgw_a664port.attrib["Name"]
                    type_ = name[:name.find('?')]
                    if type_ == 'HFS':
                        HFS_COUNT += 1
                        rgw_a664port.attrib['Name'] = name.replace(
                            '?', str(HFS_COUNT), 1)
                    elif type_ == 'HFQ':
                        HFQ_COUNT += 1
                        rgw_a664port.attrib['Name'] = name.replace(
                            '?', str(HFQ_COUNT), 1)

            # for rgw_a664port in sorted(rgw_a664portlist, key=lambda x: x.attrib['Name']):
            for rgw_a664port in rgw_a664portlist:
                rgw_remotegateway.append(rgw_a664port)

            # ---------- !Part 2 ----------

            # ---------- Part 3 -----------
            # modify some global parts

            # ---------- !Part 3 -----------
            self.remove_empty_gwpubref(rgw_remotegateway)
            rgw_fpath = os.path.join(
                self.const.outdir, rgw_remotegateway.attrib["Name"] + '.xml')
            qlog.info("writing xml {}...".format(rgw_fpath))
            xml2file(rgw_remotegateway, rgw_fpath)
        #!for rdiu, dport_rport_table in self.qin.rgw_linked_dport_rport_table.items():

        return True
        
    def remove_empty_gwpubref(self, root: x3):
        lowspeed_port_list = x3(root).selectall(".//CANPort").toarray() + x3(root).selectall(".//A429Port").toarray()\
                            + x3(root).selectall(".//AnalogPort").toarray()
        for lowspeed_port in lowspeed_port_list:
            if len(lowspeed_port.selectall(".//Gw_Pub_Ref")) == 0:
                txport = self._port_parent(lowspeed_port)
                txport.remove()

    def _port_parent(self, subelem: x3) -> Optional[x3]:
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

    def _split_dport_rport_table_into_merged_and_regular_V2(self,
                                                            dport_rport_table: Dict[x3, List[x3]]) -> Tuple[Set[FrozenSet[x3]], Set[x3]]:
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
        inverse_dport_rport_list: List[Tuple[x3, x3]] = []
        for dport, rportlist in linked_dport_rport_table.items():
            for rport in rportlist:
                inverse_dport_rport_list.append((rport, dport))
        #!for
        inverse_dport_rport_table = tools.fold_tuplelist(
            inverse_dport_rport_list)  # type: ignore
        #!for
        return inverse_dport_rport_table

    def xcreate_root_remotegateway_node(self, rdiu: str, ipaddress: str):
        root = RemoteGateway()
        # match = re.search(r'\d+$', rdiu)
        # idx = match.group() if match else ''

        root.Name = 'RGW_{0}_{1}_In'.format(rdiu, 'A664')  # type: ignore
        root.XsdVersion = '1.0'  # type: ignore

        root.IpAddress = ipaddress[:ipaddress.rfind(
            '.')] + '.4'  # type: ignore
        root.Hardware = rdiu
        return etree.Element('RemoteGateway', root.toOrderedDict())

    def xcreate_receive_lowspeed_port_nodes(self, dport_list: List[x3], *, app_classfpath_map: Dict[str, str]):
        """create receive a429 ports corresponding to a429 ports who want send message to a664
        This api should be re-designed ... emm....
        Arguments:
            app_classfpath_map: app name pair with class's filepath for xmlelempuller
        """
        receive_a664port_nodes: List[etree._Element] = []
        if DEBUG:
            num = "?"
        else:
            num = 1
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

            if dport.tag in ['A653SamplingPort', 'HFSamplingPort']:
                elem = HFSamplingPort()
                elem.Name = "HFS{0}_I_{1}".format(
                    num, dport.attrib("Name", "Undefined"))  # type: ignore

            elif dport.tag in ['A653QueuingPort', 'HFQueuingPort']:
                elem = HFQueuingPort()
                elem.Name = "HFQ{0}_I_{1}".format(
                    num, dport.attrib("Name", "Undefined"))  # type: ignore
                elem.QueueLength = "2"
            tmp = dport_class.attrib('ActivityTimeout', 'Undefined')
            if tmp != 'Undefined':
                elem.ActivityTimeout = tmp
            else:
                elem.ActivityTimeout = str(
                    int(dport_class.attrib('RefreshPeriod', '0')) * 3)
            elem.MessageSize = dport_class.attrib('MessageSize', 'Undefined')
            elem.Networks = dport_class.attrib('Networks', 'Undefined')
            elem.Direction = "Destination"  # type: ignore
            elem.PathName = "VLPath" + UD  # str(random.randint(1,100))
            elem.SamplePeriod = "5"  # type: ignore

            sub_elem = Dataflow_Ref()  # type: ignore
            sub_elem.SrcName = "{0}.{1}".format(
                app, dport.attrib("Name"))  # type: ignore
            sub_elem.SrcGuid = dport.attrib("Guid")  # type: ignore

            elem = etree.Element(dport.tag, elem.toOrderedDict())
            sub_elem = etree.Element('Dataflow_Ref', sub_elem.toOrderedDict())

            elem.append(sub_elem)  # type: ignore
            receive_a664port_nodes.append(elem)

        return receive_a664port_nodes

    def xcreate_send_merged_port_nodes(self, rgwport_list: List[etree._Element], merged_dports: List[etree._Element], rdiu: str) -> List[etree._Element]:

        rgw_hfsqport_list: List[etree._Element] = []

        dport_rport_table = self.qin.rgw_linked_dport_rport_table[rdiu]
        dataflow_dict: Dict[str, x3] = dict(
            [(rgwport[0].attrib["SrcGuid"], x3(rgwport)) for rgwport in rgwport_list])
        for dports in merged_dports:
            dport = list(dports)[0]
            for dport1 in dports:
                if  "a6a712724" in dport1.attrib("Guid"):
                    a:int=0
            a429channel = tools.elem_only_child(dport)
            if a429channel is None:
                qlog.error("dport error, only child a429channel error {}".format(
                    {"node-guid": dport.attrib("Guid")}))
                continue
            # @NeZha: Maybe there are rportlist with different types?
            rport_list = dport_rport_table[dport]
            rport = rport_list[0]
            rportclass = self.elem_classdef(rport)
            if rportclass is None:
                continue

            rgw_port_list = self.xcreate_merged_message(
                dports, dport_rport_table)
            
            for rhw_port in rgw_port_list:
                for dport in dports:
                    dataflow: x3 = dataflow_dict[dport.attrib("Guid")]
                    gateway_ref = self.xcreate_gateway_ref(dataflow, rdiu)
                    rhw_port.append(gateway_ref)
                rgw_hfsqport_list.append(rhw_port)
        #!for dport, rportlist in dport_rport_table.items():
        return rgw_hfsqport_list

    def xcreate_send_port_nodes(self, dport_rport_table: Dict[x3, List[x3]], rgwport_list: List[etree._Element], rdiu: str) -> List[etree._Element]:

        rgw_hfsqport_list: List[etree._Element] = []
        dataflow_dict: Dict[str, x3] = dict(
            [(rgwport[0].attrib["SrcGuid"], x3(rgwport)) for rgwport in rgwport_list])
        for dport, rportlist in dport_rport_table.items():
            if  "a6a712724" in dport.attrib("Guid"):
                a:int=0
            # @NeZha: Maybe there are rportlist with different types?
            # rport = rportlist[0]
            for rport in rportlist:
                rportclass = self.elem_classdef(rport)
                if rportclass is None:
                    continue
                dataflow: x3 = dataflow_dict[dport.attrib("Guid")]

                rgw_port_list = self.xcreate_message(dport, rport)
                for rhw_port in rgw_port_list:
                    gateway_ref = self.xcreate_gateway_ref(dataflow, rdiu)
                    rhw_port.append(gateway_ref)
                    # gateway_ref222 = x3(rhw_port).selectall("Gateway_Ref")
                    rgw_hfsqport_list.append(rhw_port)
        #!for dport, rportlist in dport_rport_table.items():
        return rgw_hfsqport_list

    def xcreate_merged_message(self, dports_list: List[x3], dport_rport_table: Dict[x3, List[x3]]) -> Optional[etree._Element]:

        rgw_dport_list: List[etree._Element] = []
        for dport in dports_list:
            rgw_port_list = self.xcreate_message(
                dport, dport_rport_table[dport][0])
            rgw_dport_list.extend(rgw_port_list)
        return rgw_dport_list

    def xcreate_port(self, rport: x3):
        rportclass = self.elem_classdef(rport)
        if rport.tag in ['AnalogPort']:
            hfsqport = AnalogPort_a664_iN()
            hfsqport.Name = "po{0}_{1}".format(rport.attrib("Name", "poUndefined")[
                                               2:], tools.elem_app_name(rport))  # type: ignore
            hfsqport.RIUTemplate = rportclass.attrib(
                'RIUTemplate', 'Undefined')
            hfsqport.UDC = rportclass.attrib('UDC', 'Undefined')

        elif rport.tag in ['CANPort']:
            hfsqport = CANPort_A664_IN()
            hfsqport.Name = "po{0}_{1}".format(rport.attrib("Name", "poUndefined")[
                                               2:], tools.elem_app_name(rport))  # type: ignore
            hfsqport.CANMessageProtocolType = rportclass.attrib(
                'CANMessageProtocolType', 'Undefined')
            hfsqport.MessageID = rport.attrib(
                'MessageID', 'Undefined')
        elif rport.tag in ['A429Port']:
            hfsqport = A429Port_A664_IN()
            hfsqport.Name = "po{0}_{1}".format(rport.attrib("Name", "poUndefined")[
                                               2:], tools.elem_app_name(rport))  # type: ignore            
        elif rport.tag in ['RS422Port']:
            hfsqport = RS422Port_A664_IN()
            hfsqport.Name = "po{0}_{1}".format(rport.attrib("Name", "poUndefined")[
                                               2:], tools.elem_app_name(rport))  # type: ignore

        hfsqport.Direction = 'Source'
        hfsqport.RefreshPeriod = rportclass.attrib("SamplePeriod") or str(
                int(rportclass.attrib("RefreshPeriod", "0")) * 3)  # type: ignore
        hfsqport.Physical = tools.port_physical_name(rport, porttags=frozenset(
            ['AnalogPort', 'CANPort', 'A429Port', 'RS422Port']))  # type: ignore
        if rport.tag in ['AnalogPort']:
            rgw_hfsqport = etree.Element("AnalogPort", hfsqport.toOrderedDict())
        elif rport.tag in ['CANPort']:
            rgw_hfsqport = etree.Element("CANPort", hfsqport.toOrderedDict())
        elif rport.tag in ['A429Port']:
            rgw_hfsqport = etree.Element("A429Port", hfsqport.toOrderedDict())
        elif rport.tag in ['RS422Port']:
            rgw_hfsqport = etree.Element("RS422Port", hfsqport.toOrderedDict())
        else:
            raise Exception("Nani")
        return rgw_hfsqport

    def xcreate_rs422_to_664msg(self, a664msg_in_dport: x3, ds_in_664msg,dport: x3,rport):
        rgw_port_list: List[etree._Element] = []
        dpe_rp_table = self.qin.rgw_dpe_rp_table[self.var.current_generating_rdiu]

        a664msg_classdef = self.elem_classdef(a664msg_in_dport)
        if a664msg_classdef is None:
            return rgw_port_list
        
        if a664msg_classdef.attrib("RS422ProtocolType") == 'RS422 Block':
            hasrp = False
            for dp in ds_in_664msg.selectall("DP"): 
                    if dp in dpe_rp_table:
                        hasrp = True
                        break
            for a429word in ds_in_664msg.selectall("RS422Word"):
                if a429word in dpe_rp_table:
                    hasrp = True
                    break
                for dp in a429word:
                    if dp in dpe_rp_table:
                        hasrp = True
                        break
            if hasrp:
                rgwport = self.xcreate_port(rport)
                rgw_a429channel = RS422Message_A664_IN()
                rgw_a429channel.Name = ds_in_664msg.attrib("Name")
                rgw_a429channel.MessageSize = a664msg_classdef.attrib(
                'MessageSize', 'Undefined')
                rgw_a429channel.RS422ProtocolType = 'Block-Oriented'
                rgw_a429channel.TransmissionIntervalMinimum = a664msg_classdef.attrib(
                    'TransmissionIntervalMinimum', 'Undefined')
                rgw_a429channel = etree.Element(
                    'RS422Message', rgw_a429channel.toOrderedDict())
              
                # if hasrp:
                rgw_copyref = self.xcreate_copyref(dport, ds_in_664msg)
                rgw_a429channel.append(rgw_copyref)
                
                for dp in ds_in_664msg.selectall(".//DP"):
                    if dp in dpe_rp_table:
                        dstapp_name_set: Set[str] = set()
                        for rp in dpe_rp_table[dp]:
                            if self.msg_in_other_rgw_route(rp, dstapp_name_set) is True:
                                continue
                            gw_pub_ref = Gw_Pub_Ref()
                            gw_pub_ref.DestName = "{0}.{1}".format(
                                tools.elem_app_name(rp), rp.attrib("Name"))
                            gw_pub_ref.DestGuid = rp.attrib("Guid")
                            rgw_gw_pub_ref = etree.Element(
                                "Gw_Pub_Ref", gw_pub_ref.toOrderedDict())
                            rgw_a429channel.append(rgw_gw_pub_ref)
                for a429word in ds_in_664msg.selectall(".//RS422Word"):
                    if a429word in dpe_rp_table:
                        dstapp_name_set: Set[str] = set()
                        for rp in dpe_rp_table[a429word]:
                            if self.msg_in_other_rgw_route(rp, dstapp_name_set) is True:
                                continue
                            gw_pub_ref = Gw_Pub_Ref()
                            gw_pub_ref.DestName = "{0}.{1}".format(
                                tools.elem_app_name(rp), rp.attrib("Name"))
                            gw_pub_ref.DestGuid = rp.attrib("Guid")
                            rgw_gw_pub_ref = etree.Element(
                                "Gw_Pub_Ref", gw_pub_ref.toOrderedDict())
                            rgw_a429channel.append(rgw_gw_pub_ref)
                rgwport.append(rgw_a429channel)
                rgw_port_list.append(rgwport)

        else:
            rgwport = self.xcreate_port(rport)
            rgw_a429channel = RS422Message_A664_IN()
            rgw_a429channel.RS422ProtocolType = 'Standard Compliant'
            rgw_a429channel.TransmissionIntervalMinimum = a664msg_classdef.attrib(
                'TransmissionIntervalMinimum', 'Undefined')
            rgw_a429channel.MessageSize = a664msg_classdef.attrib(
                'MessageSize', 'Undefined')
            rgw_a429channel.Name = ds_in_664msg.attrib("Name")
            rgw_a429channel = etree.Element(
                'RS422Message', rgw_a429channel.toOrderedDict())
            rgwport.append(rgw_a429channel)
            for a429word in ds_in_664msg.selectall("RS422Word"):
                copy_word = False
                for dp in a429word:
                    if dp in dpe_rp_table:
                        copy_word = True
                        break
                if a429word in dpe_rp_table:
                    copy_word = True

                if copy_word:
                    rgw_a429word = RS422Word_A664_IN()
                    rgw_a429word.Name = a429word.attrib("Name") 
                    rgw_a429word.RS422WordSize = self.elem_classdef(a429word).attrib("RS422WordSize")  
                    rgw_a429word.RS422WordID = self.elem_classdef(a429word).attrib("RS422WordID")
                    rgw_a429word.BitOffsetWithinDS = "0"  # because it is only one in DS
                    rgw_a429word = etree.Element(
                        "RS422Word", rgw_a429word.toOrderedDict())
                    for dp in a429word:
                        rgw_dp: etree._Element = self.xcreate_dp(
                            dp, dpe_rp_table)
                        if rgw_dp is not None:
                            rgw_a429word.append(rgw_dp)

                    # if hasrp:
                    rgw_copyref = self.xcreate_copyref(dport, a429word)
                    rgw_a429word.append(rgw_copyref)

                    if a429word in dpe_rp_table:
                        dstapp_name_set: Set[str] = set()
                        for rp in dpe_rp_table[a429word]:
                            if self.msg_in_other_rgw_route(rp, dstapp_name_set) is True:
                                continue
                            gw_pub_ref = Gw_Pub_Ref()
                            gw_pub_ref.DestName = "{0}.{1}".format(
                                tools.elem_app_name(rp), rp.attrib("Name"))
                            gw_pub_ref.DestGuid = rp.attrib("Guid")
                            rgw_gw_pub_ref = etree.Element(
                                "Gw_Pub_Ref", gw_pub_ref.toOrderedDict())
                            rgw_a429word.append(rgw_gw_pub_ref)
                    rgw_a429channel.append(rgw_a429word)
            rgw_port_list.append(rgwport)
        return rgw_port_list


    def xcreate_a429_to_664msg(self, a664msg_in_dport: x3, ds_in_664msg,dport: x3,rport):
        rgw_port_list: List[etree._Element] = []
        dpe_rp_table = self.qin.rgw_dpe_rp_table[self.var.current_generating_rdiu]

        a664msg_classdef = self.elem_classdef(a664msg_in_dport)
        if a664msg_classdef is None:
            return rgw_port_list
        
        if a664msg_classdef.attrib("MsgDataProtocolType") == 'A429 Block':
            hasrp = False
            for dp in ds_in_664msg.selectall("DP"): 
                    if dp in dpe_rp_table:
                        hasrp = True
                        break
            for a429word in ds_in_664msg.selectall("A429Word"):
                if a429word in dpe_rp_table:
                    hasrp = True
                    break
                for dp in a429word:
                    if dp in dpe_rp_table:
                        hasrp = True
                        break
            if hasrp:
                rgwport = self.xcreate_port(rport)
                rgw_a429channel = A429Channel_A664_IN()
                rgw_a429channel.Name = ds_in_664msg.attrib("Name")

                rgw_a429channel.A429ProtocolType = 'Block-Oriented'
                rgw_a429channel.TransmissionIntervalMinimum = a664msg_classdef.attrib(
                    'TransmissionIntervalMinimum', 'Undefined')
                rgw_a429channel = etree.Element(
                    'A429Channel', rgw_a429channel.toOrderedDict())
              
                # if hasrp:
                rgw_copyref = self.xcreate_copyref(dport, ds_in_664msg)
                rgw_a429channel.append(rgw_copyref)
                
                for dp in ds_in_664msg.selectall(".//DP"):
                    if dp in dpe_rp_table:
                        dstapp_name_set: Set[str] = set()
                        for rp in dpe_rp_table[dp]:
                            if self.msg_in_other_rgw_route(rp, dstapp_name_set) is True:
                                continue
                            gw_pub_ref = Gw_Pub_Ref()
                            gw_pub_ref.DestName = "{0}.{1}".format(
                                tools.elem_app_name(rp), rp.attrib("Name"))
                            gw_pub_ref.DestGuid = rp.attrib("Guid")
                            rgw_gw_pub_ref = etree.Element(
                                "Gw_Pub_Ref", gw_pub_ref.toOrderedDict())
                            rgw_a429channel.append(rgw_gw_pub_ref)
                for a429word in ds_in_664msg.selectall(".//a429word"):
                    if a429word in dpe_rp_table:
                        dstapp_name_set: Set[str] = set()
                        for rp in dpe_rp_table[a429word]:
                            if self.msg_in_other_rgw_route(rp, dstapp_name_set) is True:
                                continue
                            gw_pub_ref = Gw_Pub_Ref()
                            gw_pub_ref.DestName = "{0}.{1}".format(
                                tools.elem_app_name(rp), rp.attrib("Name"))
                            gw_pub_ref.DestGuid = rp.attrib("Guid")
                            rgw_gw_pub_ref = etree.Element(
                                "Gw_Pub_Ref", gw_pub_ref.toOrderedDict())
                            rgw_a429channel.append(rgw_gw_pub_ref)
                rgwport.append(rgw_a429channel)
                rgw_port_list.append(rgwport)

        else:
            rgwport = self.xcreate_port(rport)
            rgw_a429channel = A429Channel_A664_IN()
            rgw_a429channel.A429ProtocolType = 'Standard Compliant'
            rgw_a429channel.TransmissionIntervalMinimum = a664msg_classdef.attrib(
                'TransmissionIntervalMinimum', 'Undefined')
            rgw_a429channel.Name = ds_in_664msg.attrib("Name")
            rgw_a429channel = etree.Element(
                'A429Channel', rgw_a429channel.toOrderedDict())
            rgwport.append(rgw_a429channel)
            for a429word in ds_in_664msg.selectall("A429Word"):
                copy_word = False
                for dp in a429word:
                    if dp in dpe_rp_table:
                        copy_word = True
                        break
                if a429word in dpe_rp_table:
                    copy_word = True

                if copy_word:
                    rgw_a429word = A429Word()
                    rgw_a429word.Name = a429word.attrib("Name")
                    rgw_a429word.BitOffsetWithinDS = "0"  # because it is only one in DS
                    rgw_a429word = etree.Element(
                        "A429Word", rgw_a429word.toOrderedDict())
                    for dp in a429word:
                        rgw_dp: etree._Element = self.xcreate_dp(
                            dp, dpe_rp_table)
                        if rgw_dp is not None:
                            rgw_a429word.append(rgw_dp)

                    # if hasrp:
                    rgw_copyref = self.xcreate_copyref(dport, a429word)
                    rgw_a429word.append(rgw_copyref)

                    if a429word in dpe_rp_table:
                        dstapp_name_set: Set[str] = set()
                        for rp in dpe_rp_table[a429word]:
                            if self.msg_in_other_rgw_route(rp, dstapp_name_set) is True:
                                continue
                            gw_pub_ref = Gw_Pub_Ref()
                            gw_pub_ref.DestName = "{0}.{1}".format(
                                tools.elem_app_name(rp), rp.attrib("Name"))
                            gw_pub_ref.DestGuid = rp.attrib("Guid")
                            rgw_gw_pub_ref = etree.Element(
                                "Gw_Pub_Ref", gw_pub_ref.toOrderedDict())
                            rgw_a429word.append(rgw_gw_pub_ref)
                    rgw_a429channel.append(rgw_a429word)
            rgw_port_list.append(rgwport)
        return rgw_port_list

    def xcreate_a664_lowpeed_port(self, a664msg_in_dport: x3, dport: x3):
        dpe_rp_table = self.qin.rgw_dpe_rp_table[self.var.current_generating_rdiu]
        rgw_port_list: List[etree._Element] = []
        for ds in a664msg_in_dport.selectall("DS"):
            if ds.attrib('Name')[:3] != "FSS":
                rport = None
                for dp in ds.selectall("DP")+ds.selectall("A429Word")+ds.selectall("RS422Word")+\
                        ds.selectall("A429Word/DP") +ds.selectall("RS422Word/DP"):
                    if dp in dpe_rp_table:
                        rport = self._port_parent(dpe_rp_table[dp][0])
                        break
                if rport is None:
                    continue
                if rport.tag == "AnalogPort":
                    # qlog.error("rport tag is AnalogPort")
                    # continue
                    rgw_port_list.extend(self.xcreate_analog_to_664msg(a664msg_in_dport,ds,dport,rport))
                if rport.tag == "RS422Port":
                    rgw_port_list.extend(self.xcreate_rs422_to_664msg(a664msg_in_dport,ds,dport,rport))

                if rport.tag == "A429Port":
                    rgw_port_list.extend(self.xcreate_a429_to_664msg(a664msg_in_dport,ds,dport,rport))
                if rport.tag == "CANPort":
                    rgwport = self.xcreate_port(rport)
                    rgw_canmessage = CanMessage_A664_IN()
                    rgw_canmessage.Name = ds.attrib("Name")
                    a664msg_classdef = self.elem_classdef(a664msg_in_dport)
                    ds_classdef = self.elem_classdef(ds)
                    rgw_canmessage.MessageSize = ds_classdef.attrib("DataSetSize","Undefined")
                    rgw_canmessage.TransmissionIntervalMinimum = a664msg_classdef.attrib(
                    'TransmissionIntervalMinimum', 'Undefined')
                    rgw_canmessage = etree.Element(
                        'CANMessage', rgw_canmessage.toOrderedDict())
                    
                    rgwport.append(rgw_canmessage)
                    for dp in ds:
                        if dp.tag == "A429Word":
                            a429word = dp
                            rgw_a429word = A429Word()
                            rgw_a429word.Name = a429word.attrib("Name")
                            rgw_a429word.BitOffsetWithinDS = "0"  # because it is only one in DS
                            rgw_a429word = etree.Element(
                                "A429Word", rgw_a429word.toOrderedDict())

                            
                            for dp in a429word:
                                rgw_dp: etree._Element = self.xcreate_dp(
                                    dp, dpe_rp_table)
                                if rgw_dp is not None:
                                    rgw_a429word.append(rgw_dp)

                            # if hasrp:
                            rgw_copyref = self.xcreate_copyref(dport, a429word)
                            rgw_a429word.append(rgw_copyref)

                            if a429word in dpe_rp_table:
                                dstapp_name_set: Set[str] = set()
                                for rp in dpe_rp_table[a429word]:
                                    if self.msg_in_other_rgw_route(rp, dstapp_name_set) is True:
                                        continue
                                    gw_pub_ref = Gw_Pub_Ref()
                                    gw_pub_ref.DestName = "{0}.{1}".format(
                                        tools.elem_app_name(rp), rp.attrib("Name"))
                                    gw_pub_ref.DestGuid = rp.attrib("Guid")
                                    rgw_gw_pub_ref = etree.Element(
                                        "Gw_Pub_Ref", gw_pub_ref.toOrderedDict())
                                    rgw_a429word.append(rgw_gw_pub_ref)
                            rgw_canmessage.append(rgw_a429word)
                        else:
                            rgw_dp: etree._Element = self.xcreate_dp(
                                dp, dpe_rp_table)
                            if rgw_dp is not None:
                                rgw_canmessage.append(rgw_dp)
                            rgw_copyref = self.xcreate_copyref(dport, dp)
                            rgw_dp.append(rgw_copyref)
                            rgw_canmessage.append(rgw_dp)
                    rgw_port_list.append(rgwport)
        return rgw_port_list

    # def xcreate_analog_to_664msg(self, a664msg_in_dport: x3, dport: x3, rport: x3):
    #     dpe_rp_table = self.qin.rgw_dpe_rp_table[self.var.current_generating_rdiu]
    #     rgw_port_list: List[etree._Element] = []
    #     dport_classdef = self.elem_classdef(dport)
    #     if dport_classdef is None:
    #         return rgw_port_list
    #     for ds in a664msg_in_dport.selectall("DS"):
    #         if ds.attrib('Name')[:3] != "FSS":
    #             for dp in ds:
    #                 port_elem = AnalogPort_a664_iN()
    #                 port_elem.Name = "po{0}_{1}".format(dport.attrib("Name", "poUndefined")[
    #                                                     2:], tools.elem_app_name(dport))  # type: ignore

    #                 port_elem.RIUTemplate = dport_classdef.attrib(
    #                     'RIUTemplate', 'Undefined')
    #                 port_elem.Direction = 'Source'
    #                 port_elem.UDC = "Command inversion=2"
    #                 port_elem.RefreshPeriod = '5'
    #                 port_elem.Physical = tools.port_physical_name(dport, porttags=frozenset(
    #                     ['A429Port', 'RS422Port', 'CANPort', 'AnalogPort', 'HFSamplingPort', 'HFQueuingPort']))  # type: ignore
    #                 port_elem = etree.Element(
    #                     'AnalogPort', port_elem.toOrderedDict())

    #                 dp_def = self.elem_classdef(dp)
    #                 if dp_def is None:
    #                     return None
    #                 rgw_dp = deepcopy(dp_def)
    #                 self.remove_guid_recursive(rgw_dp)
    #                 self.set_guid_recursive(rgw_dp)
    #                 if dp in dpe_rp_table:
    #                     for rp in dpe_rp_table[dp]:
    #                         emb_ref_list: x3 = rp.selectall("Emb_Ref")
    #                         if len(emb_ref_list) != 1:
    #                             print("no find emb_ref")
    #                             continue
    #                         gw_cmd_ref_elem = Gw_Cmd_Ref()
    #                         gw_cmd_ref_elem.SrcName = "{0}.{1}".format(tools.elem_app_name(
    #                             emb_ref_list[0]), emb_ref_list[0].attrib("Name", "poUndefined"))
    #                         gw_cmd_ref_elem = etree.Element(
    #                             'Gw_Cmd_Ref', gw_cmd_ref_elem.toOrderedDict())
    #                         port_elem.append(gw_cmd_ref_elem)

    #     return rgw_port_list

    def xcreate_analog_to_664msg(self, a664msg_in_dport: x3, ds_in_664msg, dport: x3, rport: x3):
        dpe_rp_table = self.qin.rgw_dpe_rp_table[self.var.current_generating_rdiu]
        rgw_port_list: List[etree._Element] = []
        dport_classdef = self.elem_classdef(dport)
        # rport_classdef = self.elem_classdef(rport)
        if dport_classdef is None:
            return rgw_port_list
        
        for dp in ds_in_664msg:
            dp_classdef = self.elem_classdef(dp)
            rgwport = self.xcreate_port(rport)
            rgw_AnalogDiscreteParameter = AnalogDiscreteParameter()
            rgw_AnalogDiscreteParameter.Name = dp.attrib("Name") + "_" + tools.elem_app_name(rport)
            rgw_AnalogDiscreteParameter.PublishedLatency = dp_classdef.attrib("PublishedLatency")
            rgw_AnalogDiscreteParameter = etree.Element(
                'AnalogDiscreteParameter', rgw_AnalogDiscreteParameter.toOrderedDict())
            rgwport.append(rgw_AnalogDiscreteParameter)

            rgw_dp: etree._Element = self.xcreate_dp(dp, dpe_rp_table)
            rgw_AnalogDiscreteParameter.append(rgw_dp)

            rgw_copyref = self.xcreate_copyref(dport, dp)
            rgw_AnalogDiscreteParameter.append(rgw_copyref)

            rgw_port_list.append(rgwport)

        return rgw_port_list

    def xcreate_message(self, dport: x3, rport: x3) -> Optional[etree._Element]:
        rgw_port_list: List[etree._Element] = []
        for a664msg_in_dport in dport.selectall("A664Message"):
            rgw_port_list.extend(self.xcreate_a664_lowpeed_port(
                        a664msg_in_dport, dport))
        return rgw_port_list

    def xcreate_gateway_ref(self, rgw_dport: x3, rdiu: str):
        # construct Gateway_Ref elems
        gwrf = Gateway_Ref()
        # match = re.search(r'\d+$', rdiu)
        # idx = match.group() if match else ''
        gwrf.SrcName = "{0}.{1}".format('RGW_{0}_{1}_In'.format(
            rdiu, 'A664'), rgw_dport.attrib("Name"))
        gwrf.SrcGuid = rgw_dport.attrib("Guid")
        gwrf = etree.Element('Gateway_Ref', gwrf.toOrderedDict())
        return gwrf

    def xcreate_copyref(self, dport: x3, word: x3):
        copy_ref = Copy_Ref()
        copy_ref.SrcName = "{0}.{1}.{2}".format(tools.elem_app_name(
            word), dport.attrib("Name"), word.attrib("Name"))
        copy_ref.SrcGuid = word.attrib("Guid")
        rgw_copy_ref = etree.Element("Copy_Ref", copy_ref.toOrderedDict())
        return rgw_copy_ref

    def xcreate_dp(self, dp: etree._Element, dpe_rp_table: Dict[x3, List[x3]])-> Optional[etree._Element]:
        dp_def = self.elem_classdef(dp)
        if dp_def is None:
            return None
        rgw_dp = deepcopy(dp_def)
        self.remove_guid_recursive(rgw_dp)
        self.set_guid_recursive(rgw_dp)
        if dp in dpe_rp_table:
            dstapp_name_set: Set[str] = set()
            for rp in dpe_rp_table[dp]:
                if self.msg_in_other_rgw_route(rp, dstapp_name_set) is True:
                    continue
                gw_pub_ref = Gw_Pub_Ref()
                gw_pub_ref.DestName = "{0}.{1}".format(
                    tools.elem_app_name(rp), rp.attrib("Name"))
                gw_pub_ref.DestGuid = rp.attrib("Guid")
                rgw_gw_pub_ref = etree.Element(
                    "Gw_Pub_Ref", gw_pub_ref.toOrderedDict())
                rgw_dp._elem.append(rgw_gw_pub_ref)

        return rgw_dp._elem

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

    def remove_guid_recursive(self, elem: x3):
        elem['Guid'] = UD
        for x in elem:
            self.remove_guid_recursive(x)

    def set_guid_recursive(self, elem: x3):
        elem['Guid'] = 'a'+str(uuid.uuid4())+'a'
        for x in elem:
            self.set_guid_recursive(x)

    def msg_in_other_rgw_route(self, rp: x3, dstapp_name_set: Set[str])->bool:
        #! [Issue01 "_1" message]
        if self.const.split_msg_rgw_route:
            if tools.elem_app_name(rp) in dstapp_name_set or rp.attrib("Guid") in self.var.rp_guid_set_in_ds:
                return True
            dstapp_name_set.add(tools.elem_app_name(rp))
            self.var.rp_guid_set_in_ds.add(rp.attrib("Guid"))
        return False
