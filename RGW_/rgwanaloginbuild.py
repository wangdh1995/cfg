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


class RgwAnalogInBuild(QNode):
    # Structure of RGW file as follow
    """
    ## ---- Root --
    <RemoteGateway>[1]

        ## ---- Part 1 --
        <AnalogPort >[+]
            <Dataflow_Ref/>[1]

        ## ---- Part 2 --
        <HFSamplingPort |HFQueuingPort>[*]
            <A664Message>[1]
                <DS>[+]
                        <DP>[+]
                            <Gw_Pub_Ref/>[*]
                        </DP>
                        <Gw_Pub_Ref/>[*]
                        <Copy_Ref/>[1]
    """

    def __init__(self, version: str, outdir: str,icdreader:IcdReader):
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
        # emb_rp_dp_table->Dict[emb_ref,list[ rp,list[dp] ]
        self.qin.emb_rp_dp_table: Dict[str, List[x3,List[x3] ]] = {}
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
            # create  receive ports
            rgw_analog_portlist: List[etree._Element] = self.xcreate_receive_analogport_nodes(
                list(dport_rport_table.keys()), app_classfpath_map=self.var.app_classfpath_map)

            for rgw_analog_port in rgw_analog_portlist:
                rgw_remotegateway.append(rgw_analog_port)
            # ---------- !Part 1 ----------

            dports_regular: Set[x3] = set()  # regular dports
            dports_merge: Set[FrozenSet[x3]] = set()  # dports needs merge
            dports_merge, dports_regular = self._split_dport_rport_table_into_merged_and_regular_V2(
                dport_rport_table)

            if len(dports_merge) > 0:
                qlog.critical(
                    "Analog {} ports should be merged  ".format(len(dports_merge)))

            # ---------- Part 2 ----------
            # create merged a664 send ports
            rgw_a664portlist: List[etree._Element] = self.xcreate_send_merged_a664port_nodes(
                dports_merge, rgw_analog_portlist, rdiu)
            # create a664 send ports
            dport_rport_table_regular = dict(
                (dport, dport_rport_table[dport]) for dport in dports_regular)
            rgw_a664portlist += self.xcreate_send_a664port_nodes(
                dport_rport_table_regular, rgw_analog_portlist, rdiu)

            if len(rgw_analog_portlist) == 0 and len(rgw_a664portlist) ==0:
                continue
            #zhual add 同一个A664Port下的RP所在接收端口不能再同一个HardWare下
            # rgw_a664port_new_list = tools.a664ports_group_by_sameRxHw(rgw_a664portlist,self.icdreader)
            # for a664port_new in rgw_a664port_new_list:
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
            #end
        #!for rdiu, dport_rport_table in self.qin.rgw_linked_dport_rport_table.items():
        return True

    def remove_empty_gwpubref(self, root: x3):
        a664message_list = x3(root).selectall(".//A664Message")
        for a664message in a664message_list:
            if len(a664message.selectall(".//Gw_Pub_Ref")) == 0:
                txport = a664message.parent()
                txport.remove()

    def sort_all_elems_inplace(self, root: x3):
        root._elem[:] = sorted(root._elem, key=lambda x: (
            x[0].attrib.get("Name") or x[0].attrib["SrcName"]))
        a664message_list = root.selectall(".//A664Message")
        for a664message in a664message_list:
            a664message._elem[:] = sorted(
                a664message._elem, key=lambda x: x.tag + x.attrib["Name"])

        dp_list = root.selectall(".//A664Message/DS/DP")
        for dp in dp_list:
            dp._elem[:] = sorted(dp._elem, key=lambda x: x.tag +
                                 (x.attrib.get("DestName") or x.attrib["SrcName"]))

        ds_list = root.selectall(".//A664Message/DS")
        for ds in ds_list:
            ds._elem[:] = sorted(
                ds._elem, key=lambda x: x.tag + x.attrib["Name"])

        for port in root._elem:
            port[:] = sorted(port, key=lambda x: x.tag +
                             (x.attrib.get("Name") or x.attrib["SrcName"]))

    def _split_dport_rport_table_into_merged_and_regular_V2(self,
                                                            dport_rport_table: Dict[x3, List[x3]]) -> Tuple[List[x3], Set[x3]]:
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

        root.Name = 'RGW_{0}_{1}_In'.format(rdiu, 'Analog')  # type: ignore
        root.XsdVersion = '1.0'  # type: ignore

        root.IpAddress = ipaddress[:ipaddress.rfind(
            '.')] + '.4'  # type: ignore
        root.Hardware = rdiu
        return etree.Element('RemoteGateway', root.toOrderedDict())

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

    def xcreate_receive_analogport_nodes(self, dport_list: List[x3], *, app_classfpath_map: Dict[str, str]):
        """create   ports who want send message to a664
        This api should be re-designed ... emm....
        Arguments:
            app_classfpath_map: app name pair with class's filepath for xmlelempuller
        """
        receive_analogport_nodes: List[etree._Element] = []

        def create_piport(dport:x3):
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
                return None

            dport_class: x3 = x3(dport_class_elem)

            elem = AnalogPort()
            elem.Name = "pi{0}_{1}".format(dport.attrib(
                "Name", "poUndefined")[2:], app)  # type: ignore

            elem.RIUTemplate = dport_class.attrib('RIUTemplate', 'Undefined')
            elem.Direction = 'Destination'
            elem.UDC = dport_class.attrib('UDC', 'Undefined')
            elem.SamplePeriod = '5'
            elem.Physical = tools.port_physical_name(dport, porttags=frozenset(
                ['A429Port', 'RS422Port', 'CANPort', 'AnalogPort']))  # type: ignore

            sub_elem = Dataflow_Ref()  # type: ignore
            sub_elem.SrcName = "{0}.{1}".format(
                app, dport.attrib("Name"))  # type: ignore
            sub_elem.SrcGuid = dport.attrib("Guid")  # type: ignore

            elem = etree.Element('AnalogPort', elem.toOrderedDict())
            sub_elem = etree.Element('Dataflow_Ref', sub_elem.toOrderedDict())

            elem.append(sub_elem)  # type: ignore
            return elem

        for dport in dport_list:
            if dport.tag == "DataOutPort":
                if dport.attrib("Guid") not in self.qin.emb_rp_dp_table:
                    qlog.error("no guid={} in emb_rp_dp_table(analog->664msg) ".format(dport.attrib("Guid")))
                    continue
                rp_dpe_table_list = self.qin.emb_rp_dp_table[dport.attrib("Guid")]
                for rp in rp_dpe_table_list:
                    for dp in rp_dpe_table_list[rp]:
                        dport = self._port_parent(dp)
                        if dport is None:
                            continue
                        elem = create_piport(dport)
                        if elem is None:
                            continue
                        receive_analogport_nodes.append(elem)
            else:
                elem = create_piport(dport)
                if elem is None:
                    continue
                receive_analogport_nodes.append(elem)
        return receive_analogport_nodes

    def getemb_first_dport(self,dport):
        rp_dp_list =  self.qin.emb_rp_dp_table[dport.attrib("Guid")]
        for rp in rp_dp_list:
            analogdp = rp_dp_list[rp][0]
            dport = self._port_parent(analogdp)
            if dport is None:
                continue
            return dport
        return None

    def xcreate_send_merged_a664port_nodes(self, merged_dports: Set[FrozenSet[x3]], rgwport_list: List[etree._Element], rdiu: str) -> List[etree._Element]:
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
                    <DP> 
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

        # ScrGuid , Rgw_Dataflow_InPort
        dataflow_dict: Dict[str, x3] = dict(
            [(rgwport[0].attrib["SrcGuid"], x3(rgwport)) for rgwport in rgwport_list])

        for dports in merged_dports:
            # Issue: @ First DP Port Type decides merged port type (2019-01-04 16:11:19)
            dport = sorted(list(dports), key=lambda x: x.attrib("Name"))[0]
            #
            if dport.tag == "DataOutPort":
                if dport.attrib("Guid") not in self.qin.emb_rp_dp_table:
                    continue
                dport = self.getemb_first_dport(dport)
            
            analogdp = tools.elem_only_child(dport)
            if analogdp is None:
                qlog.error("dport error, only child analogdp error {}".format(
                    {"node-guid": dport.attrib("Guid")}))
                continue
            # @NeZha: Maybe there are rportlist with different types? (2019-01-04 16:11:49)
            rport_tags = [x.tag for x in dport_rport_table[dport]]
            if 'A653SamplingPort' in rport_tags or 'HFSamplingPort' in rport_tags:
                rport_tag = 'A653SamplingPort'
            else:
                rport_tag = 'A653QueuingPort'

            # hfsqport = HFQPort() # type: ignore
            if rport_tag in ['A653SamplingPort', 'HFSamplingPort']:
                hfsqport = HFSPort()  # type: ignore
                hfsqport.Name = "HFS?_O_{}_A664_{}_Port".format(
                    tools.elem_app_name(dport), analogdp.attrib("Name"))  # type: ignore
            elif rport_tag in ['A653QueuingPort', 'HFQueuingPort']:
                hfsqport = HFQPort()  # type: ignore
                hfsqport.QueueLength = '2'  # type: ignore
                hfsqport.Name = "HFQ?_O_{}_A664_{}_Port".format(
                    tools.elem_app_name(dport), analogdp.attrib("Name"))  # type: ignore

            else:
                raise Exception("Nani")

            hfsqport.Direction = self.elem_classdef(dport).attrib("Direction")
            hfsqport.Networks = "Both"
            hfsqport.RefreshPeriod = self.elem_classdef(
                dport).attrib("RefreshPeriod")
            if hfsqport.RefreshPeriod == "0":
                hfsqport.RefreshPeriod = "60"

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


            def dataflow(dport):
                dataflow: x3 = dataflow_dict[dport.attrib("Guid")]
                gateway_ref = self.xcreate_gateway_ref(dataflow, rdiu)
                return gateway_ref

            dport_set:Set(str) = set()
            for dport in dports:
                if dport.tag == "DataOutPort":
                    if dport.attrib("Guid") not in self.qin.emb_rp_dp_table:
                        qlog.error("no guid={} in emb_rp_dp_table(analog->664msg) ".format(dport.attrib("Guid")))
                        continue
                    rp_dpe_table_list = self.qin.emb_rp_dp_table[dport.attrib("Guid")]
                    for rp in rp_dpe_table_list:
                        for dp in rp_dpe_table_list[rp]:
                            dport = self._port_parent(dp)
                            if dport is None:
                                continue
                            if dport.attrib("Guid") not in dport_set:
                                dport_set.add(dport.attrib("Guid"))
                                gateway_ref = dataflow(dport)
                                rgw_hfsqport.append(gateway_ref)
                else:
                    gateway_ref = dataflow(dport)
                    rgw_hfsqport.append(gateway_ref)
            #!for
            rgw_hfsqport_list.append(rgw_hfsqport)
        #!for dport, rportlist in dport_rport_table.items():
        return rgw_hfsqport_list

    def xcreate_send_a664port_nodes(self, dport_rport_table: Dict[x3, List[x3]], rgwport_list: List[etree._Element], rdiu: str) -> List[etree._Element]:
        """
        ## ---- Part 2 --
        #    <HFSamplingPort |HFQueuingPort>[*]
        #        <A664Message>[1]
        # --- Prerequisites
        # --------------------------------------------------------------------------------------------------------------------------- 
        # [ ** Source XML element structure ** ]                       | [** Destination XML element structure ** ]                   
        # --------------------------------------------------------------------------------------------------------------------------- 
        # <AnalogPort>                         --->|  <A653SamplingPort | HFSamplingPort | A653QueuingPort | HFQueuingPort>
        #   <AnalogDiscreteParameter>[1]           |    <RP>[+]
        #                                          |      <Pub_Ref>[1]
        #           <DP>[+]                         |
        #  --------------------------------------------------------------------------------------------------------------------------- 
        #  [ ** Convert to structure below ** ]     
        #  --------------------------------------------------------------------------------------------------------------------------- 
        # <HFSamplingPort | HFQueuingPort>       <-----   Rule 1: Determined by Destination element XXSamplingPort or XXQueuingPort then copy corresponding attribs from its class definition
        #   <A664Message>[1]                     <-----   Rule 2: Each port has one and only one A664Message convert from canmessage
        #     <DS>[+]                            <-----   
        #         <DP>[+]                        <-----   
        #           <GW_Pub_Ref>[*]              <-----   Rule 6: Refering to "elem_deltas"(one src DP to many dst Pub_Ref), convert every corresponding dst Pub_Ref to GW_Pub_Ref
        #         </DP>
        #         <GW_Pub_Ref>[*]                <-----   Rule 7: convert every corresponding dst Pub_Ref to GW_Pub_Ref
        #         <Copy_Ref>[1]                  <-----   
        #         ------
        #     <DS Name="FSSX">[+]                <-----   Rule 10: FSS generation rules
        """

        rgw_hfsqport_list: List[etree._Element] = []

        for dport, rportlist in dport_rport_table.items():
            dport_tmp = dport
            if dport.tag == "DataOutPort":
                if dport.attrib("Guid") not in self.qin.emb_rp_dp_table:
                    continue
                dport_tmp = self.getemb_first_dport(dport)
                
            analogdp = tools.elem_only_child(dport_tmp)
            if analogdp is None:
                qlog.error("dport error, only child analogdp error {}".format(
                    {"node-guid": dport_tmp.attrib("Guid")}))
                continue

            analogdpclass = self.elem_classdef(analogdp)
            if analogdpclass is None:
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
                    tools.elem_app_name(dport_tmp), analogdp.attrib("Name"))  # type: ignore
            elif rport_tag in ['A653QueuingPort', 'HFQueuingPort']:
                hfsqport = HFQPort()  # type: ignore
                hfsqport.QueueLength = '2'  # type: ignore
                hfsqport.Name = "HFQ?_O_{}_A664_{}_Port".format(
                    tools.elem_app_name(dport_tmp), analogdp.attrib("Name"))  # type: ignore

            hfsqport.Direction = self.elem_classdef(dport_tmp).attrib("Direction")
            hfsqport.Networks = "Both"
            hfsqport.RefreshPeriod = self.elem_classdef(
                dport_tmp).attrib("RefreshPeriod")
            
            if hfsqport.RefreshPeriod == "0":
                hfsqport.RefreshPeriod =  "60"

            if rport_tag in ['A653SamplingPort', 'HFSamplingPort']:
                rgw_hfsqport = etree.Element(
                    "HFSamplingPort", hfsqport.toOrderedDict())
            elif rport_tag in ['A653QueuingPort', 'HFQueuingPort']:
                rgw_hfsqport = etree.Element(
                    "HFQueuingPort", hfsqport.toOrderedDict())
            else:
                raise Exception("Nani")

            def find_dataflow(dport_flow):
                dataflow = None
                for rgwport in rgwport_list:
                    dataflow = x3(rgwport)
                    if tools.elem_only_child(dataflow).attrib("SrcGuid") == dport_flow.attrib("Guid"):
                        gateway_ref = self.xcreate_gateway_ref(dataflow, rdiu)
                        return gateway_ref
                return None

            gateway_refs:List[etree.Element]=[]
            if dport_tmp.tag == "DataOutPort":
                if dport_tmp.attrib("Guid") not in self.qin.emb_rp_dp_table:
                    qlog.error("no guid={} in emb_rp_dp_table(analog->664msg) ".format(dport_tmp.attrib("Guid")))
                    continue
                rp_dpe_table_list = self.qin.emb_rp_dp_table[dport_tmp.attrib("Guid")]
                for rp in rp_dpe_table_list:
                    for dp_emb in rp_dpe_table_list[rp]:
                        dport_emb = self._port_parent(dp_emb)
                        if dport_emb is None:
                            continue
                        gateway_refs.append(gateway_refs.append(find_dataflow(dport_emb)))
            else:
                gateway_refs.append(find_dataflow(dport_tmp))

            if dport.tag == "DataOutPort":
                rgw_a664message = self.xcreate_a664message(dport_tmp)
            else:
                rgw_a664message = self.xcreate_a664message(analogdp)
            rgw_hfsqport.set('MessageSize', rgw_a664message.get(
                'MessageSize'))  # glzhu add, 2018-11-26
            rgw_hfsqport.append(rgw_a664message)
            for gateway_ref in gateway_refs:
                rgw_hfsqport.append(gateway_ref)
            rgw_hfsqport_list.append(rgw_hfsqport)
        #!for dport, rportlist in dport_rport_table.items():
        return rgw_hfsqport_list

    def xcreate_merged_a664message(self, dports_list: List[x3]) -> Optional[etree._Element]:
        """
        # <Analog>                         --->|  <A653SamplingPort | HFSamplingPort | A653QueuingPort | HFQueuingPort>
        #   <AnalogDiscreteParameter>[1]         |    <RP>[+]
                                                 |      <Pub_Ref>[1]
        #           <DP>[+]                      |
        #
        # -------- create a664 message -------- #
        #   <A664Message>[1]
        #     <DS>[+]
        #         <DP>[+]
        #           <Gw_Pub_Ref/>[*]
        #         </DP>
        #         <Gw_Pub_Ref/>[*]
        #         <Gw_Pub_Ref/>[*]
        #         <Gw_Pub_Ref/>[*]
                    ...
        #         <Copy_Ref/>[1]
        """
        rgw_ds_list: List[etree._Element] = list()
        for dport in dports_list:
            if dport.tag == "DataOutPort":
                if dport.attrib("Guid") not in self.qin.emb_rp_dp_table:
                    continue
                first_dport = self.getemb_first_dport(dport)
                analogdp = first_dport.select(".//DP")
                rgw_ds_list += self.xcreate_a664_emb_ds(analogdp,first_dport,dport)

            else:
                analogdp = tools.elem_only_child(dport)
                rgw_ds_list += self.xcreate_a664_ds(analogdp,
                                                self.qin.rgw_dpe_rp_table[self.var.current_generating_rdiu])
        analogdp_classdef = self.elem_classdef(analogdp)
        if analogdp_classdef is None:
            qlog.error("analogdp_classdef not found {}".format(
                {"node-guid": analogdp.attrib("Guid")}))
            return None
        rgw_ds_list = sorted(rgw_ds_list, key=lambda x: x.attrib["Name"])
        rgw_ds_with_fss_list: List[etree._Element] = self.xcreate_insert_FSS_inbetween(
            rgw_ds_list)
        if len(rgw_ds_with_fss_list) == 0:
            qlog.error("DS error, analogdp has no DS {}".format(
                {"analogdp-guid": analogdp.attrib("Guid")}))
        rgw_a664meesage = self.xcreate_a664message_internal(rgw_ds_with_fss_list,
                                                            name=analogdp.attrib("Name"),
                                                            prototype=analogdp_classdef.attrib(
                                                                "CANMessageProtocolType", 'Parametric data'),
                                                            transmission=analogdp_classdef.attrib(
                                                                "TransmissionIntervalMinimum", '99'),
                                                            VLID=UD,
                                                            SubVLID=UD)

        return rgw_a664meesage

    def xcreate_a664message(self, analogdp: x3) -> Optional[etree._Element]:
        """
        # <AnalogPort>                           --->|  <A653SamplingPort | HFSamplingPort | A653QueuingPort | HFQueuingPort>
        #   <AnalogDiscreteParameter>[1]             |    <RP>[+]
        #                                            |      <Pub_Ref>[1]
        #           <DP>[+]                          |
        #
        # -------- create a664 message -------- #
        #   <A664Message>[1]
        #     <DS>[+]
        #         <DP>[+]
        #           <Gw_Pub_Ref/>[*]
        #         </DP>
        #         <Gw_Pub_Ref/>[*]
        #         <Copy_Ref/>[1]
        """
        analogdp_classdef = self.elem_classdef(analogdp)
        if analogdp_classdef is None:
            qlog.error("analogdp_classdef not found {}".format(
                {"node-guid": analogdp.attrib("Guid")}))
            return None
        if analogdp.tag == "DataOutPort":
                if analogdp.attrib("Guid") not in self.qin.emb_rp_dp_table:
                    return
                first_dport = self.getemb_first_dport(analogdp)
                analogdp_emb = first_dport.select(".//DP")
                rgw_ds_list = self.xcreate_a664_emb_ds(analogdp_emb,first_dport,analogdp)
        else:
            rgw_ds_list: List[etree._Element] = self.xcreate_a664_ds(
                analogdp, self.qin.rgw_dpe_rp_table[self.var.current_generating_rdiu])
        rgw_ds_with_fss_list: List[etree._Element] = self.xcreate_insert_FSS_inbetween(
            rgw_ds_list)

        if len(rgw_ds_with_fss_list) == 0:
            qlog.error("DS error, analogdp  has no DS {}".format(
                {"analogdp-guid": analogdp.attrib("Guid")}))

        rgw_a664meesage = self.xcreate_a664message_internal(rgw_ds_with_fss_list,
                                                            name=analogdp.attrib("Name"),
                                                            prototype=analogdp_classdef.attrib(
                                                                "CANMessageProtocolType", 'Parametric data'),
                                                            transmission=analogdp_classdef.attrib(
                                                                "TransmissionIntervalMinimum", '99'),
                                                            VLID=UD,
                                                            SubVLID=UD)
        return rgw_a664meesage

    def xcreate_gateway_ref(self, rgw_dport: x3, rdiu: str):
        # construct Gateway_Ref elems
        gwrf = Gateway_Ref()
        # match = re.search(r'\d+$', rdiu)
        # idx = match.group() if match else ''
        gwrf.SrcName = "{0}.{1}".format('RGW_{0}_{1}_In'.format(
            rdiu, 'Analog'), rgw_dport.attrib("Name"))
        gwrf.SrcGuid = rgw_dport.attrib("Guid")
        gwrf = etree.Element('Gateway_Ref', gwrf.toOrderedDict())
        return gwrf

    def xcreate_copyref(self, dp: etree._Element, anlogdp: x3):
        copy_ref = Copy_Ref()
        copy_ref.SrcName = "{0}.{1}.{2}".format(tools.elem_app_name(
            anlogdp), anlogdp.attrib("Name"), dp.get("Name", 'Undefine'))
        copy_ref.SrcGuid = dp.get("Guid", 'Undefine')
        rgw_copy_ref = etree.Element("Copy_Ref", copy_ref.toOrderedDict())
        return rgw_copy_ref


    def xcreate_dp(self, dp: etree._Element, dpe_rp_table: Dict[x3, List[x3]], anlogdp: x3, dp_in_word: bool) -> Optional[etree._Element]:
        dp_def = self.elem_classdef(dp)
        rgw_dp = deepcopy(dp_def)
        self.remove_guid_recursive(rgw_dp)
        self.set_guid_recursive(rgw_dp)
        hasRP: bool = False
        if dp in dpe_rp_table:
            dstapp_name_set: Set[str] = set()
            rgw_copy_ref: etree._Element = None
            for rp in dpe_rp_table[dp]:
                if self.msg_in_other_rgw_route(rp, dstapp_name_set) is True:
                    continue
                gw_pub_ref = Gw_Pub_Ref()
                gw_pub_ref.DestName = "{0}.{1}".format(
                    tools.elem_app_name(rp), rp.attrib("Name"))
                gw_pub_ref.DestGuid = rp.attrib("Guid")
                rgw_gw_pub_ref = etree.Element(
                    "Gw_Pub_Ref", gw_pub_ref.toOrderedDict())
                rgw_copy_ref = self.xcreate_copyref(dp._elem, anlogdp)
                rgw_dp._elem.append(rgw_gw_pub_ref)
                hasRP = True
            if dp_in_word is not True and rgw_copy_ref is not None:
                rgw_dp._elem.append(rgw_copy_ref)
        if hasRP or dp_in_word:
            return rgw_dp._elem
        else:
            return None

    def xcreate_a664_emb_ds(self,dp,dport,emb_dport):

        rgw_ds_list: List[etree._Element] = []
        ds = DS()
        ds.Name = dp.attrib("Name") + "_"+tools.elem_app_name(dp)
        ds.DsDataProtocolType = "Parametric data"
        ds.DataSetSize = "4"
        rgw_ds = etree.Element("DS", ds.toOrderedDict())
        
        rp_dp_list = self.qin.emb_rp_dp_table[emb_dport.attrib("Guid")]

        dp_def = self.elem_classdef(dp)
        rgw_dp = deepcopy(dp_def)
        rgw_ds.append(rgw_dp._elem)

        rgw_copy_ref = self.xcreate_copyref(emb_dport._elem, emb_dport)
        rgw_dp._elem.append(rgw_copy_ref)

        for rp in rp_dp_list:
            gw_pub_ref = Gw_Pub_Ref()
            gw_pub_ref.DestName = "{0}.{1}".format(
                tools.elem_app_name(rp), rp.attrib("Name"))
            gw_pub_ref.DestGuid = rp.attrib("Guid")
            rgw_gw_pub_ref = etree.Element(
                "Gw_Pub_Ref", gw_pub_ref.toOrderedDict())
            rgw_dp._elem.append(rgw_gw_pub_ref)
        rgw_ds_list.append(rgw_ds)  # finally
        return rgw_ds_list
        

    def xcreate_a664_ds(self, anlogdp: x3, dpe_rp_table: Dict[x3, List[x3]]) -> List[etree._Element]:
        """
        # <AnalogPort>                           --->|  <A653SamplingPort | HFSamplingPort | A653QueuingPort | HFQueuingPort>
                                                     |    <RP>[+]
        #       <AnalogDiscreteParameter>            |      <Pub_Ref>[1]
        #           <DP>[+]                          |
        #
        # -------- create a664 message -------- #
        #   <A664Message>[1]
        #     <DS>[+]
        #         <DP>[+]
        #           <Gw_Pub_Ref/>[*]
        #         </DP>
        #         <Gw_Pub_Ref/>[*]
        #         <Copy_Ref/>[1]
        """
        rgw_ds_list: List[etree._Element] = []
        ds = DS()
        ds.Name = anlogdp.attrib("Name") + "_"+tools.elem_app_name(anlogdp)
        ds.DsDataProtocolType = "Parametric data"
        ds.DataSetSize = "4"
        rgw_ds = etree.Element("DS", ds.toOrderedDict())

        for dp in anlogdp:
            rgw_dp: etree._Element = self.xcreate_dp(
                dp, dpe_rp_table, anlogdp, False)
            if rgw_dp is None:
                continue
            rgw_ds.append(rgw_dp)
        #!for
        rgw_ds_list.append(rgw_ds)  # finally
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
        else:
            prototype = 'Parametric data'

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
            qlog.error("DS element error  has no DS {0}".format(name))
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
